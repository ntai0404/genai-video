Set-Location $PSScriptRoot
Copy-Item ../01/station.png station.png
python -B ../../runs/upstream/03/core/audio/mix_master.py --duration 8 --bgm bento_warm --events-json cues.json --out score.wav
if($LASTEXITCODE){exit 1}
node ../../node_modules/givemotion/src/cli.js render index.html -o visual.mp4
if($LASTEXITCODE){exit 1}
ffmpeg -v error -y -i visual.mp4 -i score.wav -map 0:v -map 1:a -c:v copy -c:a aac -t 8 letter.mp4
