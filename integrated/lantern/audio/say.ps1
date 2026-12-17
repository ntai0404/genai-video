$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
Add-Type -AssemblyName System.Speech
$s=New-Object System.Speech.Synthesis.SpeechSynthesizer
$i=0
foreach($line in (Get-Content lines.json -Raw | ConvertFrom-Json)){
    $s.SelectVoice("Microsoft $($line[1]) Desktop")
    $s.Rate=if($line[1] -eq 'David'){-3}else{-1}
    $s.SetOutputToWaveFile((Join-Path $PSScriptRoot "line$i.wav"))
    $s.Speak($line[2])
    $s.SetOutputToNull()
    $i++
}
$s.Dispose()
