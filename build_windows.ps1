# Compila dist/ArrivalTitles en Windows (Python 3.12) y ejecuta la autoprueba del .exe.
$ErrorActionPreference = "Stop"
function Run { & $args[0] $args[1..($args.Length - 1)]; if ($LASTEXITCODE) { throw "Falló: $args" } }

Run python -m pip install -q -r requirements.txt "pyinstaller>=6,<7"
New-Item -ItemType Directory -Force gen | Out-Null
$protos = (Get-ChildItem sdk/proto/sc/game/telemetry/v1/*.proto).Name | ForEach-Object { "sdk/proto/sc/game/telemetry/v1/$_" }
Run python -m grpc_tools.protoc -Isdk/proto --python_out=gen --grpc_python_out=gen @protos
Run python -m unittest -q test_places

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
