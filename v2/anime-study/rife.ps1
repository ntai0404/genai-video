# Run only inside the local study folder, with the portable upstream release unpacked under tools.
$ErrorActionPreference='Stop'
$clock=[System.Diagnostics.Stopwatch]::StartNew()
foreach ($shot in 'signal','face','turn','sea2') {
    $n=12
    if ($shot -eq 'signal') { $n=9 }
    New-Item -Force -ItemType Directory -Path "keys-$shot","flow-$shot" | Out-Null
    foreach ($i in 1..$n) {
        Copy-Item "cuts/$shot-$i.png" ("keys-$shot/{0:D2}.png" -f $i)
    }
    Push-Location tools/rife-ncnn-vulkan-20221029-windows
    try {
        .\rife-ncnn-vulkan.exe -m rife-v4.6 -g 0 -i "../../keys-$shot" -o "../../flow-$shot" -n ($n * 4) -f "%03d.png"
        if ($LASTEXITCODE) {throw $shot}
    } finally { Pop-Location }
    Write-Output "$shot $($clock.Elapsed.TotalSeconds)"
}
