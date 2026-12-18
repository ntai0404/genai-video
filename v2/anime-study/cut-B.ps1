# Exposure sheet B. 1, 5, 9 ... are source poses, 0 is the new wing drawing.
ffmpeg -v error -y -i bridge.png -vf 'scale=480:270:flags=lanczos,setsar=1' -frames:v 1 cuts/bridge.png
if ($LASTEXITCODE) {throw 'Wing'}
$timeline = [ordered]@{
    signal = @(1,1,2,3,4,5,7,9,10,11,12,13,17,21,23,25,26,27,28,29,30,31,32,33)
    face = @(1,1,1,2,3,4,5,7,9,9,9,9,13,15,17,17,18,20,21,21,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45,45,45,45)
    turn = @(1,1,2,3,5,7,9,11,13,16,17,19,21,23,25,26,28,29,31,33,34,35,36,37,39,41,42,43,44,45)
    sea2 = @(1,2,3,4,5,7,9,11,13,14,15,17,18,20,21,22,23,24,25,26,27,28,29,29,0,0,33,34,35,36,37,37,38,40,41,42,43,44,45,45,45,45)
}
$frames=foreach ($s in $timeline.Keys) {
    foreach ($i in $timeline[$s]) {
        if($i -eq 0) {'cuts/bridge.png'} else {"flow-$s/{0:D3}.png" -f $i}
    }
}
if($frames.Length -ne 144){throw $frames.Length}
$frames | Set-Content -Encoding ascii B.txt
