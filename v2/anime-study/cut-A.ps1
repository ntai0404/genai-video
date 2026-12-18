# Frame exposures at 24 per second. The lamp's first response is at frame 12.
$shots=[ordered]@{
 signal = @(5,3,2,2,1,2,2,3,4)
 face   = @(6,2,4,2,3,5,3,4,4,3,4,8)
 turn   = @(4,2,2,2,2,2,2,2,2,2,3,5)
 sea2   = @(3,2,2,2,3,3,4,4,4,4,5,6)
}
$frames=foreach ($s in $shots.Keys) {
    $i=0
    foreach ($length in $shots[$s]) {
        $i++
        1..$length | ForEach-Object { "cuts/$s-$i.png" }
    }
}
if($frames.Length -ne 144){throw $frames.Length}
$frames | Set-Content -Encoding ascii A.txt
