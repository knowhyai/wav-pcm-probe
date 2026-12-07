"""Run the independent PCM probe against local synthetic PCM and malformed inputs."""
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

from generate_sample import wav_bytes


def extensible_wav(*, subtype=1, valid_bits=24, cb_size=22, trim=0):
    classic = wav_bytes(48000, 24, 2, [-8388608, -4194304, 8388607, 0])
    guid = struct.pack("<I", subtype) + bytes.fromhex("00001000800000aa00389b71")
    extension = struct.pack("<HHI", cb_size, valid_bits, 3) + guid
    fmt = struct.pack("<H", 0xFFFE) + classic[22:36] + extension[:len(extension) - trim]
    body = b"WAVEfmt " + struct.pack("<I", len(fmt)) + fmt + b"\x00" * (len(fmt) % 2) + classic[36:]
    return b"RIFF" + struct.pack("<I", len(body)) + body


class ProbeTest(unittest.TestCase):
    def run_probe(self, payload):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "probe.wav"
            path.write_bytes(payload)
            return subprocess.run([sys.executable, str(Path(__file__).with_name("wav_pcm_probe.py")),
                                   str(path)], capture_output=True, text=True)

    def test_signed_24_bit_stereo(self):
        result = self.run_probe(wav_bytes(48000, 24, 2, [-8388608, -4194304, 8388607, 0]))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {
            "sample_rate": 48000, "bit_depth": 24, "channels": 2, "frames": 2,
            "duration_ms": 0.041667, "peak_dbfs": [0, -6.0206],
        })

    def test_silent_pcm(self):
        result = self.run_probe(wav_bytes(44100, 16, 1, [0]))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)["peak_dbfs"], [None])

    def test_extensible_signed_24_bit_pcm_matches_classic(self):
        classic = self.run_probe(wav_bytes(48000, 24, 2, [-8388608, -4194304, 8388607, 0]))
        extended = self.run_probe(extensible_wav())
        self.assertEqual(extended.returncode, 0, extended.stderr)
        self.assertEqual(json.loads(extended.stdout), json.loads(classic.stdout))

    def test_bad_extensible_headers(self):
        for changes in ({"subtype": 3}, {"subtype": 2}, {"valid_bits": 20}, {"trim": 2},
                        {"cb_size": 21}, {"cb_size": 23}):
            with self.subTest(changes=changes):
                result = self.run_probe(extensible_wav(**changes))
                self.assertEqual(result.returncode, 2)
                self.assertFalse(result.stdout)
                self.assertTrue(result.stderr)

    def test_bad_inputs(self):
        good = wav_bytes(48000, 16, 1, [1, -1])
        cases = [b"", b"RF64"+good[4:], good[:-1]]
        for tag in (2, 3, 7):
            cases.append(good[:20] + struct.pack("<H", tag) + good[22:])
        for payload in cases:
            with self.subTest(header=payload[:22]):
                result = self.run_probe(payload)
                self.assertEqual(result.returncode, 2)
                self.assertFalse(result.stdout)
                self.assertTrue(result.stderr)


if __name__ == "__main__":
    unittest.main()
