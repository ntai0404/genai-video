param([ValidateSet('A','B')]$Cut, [switch]$Draft)
$ErrorActionPreference='Stop'
$files=Get-Content "$Cut.txt"
if($files.Length -ne 144) {throw $files.Length}
$files | ForEach-Object {"file '$_'";'option framerate 24';'duration 0.041667'} | Set-Content -Encoding ascii "$Cut.ffconcat"
$dst="$Cut.mp4"
$size='1280:720'
if ($Draft) { $dst="$Cut-draft.mp4"; $size='480:270' }
ffmpeg -benchmark -v info -y -f concat -safe 0 -i "$Cut.ffconcat" -i score/mix.wav -map 0:v:0 -map 1:a:0 -vf "scale=${size}:flags=spline:out_color_matrix=bt709,setsar=1,format=yuv420p" -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:v libx264 -threads 4 -preset medium -crf 14 -c:a aac -b:a 256k -ar 48000 -ac 2 -movflags +faststart "$dst"
if ($LASTEXITCODE) { throw $dst }
