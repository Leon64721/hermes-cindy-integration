# Vigilante PASIVO del puerto TCP local 20128.
# Solo consulta Get-NetTCPConnection / Get-CimInstance. No captura trafico, no envia solicitudes,
# no registra linea de comandos, no detiene procesos, sin admin, sin persistencia.
# Termina solo: al identificar un propietario, al cumplirse 24 h, o si existe el archivo STOP.
param([string]$Dir = 'E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\audit')
$log   = Join-Path $Dir 'port20128_watch.log'
$stop  = Join-Path $Dir 'port20128_watch.STOP'
$start = Get-Date
$end   = $start.AddHours(24)
function Log($m){ Add-Content -Path $log -Value ("{0:yyyy-MM-dd HH:mm:ss} {1}" -f (Get-Date), $m) -Encoding UTF8 }
Log "INICIO vigilante PID=$PID, limite=$($end.ToString('yyyy-MM-dd HH:mm:ss')), intervalo=30s"
$checks = 0
while ((Get-Date) -lt $end) {
  if (Test-Path $stop) { Log "FIN: archivo STOP detectado (detenido manualmente). Comprobaciones=$checks"; exit 0 }
  $checks++
  $c = Get-NetTCPConnection -LocalPort 20128 -State Listen -ErrorAction SilentlyContinue
  if ($c) {
    foreach ($p in ($c.OwningProcess | Sort-Object -Unique)) {
      $proc = Get-CimInstance Win32_Process -Filter "ProcessId=$p" -ErrorAction SilentlyContinue
      $path = $proc.ExecutablePath
      $sig = 'n/d'; $pub = 'n/d'; $prod = 'n/d'; $co = 'n/d'
      if ($path) {
        $s = Get-AuthenticodeSignature -FilePath $path -ErrorAction SilentlyContinue
        $sig = [string]$s.Status; if ($s.SignerCertificate) { $pub = $s.SignerCertificate.Subject }
        $vi = (Get-Item -LiteralPath $path).VersionInfo; $prod = $vi.ProductName; $co = $vi.CompanyName
      }
      $par = Get-CimInstance Win32_Process -Filter "ProcessId=$($proc.ParentProcessId)" -ErrorAction SilentlyContinue
      Log ("OBSERVADO | PID=$p | Nombre=$($proc.Name) | Ruta=$path | Firma=$sig | Firmante=$pub | Producto=$prod | Empresa=$co | Padre=$($par.Name) $($par.ExecutablePath)")
    }
    Log "FIN: propietario identificado (ver linea OBSERVADO). Comprobaciones=$checks"
    exit 0
  }
  Start-Sleep -Seconds 30
}
Log "FIN: plazo de 24 h cumplido. NO OBSERVADO durante el periodo. Comprobaciones=$checks"
