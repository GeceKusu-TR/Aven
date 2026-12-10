$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot ".."))
$project = Join-Path $root "android\aven-link"
$gradle = Join-Path $project "gradlew.bat"

if (-not (Test-Path $gradle)) {
    throw "Aven Link Gradle Wrapper bulunamadi: $gradle"
}

if (-not $env:ANDROID_HOME -and $env:ANDROID_SDK_ROOT) {
    $env:ANDROID_HOME = $env:ANDROID_SDK_ROOT
}

Push-Location $project
try {
    & $gradle test ":app:assembleDebug"
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
    Write-Host "APK hazir: $project\app\build\outputs\apk\debug\app-debug.apk"
    Write-Host "Kurulum otomatik yapilmadi; gerekirse adb install -r ile acikca kur."
}
finally {
    Pop-Location
}
