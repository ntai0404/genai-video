# Lantern · sound

From this folder run `python -B score.py` with Python, NumPy and SciPy. This rebuilds mix.wav and timing.json from six included local Windows speech takes. To regenerate those takes first run `./say.ps1` in Windows PowerShell with Zira Desktop and David Desktop installed. Voice revisions may change timing. No web service or sample pack used.

- lines.json gives authored cue points. voices.py trims quiet tails, filters speech, repitches the star and adds a subtle radio modulation. timing.json measures dry line lengths at 48 kHz excluding the echo. The last line includes a pause.
- score.py writes a seeded original piano-like arpeggio, sustained detuned string synth and bells. D major starts on its relative minor. Filtered noise creates shoreline, footsteps and gusts. Chimes mark impact at 1.6 s, constellation from 27 s and goodbye at 34 s. At 18.5 s a bass note and a short noise burst mark takeoff. Ducking precedes dialogue by 200 ms.
- mix.wav is the 16-bit 48 kHz stereo source, 1,728,000 frames. `ffmpeg -hide_banner -i mix.wav -af ebur128=peak=true -f null -` measured −16.7 LUFS integrated, 5.5 LU range, −2.9 dBTP.
- reference.wav was decoded from mix.wav with `ffmpeg -i mix.wav -ar 16000 -ac 1 reference.wav`. Listened to all three consecutive 12 s slices. Six intelligible lines, audible bells, steps and rising wind, final bell decays cleanly. Synthesized voices retain a mechanical cadence. This checks the mix before the separate MP4 encode.
