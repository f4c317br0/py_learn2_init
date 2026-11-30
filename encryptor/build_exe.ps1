$ErrorActionPreference = 'Stop'

$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectDir

py -m pip install -r requirements.txt
py -m pip install 'pyinstaller>=6.0,<7.0'
py -m PyInstaller --noconfirm --clean --onedir --name Encryptor `
    --add-data 'templates;templates' `
    --add-data 'static;static' `
    --collect-all cryptography `
    --hidden-import archive_engine `
    --hidden-import crypto_engine `
    --hidden-import web_app `
    launch_app.py

if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller завершился с кодом $LASTEXITCODE"
}

Write-Host "Build complete: $ProjectDir\dist\Encryptor\Encryptor.exe"
