# WAV PCM Probe

> **Live browser demo & full guide (zero upload):** [https://skill.knowhy.net/skills/wave-handoff-check/](https://skill.knowhy.net/skills/wave-handoff-check/) · [All 12 Offline Skills](https://skill.knowhy.net/)

Read one conventional RIFF/WAVE file and print its sample rate, integer bit depth, channels, frames, duration in milliseconds and per-channel sample peak dBFS as JSON. Supports signed little-endian 16- or 24-bit mono/stereo PCM. WAVE_FORMAT_EXTENSIBLE headers are supported when the subtype is integer PCM and the valid bits equal the container bit depth. Silence is represented by `null`. Exit `0` means the probe succeeded and `2` means the input is invalid or unsupported. Python 3.9+ and its standard library suffice.

```sh
python3 generate_sample.py sample.wav
python3 wav_pcm_probe.py sample.wav
python3 selftest.py
```

The WAV is read locally and stays unchanged. The generator creates a deterministic 440 Hz fixture. MIT licensed.

Wave Handoff Check is the separate batch delivery tool. [Try on itch.io](https://knowhy.itch.io/wave-handoff-check) · [Gumroad](https://orientai.gumroad.com/l/wave-handoff-check) · [Ko-fi shop](https://ko-fi.com/knowhy/shop)
