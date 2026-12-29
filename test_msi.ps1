# Instala, actualiza y desinstala el MSI de verdad (pensado para el runner de GitHub).
$ErrorActionPreference = "Stop"
$app = Join-Path $env:LOCALAPPDATA "Programs\ArrivalTitles"
$exe = Join-Path $app "ArrivalTitles.exe"
$menu = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Arrival Titles.lnk"
$run = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run"

function Msi($action, $file) {
    $p = Start-Process msiexec -ArgumentList $action, "`"$file`"", "/qn", "/norestart", "/l*v", "msi.log" -PassThru
    if (-not $p.WaitForExit(180000)) { $p.Kill(); throw "msiexec no terminó" }
    if ($p.ExitCode) { Get-Content msi.log -Tail 40; throw "msiexec $action devolvió $($p.ExitCode)" }
}

$first = (Resolve-Path dist/ArrivalTitles-windows.msi).Path
Msi "/i" $first
if (-not (Test-Path $exe) -or -not (Test-Path "$app\msi.txt") -or -not (Test-Path $menu)) { throw "Instalación incompleta" }
$report = Join-Path $PWD "selftest-msi.txt"
$test = Start-Process $exe -ArgumentList "--selftest", "`"$report`"" -PassThru
if (-not $test.WaitForExit(90000) -or $test.ExitCode) { Get-Content $report; throw "El instalado no pasa la autoprueba" }
Write-Output "msi instalar: ok"

# Actualizar: con el arranque puesto, el vigilante vuelve a quedar corriendo.
if (-not (Test-Path $run)) { New-Item $run -Force | Out-Null }
Set-ItemProperty $run -Name ArrivalTitles -Value "C:\viejo\ArrivalTitles.exe --watch"
wix build installer.wxs -d Version=99.0.0 -d Source=dist/ArrivalTitles -arch x64 -o "$env:RUNNER_TEMP\next.msi"
if ($LASTEXITCODE) { throw "No se compiló el MSI de prueba" }
Msi "/i" "$env:RUNNER_TEMP\next.msi"
Start-Sleep 5
if ((Get-ItemPropertyValue $run ArrivalTitles) -notlike "*$exe*--watch") { throw "El arranque no apunta a lo instalado" }
if (-not (Get-Process ArrivalTitles -ErrorAction SilentlyContinue)) { throw "El vigilante no arrancó" }
Write-Output "msi actualizar: ok"

Msi "/x" "$env:RUNNER_TEMP\next.msi"
Start-Sleep 3
if (Test-Path $app) { Get-ChildItem $app -Recurse; throw "Quedaron archivos" }
if (Test-Path $menu) { throw "Quedó el acceso del menú" }
if (Get-ItemProperty $run -Name ArrivalTitles -ErrorAction SilentlyContinue) { throw "Quedó el arranque" }
if (Get-Process ArrivalTitles -ErrorAction SilentlyContinue) { throw "Quedó un proceso" }
Write-Output "msi desinstalar: ok"
