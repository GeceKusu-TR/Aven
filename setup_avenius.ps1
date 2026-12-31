$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $root
$logPath = Join-Path $root 'avenius-setup.log'
$env:PIP_PROGRESS_BAR = 'on'
$env:PIP_NO_INPUT = '1'
$env:PYTHONUNBUFFERED = '1'

function Invoke-LoggedCommand {
    param(
        [Parameter(Mandatory = $true)][string]$FilePath,
        [Parameter(Mandatory = $true)][string[]]$Arguments,
        [Parameter(Mandatory = $true)][string]$FailureMessage
    )
    & $FilePath @Arguments 2>&1 | Tee-Object -FilePath $logPath -Append
    if ($LASTEXITCODE -ne 0) { throw $FailureMessage }
}

Set-Content -LiteralPath $logPath -Value "Avenius kurulum kaydı - $(Get-Date -Format s)" -Encoding UTF8
Write-Host "Kurulum günlüğü: $logPath"
Write-Progress -Activity 'Avenius hazırlanıyor' -Status 'Python ortamı kontrol ediliyor' -PercentComplete 5

$python = Get-Command py -ErrorAction SilentlyContinue
if ($python) {
    & py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)"
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.10 veya üstü gerekli.' }
    $bootstrap = @('-3', '-m', 'venv', '.venv-avenius')
    Invoke-LoggedCommand -FilePath 'py' -Arguments $bootstrap `
        -FailureMessage 'Avenius sanal ortamı oluşturulamadı.'
} else {
    & python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)"
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.10 veya üstü gerekli.' }
    Invoke-LoggedCommand -FilePath 'python' -Arguments @('-m', 'venv', '.venv-avenius') `
        -FailureMessage 'Avenius sanal ortamı oluşturulamadı.'
}

$venvPython = Join-Path $root '.venv-avenius\Scripts\python.exe'
Write-Progress -Activity 'Avenius hazırlanıyor' -Status 'pip güncelleniyor' -PercentComplete 15
Write-Host '[1/4] pip güncelleniyor...'
Invoke-LoggedCommand -FilePath $venvPython `
    -Arguments @('-m', 'pip', 'install', '--progress-bar', 'on', '--upgrade', 'pip') `
    -FailureMessage 'pip kurulumu başarısız.'

Write-Progress -Activity 'Avenius hazırlanıyor' `
    -Status 'Eğitim paketleri indiriliyor; ayrıntılar terminalde ve günlükte' -PercentComplete 30
Write-Host '[2/4] Eğitim paketleri indiriliyor ve kuruluyor...'
Invoke-LoggedCommand -FilePath $venvPython `
    -Arguments @('-m', 'pip', 'install', '--progress-bar', 'on', '-r',
        (Join-Path $root 'requirements-avenius-training.txt')) `
    -FailureMessage 'Avenius eğitim paketleri kurulamadı.'

$dataPath = Join-Path $root 'data.json'
if (-not (Test-Path -LiteralPath $dataPath)) {
    Write-Progress -Activity 'Avenius hazırlanıyor' -Status '10.001 eğitim kaydı hazırlanıyor' -PercentComplete 65
    Write-Host '[3/4] 10.001 Türkçe eğitim kaydı hazırlanıyor...'
    Invoke-LoggedCommand -FilePath $venvPython `
        -Arguments @((Join-Path $root 'scripts\prepare_avenius_data.py'),
            '--source', (Join-Path $root 'data\turkish_qa_corpus.json'),
            '--output', $dataPath) `
        -FailureMessage 'Eğitim verisi hazırlanamadı.'
} else {
    Write-Host '[3/4] Mevcut data.json korunuyor.'
}

Write-Progress -Activity 'Avenius hazırlanıyor' -Status 'Model indiriliyor, eğitiliyor ve ONNX INT8 dışa aktarılıyor' -PercentComplete 75
Write-Host '[4/4] Model indiriliyor/eğitiliyor; eğitim ilerlemesi aşağıda gösterilecek...'
Invoke-LoggedCommand -FilePath $venvPython `
    -Arguments @((Join-Path $root 'scripts\train_avenius.py'), '--data', $dataPath) `
    -FailureMessage 'Avenius eğitim/export adımı başarısız.'
Write-Progress -Activity 'Avenius hazırlanıyor' -Completed
Write-Host 'Avenius kuruldu ve model paketi hazır.'
Write-Host "Günlük: $logPath"
