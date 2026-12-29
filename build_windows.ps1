# Compila dist/ArrivalTitles en Windows (Python 3.12) y ejecuta la autoprueba del .exe.
$ErrorActionPreference = "Stop"
if (-not $env:RUNNER_TEMP) { $env:RUNNER_TEMP = $env:TEMP }
function Run { & $args[0] $args[1..($args.Length - 1)]; if ($LASTEXITCODE) { throw "Falló: $args" } }

Run python -m pip install -q -r requirements.txt "pyinstaller>=6,<7"
New-Item -ItemType Directory -Force gen | Out-Null
$protos = (Get-ChildItem sdk/proto/sc/game/telemetry/v1/*.proto).Name | ForEach-Object { "sdk/proto/sc/game/telemetry/v1/$_" }
Run python -m grpc_tools.protoc -Isdk/proto --python_out=gen --grpc_python_out=gen @protos
Run python -m unittest -q test_places test_updater

Run python -m PyInstaller --noconfirm --clean --windowed --name ArrivalTitles `
    --paths . --paths gen --add-data "fonts;fonts" `
    --hidden-import sc.game.telemetry.v1.api_pb2 `
    --hidden-import sc.game.telemetry.v1.api_pb2_grpc `
    --hidden-import sc.game.telemetry.v1.types_pb2 `
    main_windows.py

$out = "dist/ArrivalTitles"
Copy-Item LEEME-Windows.txt, LICENSE-upstream, NOTICE-upstream $out
New-Item -ItemType Directory -Force "$out/SDK" | Out-Null
Copy-Item sdk/LICENSE, sdk/NOTICE "$out/SDK"

$report = Join-Path $PWD "selftest.txt"
$test = Start-Process "$out/ArrivalTitles.exe" -ArgumentList "--selftest", "`"$report`"" -PassThru
if (-not $test.WaitForExit(90000)) { $test.Kill(); throw "La autoprueba no terminó" }
Get-Content $report
if ($test.ExitCode) { throw "La autoprueba falló" }

# La actualizacion de verdad: el .exe nuevo sustituye una copia instalada.
$old = Join-Path $env:RUNNER_TEMP "instalado/ArrivalTitles"
New-Item -ItemType Directory -Force $old | Out-Null
Copy-Item "$out/*" $old -Recurse -Force
Set-Content "$old/LEEME-Windows.txt" "version anterior"
$apply = Start-Process "$out/ArrivalTitles.exe" -ArgumentList "--apply", "`"$old`"", "0", "--no-start" -PassThru
if (-not $apply.WaitForExit(90000)) { $apply.Kill(); throw "La actualizacion no termino" }
if ($apply.ExitCode) { throw "La actualizacion fallo" }
if ((Get-Content "$old/LEEME-Windows.txt" -Raw) -match "version anterior") { throw "No se sustituyo" }
if (Get-ChildItem $old -Filter *.old) { throw "Quedaron restos" }
Write-Output "actualizacion: ok"

Compress-Archive -Path $out -DestinationPath dist/ArrivalTitles-windows.zip -Force
$sum = (Get-FileHash dist/ArrivalTitles-windows.zip -Algorithm SHA256).Hash.ToLower()
Set-Content dist/ArrivalTitles-windows.zip.sha256 "$sum  ArrivalTitles-windows.zip"

# El instalador. WiX 5: las versiones siguientes piden aceptar la licencia de su cuota de mantenimiento.
Run dotnet tool install --global wix --version 5.0.2
$version = [regex]::Match((Get-Content version.py -Raw), 'VERSION = "([^"]+)"').Groups[1].Value
Run wix build installer.wxs -d "Version=$version" -d "Source=$out" -arch x64 -pdbtype none -o dist/ArrivalTitles-windows.msi
$sum = (Get-FileHash dist/ArrivalTitles-windows.msi -Algorithm SHA256).Hash.ToLower()
Set-Content dist/ArrivalTitles-windows.msi.sha256 "$sum  ArrivalTitles-windows.msi"
./test_msi.ps1
