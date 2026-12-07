"""Generate an original synthetic WAV for the PCM probe."""
import struct
import wave


def wav_bytes(rate, bits, channels, frames):
    from io import BytesIO
    buf = BytesIO()
    with wave.open(buf, "wb") as out:
        out.setparams((channels, bits // 8, rate, 0, "NONE", "not compressed"))
        if bits == 16:
            payload = b"".join(struct.pack("<h", value) for value in frames)
        else:
            payload = b"".join(value.to_bytes(3, "little", signed=True) for value in frames)
        out.writeframes(payload)
    raw = buf.getvalue()
    if len(payload) % 2:
        # wave writes the data chunk unpadded. Supply the RIFF alignment byte.
        raw = raw[:4] + struct.pack("<I", len(raw) - 7) + raw[8:] + b"\x00"
    return raw


def main():
    import argparse
    import math
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    samples = [round(2_000_000 * math.sin(math.tau * 440 * i / 48000)) for i in range(4800)]
    with args.output.open("xb") as output:
        output.write(wav_bytes(48000, 24, 1, samples))


if __name__ == "__main__":
    main()
