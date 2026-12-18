# Original picture edit of Hoi Am. Run in runs/anime-study.
$ErrorActionPreference = 'Stop'
New-Item -Force -ItemType Directory cuts | Out-Null
foreach ($s in 'signal','face','turn','sea2') {
    # Registration marks measured on the four actual contact prints.
    $x = 9,492,974
    $y = 5,276,547,819
    $size = '464:260'
    if ($s -eq 'signal') {
        $x = 7,564,1121
        $y = 4,317,631
        $size = '544:306'
    }
    $n=$x.length*$y.length
    $spans = (1..$n | ForEach-Object { "[c$_]" }) -join ''
    $filter="split=$n$spans"
    $maps=@()
    $i=0
    foreach ($top in $y) {
        foreach ($left in $x) {
            $i++
            $filter += ";[c$i]crop=${size}:${left}:$top,scale=480:270:flags=lanczos,setsar=1[k$i]"
            $maps += @('-map',"[k$i]",'-frames:v','1', '-threads','1',"cuts/$s-$i.png")
        }
    }
    ffmpeg -hide_banner -loglevel error -y -i "$s.png" -filter_complex $filter @maps
    if ($LASTEXITCODE) { throw $s }
}
