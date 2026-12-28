<# HERMES OPCION E - reversion. Solo deshace lo creado por E_SETUP_ADMIN.ps1 (usuario con la etiqueta del proyecto, reglas del grupo HERMES_SANDBOX_E,
   ACEs de ese SID, credencial). No toca nada ajeno y NO borra carpetas: la carpeta de trabajo se ARCHIVA (renombra) con -ArchiveWork.
   Por defecto solo muestra el plan; -Apply desde PowerShell como administrador (misma cuenta). #>
[CmdletBinding()] param([switch]$Apply, [switch]$ArchiveWork, [string]$Owner = $env:USERNAME)
$ErrorActionPreference = 'Stop'; $Tag = 'HERMES-PROJECT-E v1'; $User = 'HermesSandbox'; $Grp = 'HERMES_SANDBOX_E'
$Work = 'C:\ProgramData\HermesSandbox'; $Cred = Join-Path $env:LOCALAPPDATA 'HermesSandbox\credential.clixml'
$me = [Security.Principal.WindowsIdentity]::GetCurrent(); $isAdmin = ([Security.Principal.WindowsPrincipal]$me).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if ($me.Name -notlike "*\$Owner") { Write-Host 'ABORTADO: cuenta incorrecta'; exit 2 }
if ($Apply -and -not $isAdmin) { Write-Host 'ABORTADO: -Apply requiere administrador'; exit 2 }
$u = Get-LocalUser -Name $User -ErrorAction SilentlyContinue; if ($u -and $u.Description -ne $Tag) { Write-Host "ABORTADO: '$User' no es de este proyecto"; exit 2 }
$mk = $null; if (Test-Path "$Work\markers.json") { $mk = Get-Content "$Work\markers.json" -Raw | ConvertFrom-Json }
$sid = if ($u) { $u.SID.Value } elseif ($mk) { $mk.sid } else { $null }
Write-Host "== HERMES E ROLLBACK: $(if($Apply){'APLICAR'}else{'PLAN'}) =="
$rl = Get-NetFirewallRule -Group $Grp -ErrorAction SilentlyContinue
Write-Host " reglas del grupo ${Grp}: $(@($rl).Count) | usuario: $(if($u){'existe'}else{'no'}) | SID conocido: $([bool]$sid) | credencial: $(Test-Path $Cred) | denegaciones: $(if($mk){$mk.deny_roots -join ','}else{'(sin markers)'})"
if (-not $Apply) { Write-Host 'Nada modificado. Usa -Apply (admin).'; exit 0 }
if ($rl) { $rl | Remove-NetFirewallRule }
if ($sid -and $mk) {
  foreach ($r in @($mk.deny_roots)) { Write-Host "Quitando denegacion en $r ..."; & icacls $r /remove:d "*$sid" /C | Out-Null }
  foreach ($d in @($mk.read_dirs)) { if (Test-Path $d) { & icacls $d /remove "*$sid" /C | Out-Null } }
}
if ($u) { Remove-LocalUser -Name $User }
if (Test-Path $Cred) { Move-Item $Cred "$Cred.revocada_$(Get-Date -Format yyyyMMdd_HHmmss)" }
if ($ArchiveWork -and (Test-Path $Work)) { Rename-Item $Work "HermesSandbox.archivada_$(Get-Date -Format yyyyMMdd_HHmmss)" } else { Write-Host "Se conserva $Work (evidencia). -ArchiveWork para archivarla." }
Write-Host 'REVERTIDO. (El perfil C:\Users\HermesSandbox, si llego a crearse, se puede quitar desde Configuracion > Cuentas.)'
