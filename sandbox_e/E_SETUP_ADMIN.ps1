<#
 HERMES OPCION E - configuracion administrativa UNICA (candidato; NO ejecutado hasta que el titular lo revise).
 Por defecto SOLO MUESTRA EL PLAN (no cambia nada, no necesita administrador). Para aplicar: -Apply desde PowerShell ELEVADO
 abierta con la MISMA cuenta de siempre (la del titular) - necesario para que la credencial protegida (DPAPI) la lea Cindy despues.
 Crea/ toca SOLO: usuario HermesSandbox (estandar), 3 reglas de Firewall del grupo HERMES_SANDBOX_E (limitadas a ese usuario),
 C:\ProgramData\HermesSandbox, lectura en 4 subcarpetas de la instalacion de Hermes, una ACE de DENEGACION para HermesSandbox en E:\
 (y en D:\ solo con -ProtectD) y el archivo de credencial protegido. No toca UAC, Defender, cortafuegos global, cuentas/reglas ajenas
 (incluidas CodexSandbox*), servicios, tareas, inicio de Cindy ni proyectos. La contrasena es aleatoria, nunca se imprime ni se guarda en claro.
#>
[CmdletBinding()]
param([switch]$Apply, [switch]$ProtectD, [switch]$SkipFileBoundary, [string]$Owner = $env:USERNAME)
$ErrorActionPreference = 'Stop'
$Tag = 'HERMES-PROJECT-E v1'; $User = 'HermesSandbox'; $Grp = 'HERMES_SANDBOX_E'; $ProxyPort = 11592
$Work = 'C:\ProgramData\HermesSandbox'; $Cred = Join-Path $env:LOCALAPPDATA 'HermesSandbox\credential.clixml'
$HB = Join-Path $env:LOCALAPPDATA 'hermes'; $ReadDirs = @('bin', 'hermes-agent', 'installs', 'runtime') | ForEach-Object { Join-Path $HB $_ }
$me = [Security.Principal.WindowsIdentity]::GetCurrent(); $meSid = $me.User.Value
$isAdmin = ([Security.Principal.WindowsPrincipal]$me).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
function Say($m) { Write-Host $m }
function Stop-Now($m) { Write-Host "ABORTADO: $m" -ForegroundColor Red; exit 2 }
Say "== HERMES OPCION E: $(if($Apply){'APLICAR'}else{'PLAN (no cambia nada)'}) =="
if ($me.Name -notlike "*\$Owner") { Stop-Now "esta sesion es '$($me.Name)', debe ser la cuenta $Owner (la credencial protegida se cifra para esa cuenta)" }
if ($Apply -and -not $isAdmin) { Stop-Now 'para -Apply abre PowerShell COMO ADMINISTRADOR (misma cuenta).' }
# --- condiciones previas (solo lectura)
$u = Get-LocalUser -Name $User -ErrorAction SilentlyContinue
if ($u -and $u.Description -ne $Tag) { Stop-Now "ya existe un usuario '$User' que NO es de este proyecto (descripcion distinta). No se toca." }
$dyn = $null; foreach ($line in (netsh int ipv4 show dynamicport tcp)) { if ($line -match ':\s*(\d{4,5})\s*$' -and -not $dyn) { $dyn = [int]$Matches[1] } }
if (-not $dyn -or $dyn -lt 49152) { Stop-Now "no se pudo confirmar que el rango dinamico TCP empieza en >=49152 (leido: $dyn): el diseno de puertos de loopback no es valido." }
foreach ($d in $ReadDirs) { if (-not (Test-Path $d)) { Stop-Now "no existe $d (instalacion de Hermes distinta de la esperada)" } }
$roots = @('E:\'); if ($ProtectD) { $roots += 'D:\' }; foreach ($r in $roots) { if (-not (Test-Path $r)) { Stop-Now "no existe la unidad $r" } }
$rules = @(
  @{N = "${Grp}_block_external"; P = 'Any'; A = @('0.0.0.0-126.255.255.255', '128.0.0.0-255.255.255.255', '::2-ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff'); Port = $null},
  @{N = "${Grp}_block_loopback_tcp"; P = 'TCP'; A = @('127.0.0.0/8', '::1'); Port = @("1-$($ProxyPort-1)", "$($ProxyPort+1)-$($dyn-1)")},
  @{N = "${Grp}_block_loopback_udp"; P = 'UDP'; A = @('127.0.0.0/8', '::1'); Port = $null})
Say "`nCAMBIOS PREVISTOS:"
Say " 1. Usuario local estandar '$User' ($(if($u){'YA EXISTE (es nuestro)'}else{'se CREA'})), contrasena aleatoria, no administrador, grupo Usuarios."
Say " 2. Credencial protegida (DPAPI, solo la cuenta $Owner): $Cred"
Say " 3. Carpeta de trabajo $Work (\run, \home) con Modify solo para $User, control total para $Owner/Admin/SYSTEM."
Say " 4. Lectura+ejecucion para $User en: $($ReadDirs -join '; ')   (NO en config, sesiones, memorias ni claves de Hermes)"
foreach ($r in $rules) { Say " 5. Regla Firewall '$($r.N)': Outbound BLOCK, solo usuario $User, $($r.P), remoto $($r.A -join ',')$(if($r.Port){' puertos '+($r.Port -join ',')})" }
Say "    => unico puerto loopback TCP permitido por debajo de $dyn : $ProxyPort (proxy). >= $dyn queda abierto (Python/asyncio necesita socketpair en loopback efimero): LIMITACION documentada."
if (-not $SkipFileBoundary) { Say " 6. ACE de DENEGACION (heredable, control total) para $User en: $($roots -join ', ')  <- propaga a TODO el contenido de la unidad (solo metadatos; puede tardar decenas de minutos). Se anota en $Work\markers.json"; Say "    (E:\ concede 'Usuarios autentificados: Modificar' a TODOS los usuarios nuevos: sin esta denegacion HermesSandbox leeria y escribiria en E:\PROYECTOS, PAPER SQX, MT5_DEMO*, etc.)" }
else { Say " 6. (omitido: -SkipFileBoundary) HermesSandbox TENDRIA acceso heredado a E:\ -> el aislamiento de archivos NO se cumpliria." }
if (-not $Apply) { Say "`nPLAN completo. Nada modificado. Para aplicar: PowerShell como administrador (cuenta $Owner) -> .\E_SETUP_ADMIN.ps1 -Apply   [-ProtectD]"; exit 0 }
# --- aplicar
$ts = Get-Date -Format 'yyyyMMdd_HHmmss'; New-Item -ItemType Directory -Force -Path $Work | Out-Null; $ev = @{inicio = $ts; hecho = @()}
try {
  if (-not $u) {
    $b = New-Object byte[] 24; [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b)
    $sec = ConvertTo-SecureString ([Convert]::ToBase64String($b) + 'aA1!') -AsPlainText -Force; [Array]::Clear($b, 0, $b.Length)
    New-LocalUser -Name $User -Password $sec -FullName 'Hermes sandbox (proyecto E)' -Description $Tag -PasswordNeverExpires -UserMayNotChangePassword -AccountNeverExpires | Out-Null
    Get-LocalGroup -SID 'S-1-5-32-545' | Add-LocalGroupMember -Member $User
    New-Item -ItemType Directory -Force -Path (Split-Path $Cred) | Out-Null
    (New-Object System.Management.Automation.PSCredential(".\$User", $sec)) | Export-Clixml -Path $Cred
    & icacls (Split-Path $Cred) /inheritance:r /grant:r "*${meSid}:(OI)(CI)F" | Out-Null; $sec = $null
    $ev.hecho += 'usuario+credencial'
  } elseif (-not (Test-Path $Cred)) { Stop-Now "el usuario existe pero falta la credencial protegida: ejecuta antes E_ROLLBACK_ADMIN.ps1 -Apply y vuelve a aplicar" }
  $hs = (Get-LocalUser -Name $User).SID.Value
  if ((Get-LocalGroupMember -SID 'S-1-5-32-544' | Where-Object { $_.SID.Value -eq $hs })) { Stop-Now "$User es administrador: inaceptable" }
  New-Item -ItemType Directory -Force -Path "$Work\run", "$Work\home" | Out-Null
  & icacls $Work /inheritance:r /grant:r '*S-1-5-18:(OI)(CI)F' '*S-1-5-32-544:(OI)(CI)F' "*${meSid}:(OI)(CI)F" "*${hs}:(OI)(CI)M" | Out-Null; $ev.hecho += 'carpeta'
  foreach ($d in $ReadDirs) { & icacls $d /grant "*${hs}:(OI)(CI)RX" | Out-Null }; $ev.hecho += 'lectura_hermes'
  foreach ($r in $rules) { if (-not (Get-NetFirewallRule -DisplayName $r.N -ErrorAction SilentlyContinue)) {
      $p = @{DisplayName = $r.N; Group = $Grp; Direction = 'Outbound'; Action = 'Block'; Profile = 'Any'; Protocol = $r.P; RemoteAddress = $r.A; LocalUser = "D:(A;;CC;;;$hs)"; Enabled = 'True'}
      if ($r.Port) { $p.RemotePort = $r.Port }; New-NetFirewallRule @p | Out-Null } }; $ev.hecho += 'firewall'
  $mk = @{sid = $hs; owner_sid = $meSid; deny_roots = @(); read_dirs = $ReadDirs; dyn_start = $dyn; tag = $Tag}
  if (-not $SkipFileBoundary) { foreach ($r in $roots) { Say "Denegando $User en $r (puede tardar; no cierres la ventana)..."; $t = Get-Date
      & icacls $r /deny "*${hs}:(OI)(CI)F" /C | Out-Null; $mk.deny_roots += $r; Say "   hecho en $([int]((Get-Date)-$t).TotalMinutes) min" } ; $ev.hecho += 'denegacion_archivos' }
  $mk | ConvertTo-Json | Set-Content -Path "$Work\markers.json" -Encoding UTF8
  $ev.fin = Get-Date -Format 'yyyyMMdd_HHmmss'; $ev | ConvertTo-Json | Set-Content -Path "$Work\EVIDENCE_setup_$ts.json" -Encoding UTF8
  Say "`nLISTO. Evidencia: $Work\EVIDENCE_setup_$ts.json. Avisa a Cindy: 'E aplicada'. Reversion: E_ROLLBACK_ADMIN.ps1 -Apply"
} catch { Write-Host "ERROR: $($_.Exception.Message). Estado parcial: ejecuta E_ROLLBACK_ADMIN.ps1 -Apply para limpiar lo creado por este proyecto." -ForegroundColor Red; exit 3 }
