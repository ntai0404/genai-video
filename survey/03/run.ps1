$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
Push-Location ../../runs/upstream/03
node core/cli.mjs render algorithm-manim-canvas --duration 8 --fps 24 --out ../../../survey/03/visual.mp4
Pop-Location
$a='../../runs/upstream/03/core/audio'
python -B "$a/tts_align.py" --offline --text "Which path is shorter?" --out-wav fallback.wav --out-srt fallback.srt
ffmpeg -hide_banner -i fallback.wav -af volumedetect -f null - 2>&1 | Select-String 'mean_volume|max_volume'
Add-Type -AssemblyName System.Speech
$s=New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.SelectVoice('Microsoft Zira Desktop')
$s.SetOutputToWaveFile((Join-Path (Get-Location) 'line1.wav'))
$s.Speak("How can we cross this river?")
$s.SetOutputToNull()
$s.SelectVoice('Microsoft David Desktop')
$s.SetOutputToWaveFile((Join-Path (Get-Location) 'line2.wav'))
$s.Speak("Watch the two searches spread out.")
$s.Dispose()
ffmpeg -v error -y -i line1.wav -i line2.wav -filter_complex "[1:a]adelay=3450:all=1[d];[0:a][d]amix=inputs=2:normalize=0,aresample=48000" -ac 2 dialogue.wav
python -B "$a/mix_master.py" --duration 8 --voice dialogue.wav --bgm minimal_pad --bgm-gain 0.21 --events-json cues.json --out mix.wav
if($LASTEXITCODE){exit 1}
ffmpeg -v error -y -i visual.mp4 -i mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -t 8 voices.mp4
ffmpeg -v error -y -i voices.mp4 -vn -ac 1 -ar 16000 listen.wav
python measure.py
