$ErrorActionPreference = "Stop"
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (!(Test-Path -LiteralPath $python)) { throw "Ejecuta setup.bat primero." }
& $python (Join-Path $PSScriptRoot "manage.py") comprobar_bd
if ($LASTEXITCODE -ne 0) { throw "Verifica la conexion a la base de datos." }
$nombre = "AgendaCentralizada-Cumpleanos-" + (Split-Path -Leaf $PSScriptRoot)
$accion = New-ScheduledTaskAction -Execute $python -Argument "manage.py cumpleanos" -WorkingDirectory $PSScriptRoot
$trigger = New-ScheduledTaskTrigger -Daily -At "08:00"
$preferencias = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
$usuario = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal = New-ScheduledTaskPrincipal -UserId $usuario -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $nombre -Action $accion -Trigger $trigger -Settings $preferencias -Principal $principal -Description "Solo borradores locales de cumpleanos de Agenda Centralizada." | Out-Null
Write-Host "Tarea registrada para las 08:00 (hora del equipo). Solo borradores locales."
Write-Host $nombre
