# B01 - Verificacion y descarga autorizada de qwen3.5:9b (opcion B).
# Ejecutar en PowerShell NORMAL (sin administrador):
#   powershell -NoProfile -File E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\scripts\B01_pull_qwen35_9b.ps1
# Solo descarga ESE modelo con la instalacion de Ollama existente. No cambia configuracion,
# no toca otros modelos, no establece modelo predeterminado, no usa red salvo el pull oficial.
# Resultado: PASS / FAIL / BLOCKED en reports\B01_resultado.json y reports\B01_pull_qwen35_9b.log
$ErrorActionPreference = 'Stop'
$Model     = 'qwen3.5:9b'
$Ollama    = 'C:\Users\LEON6\AppData\Local\Programs\Ollama\ollama.exe'
$Reports   = 'E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\reports'
$Log       = Join-Path $Reports 'B01_pull_qwen35_9b.log'
$Json      = Join-Path $Reports 'B01_resultado.json'
$PullOut   = Join-Path $Reports 'B01_pull_raw.txt'
$MinFreeGiB = 20          # espacio minimo libre en E:
$MinRamGiB  = 5           # RAM disponible minima para no competir con otras cargas
$PullTimeoutMin = 60      # limite de tiempo de la descarga
$res = [ordered]@{ id='B01'; model=$Model; start=(Get-Date -Format s); status='FAIL'; reason=''; checks=[ordered]@{} }

function W($m){ $l = "{0:s} {1}" -f (Get-Date), $m; Write-Host $l; Add-Content -Path $Log -Value $l -Encoding utf8 }
function Finish($status,$reason){
  $res.status=$status; $res.reason=$reason; $res.end=(Get-Date -Format s)
  ($res | ConvertTo-Json -Depth 5) | Set-Content -Path $Json -Encoding utf8
  W "RESULTADO B01: $status - $reason"
  if($status -eq 'PASS'){ exit 0 } elseif($status -eq 'BLOCKED'){ exit 2 } else { exit 1 }
}
try {
  if(-not (Test-Path $Reports)){ throw "No existe $Reports" }
  # 1. Privilegios: detenerse si es administrador
  $p = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
  $admin = $p.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
  $res.checks.admin = $admin; W "Administrador=$admin"
  if($admin){ Finish 'BLOCKED' 'Sesion con privilegios administrativos; no se descarga nada.' }

  # 2. Entradas y entorno
  if(-not (Test-Path $Ollama)){ Finish 'BLOCKED' "No se encuentra $Ollama" }
  $ver = (& $Ollama --version) -join ' '; $res.checks.ollama_version = $ver; W $ver
  $free = [math]::Round((Get-PSDrive E).Free/1GB,1); $res.checks.disk_free_GiB = $free; W "Disco E libre GiB: $free"
  if($free -lt $MinFreeGiB){ Finish 'BLOCKED' "Espacio libre insuficiente ($free GiB)" }
  $ram = [math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB,1); $res.checks.ram_free_GiB = $ram; W "RAM libre GiB: $ram"
  if($ram -lt $MinRamGiB){ Finish 'BLOCKED' "RAM disponible baja ($ram GiB); cierre otras cargas." }
  try { $null = Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/version' -TimeoutSec 5 } catch { Finish 'BLOCKED' 'El servidor Ollama local no responde en 127.0.0.1:11434' }

  # 3. Descarga oficial con limite de tiempo (solo el hijo propio)
  W "ollama pull $Model (limite $PullTimeoutMin min)"
  $proc = Start-Process -FilePath $Ollama -ArgumentList @('pull',$Model) -NoNewWindow -PassThru `
          -RedirectStandardOutput $PullOut -RedirectStandardError "$PullOut.err"
  $null = $proc.Handle   # retener el handle para que ExitCode sea legible (fallo v1: ExitCode vacio)
  if(-not $proc.WaitForExit($PullTimeoutMin*60*1000)){
    Stop-Process -Id $proc.Id -Force; Finish 'FAIL' "Tiempo de descarga excedido ($PullTimeoutMin min); proceso propio detenido."
  }
  $res.checks.pull_exit = $proc.ExitCode
  if($proc.ExitCode -ne 0){ Finish 'FAIL' "ollama pull termino con codigo $($proc.ExitCode)" }

  # 4. Verificacion de metadatos (API local, solo lectura)
  $body = @{ model=$Model } | ConvertTo-Json
  $show = Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/show' -Method Post -Body $body -ContentType 'application/json' -TimeoutSec 30
  $tag  = (Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/tags' -TimeoutSec 15).models | Where-Object { $_.name -eq $Model }
  if(-not $tag){ Finish 'FAIL' 'El modelo no aparece en /api/tags tras el pull' }
  $mi = $show.model_info
  $ctx = ($mi.PSObject.Properties | Where-Object { $_.Name -like '*.context_length' } | Select-Object -First 1).Value
  $res.checks.name         = $tag.name
  $res.checks.digest       = $tag.digest
  $res.checks.size_bytes   = $tag.size
  $res.checks.size_GiB     = [math]::Round($tag.size/1GB,2)
  $res.checks.quantization = $show.details.quantization_level
  $res.checks.architecture = $mi.'general.architecture'
  $res.checks.parameters   = $show.details.parameter_size
  $res.checks.context_declared = $ctx
  $res.checks.capabilities = $show.capabilities
  $res.checks.template_has_tools = [bool]($show.template -match 'tools?')
  foreach($k in $res.checks.Keys){ W ("  {0} = {1}" -f $k, ($res.checks[$k] -join ',')) }
  Finish 'PASS' 'Descarga y metadatos verificados.'
} catch {
  Finish 'FAIL' ("Excepcion: " + $_.Exception.Message)
}
