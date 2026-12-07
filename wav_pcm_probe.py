#!/usr/bin/env python3
"""Read WAV PCM format and sample peak dBFS for one file."""
import argparse
import json
import sys
from pathlib import Path
import math
import struct


PCM_SUBFORMAT = bytes.fromhex("0100000000001000800000aa00389b71")


class InputError(ValueError):
    """An unusable WAV or configuration."""


def read_header(stream):
    stream.seek(0, 2)
    size = stream.tell()
    stream.seek(0)
    header = stream.read(12)
    if len(header) != 12 or header[:4] != b"RIFF" or header[8:] != b"WAVE":
        raise InputError("riff")
    end = 8 + struct.unpack_from("<I", header, 4)[0]
    if end != size:
        raise InputError("length")
    fmt = data = None
    while stream.tell() < end:
        chunk = stream.read(8)
        if len(chunk) != 8:
            raise InputError("chunk")
        tag, length = struct.unpack("<4sI", chunk)
        offset = stream.tell()
        next_offset = offset + length
        # Some PCM writers omit only the terminal data alignment byte.
        if tag != b"data" or next_offset != end:
            next_offset += length % 2
        if next_offset > end:
            raise InputError("chunk")
        if tag == b"fmt ":
            if fmt is not None or length < 16:
                raise InputError("format")
            base = stream.read(16)
            if len(base) != 16:
                raise InputError("format")
            fmt = struct.unpack("<HHIIHH", base)
            format_tag = fmt[0]
            if format_tag == 0xFFFE:
                if length < 40:
                    raise InputError("format")
                extension = stream.read(24)
                if len(extension) != 24:
                    raise InputError("format")
                extra_size, valid_bits, _, subformat = struct.unpack("<HHI16s", extension)
                if not 22 <= extra_size <= length - 18 or valid_bits != fmt[5] or subformat != PCM_SUBFORMAT:
                    raise InputError("format")
            elif format_tag != 1:
                raise InputError("format")
        if tag == b"data":
            if data is not None:
                raise InputError("chunk")
            data = offset, length
        stream.seek(next_offset)
    if fmt is None or data is None:
        raise InputError("missing")
    _, channels, rate, byte_rate, stride, bits = fmt
    if channels not in (1, 2) or bits not in (16, 24):
        raise InputError("format")
    offset, length = data
    if not rate or stride != channels * (bits // 8) or byte_rate != rate * stride:
        raise InputError("format")
    if not length or length % stride:
        raise InputError("frames_error")
    return rate, bits, channels, offset, length // stride


def samples(stream, offset, frames, bits, channels):
    width = bits // 8
    stride = width * channels
    stream.seek(offset)
    remaining = frames
    while remaining:
        count = min(remaining, 16384)
        block = stream.read(count * stride)
        if len(block) != count * stride:
            raise InputError("length")
        if bits == 16:
            yield from (item[0] for item in struct.iter_unpack("<h", block))
        else:
            for i in range(0, len(block), 3):
                yield int.from_bytes(block[i:i + 3], "little", signed=True)
        remaining -= count


def rounded(value):
    return math.floor(value * 1_000_000 + 0.5) / 1_000_000


def dbfs(peak, full):
    return rounded(20 * math.log10(peak / full)) if peak else None
def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args(argv)
    try:
        with args.file.open("rb") as stream:
            rate, bits, channels, offset, frames = read_header(stream)
            maximum = [0] * channels
            for index, value in enumerate(samples(stream, offset, frames, bits, channels)):
                ch = index % channels
                maximum[ch] = max(maximum[ch], abs(value))
        report = {"sample_rate": rate, "bit_depth": bits, "channels": channels,
                  "frames": frames, "duration_ms": rounded(frames * 1000 / rate),
                  "peak_dbfs": [dbfs(value, 1 << (bits - 1)) for value in maximum]}
        print(json.dumps(report, indent=2))
        return 0
    except (OSError, InputError) as error:
        details = {
            "riff": "Expected a RIFF/WAVE header",
            "length": "RIFF size does not match the file",
            "chunk": "Invalid, duplicated or truncated RIFF chunk",
            "format": "Expected consistent 16/24-bit mono/stereo integer PCM",
            "missing": "Missing format or audio data chunk",
            "frames_error": "Audio has no complete frames or is misaligned",
        }
        print(details.get(str(error), "Could not read WAV"), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
