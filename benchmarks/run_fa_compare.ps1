# Comparacion reversible y aislada: A=referencia, B=Flash Attention, C=FA + KV Q8_0.
# Servidor TEMPORAL de Ollama solo en 127.0.0.1:11500 (variables solo en el entorno de este proceso).
# No toca el servidor principal (11434) ni variables globales. Un servidor y una solicitud a la vez.
$ErrorActionPreference = 'Stop'
$b   = 'E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\benchmarks'
$ol  = (Get-Command ollama).Source
$py  = 'C:\Python314\python.exe'
$port = 11500
$configs = @(
  @{ Name='A_referencia';  Env=@{} },
  @{ Name='B_flash';       Env=@{ OLLAMA_FLASH_ATTENTION='1' } },
  @{ Name='C_flash_q8';    Env=@{ OLLAMA_FLASH_ATTENTION='1'; OLLAMA_KV_CACHE_TYPE='q8_0' } }
)
foreach ($c in $configs) {
  $log = "$b\fa_$($c.Name)_server.log"
  $psi = New-Object System.Diagnostics.ProcessStartInfo
  $psi.FileName = $ol; $psi.Arguments = 'serve'; $psi.UseShellExecute = $false
  $psi.RedirectStandardError = $true; $psi.RedirectStandardOutput = $true; $psi.CreateNoWindow = $true
  $psi.EnvironmentVariables['OLLAMA_HOST']   = "127.0.0.1:$port"
  $psi.EnvironmentVariables['OLLAMA_MODELS'] = 'E:\Ollama_Models'
  $psi.EnvironmentVariables['OLLAMA_VULKAN'] = 'true'
  $psi.EnvironmentVariables['OLLAMA_DEBUG']  = 'INFO'
  foreach ($k in $c.Env.Keys) { $psi.EnvironmentVariables[$k] = $c.Env[$k] }
  $p = [System.Diagnostics.Process]::Start($psi)
  $errTask = $p.StandardError.ReadToEndAsync()
  $ready = $false
  for ($i=0; $i -lt 30; $i++) { Start-Sleep 1; try { Invoke-RestMethod "http://127.0.0.1:$port/api/version" -TimeoutSec 2 | Out-Null; $ready=$true; break } catch {} }
  if (-not $ready) { "[$($c.Name)] servidor no arranco" | Add-Content "$b\fa_compare.log"; taskkill /T /F /PID $p.Id | Out-Null; continue }
  $env:BENCH_PORT = "$port"; $env:BENCH_FILL = '0.25'
  & $py -I "$b\ladder_ollama.py" qwen2.5-coder:14b 8192 0.5 "$b\fa_$($c.Name).json" *> "$b\fa_$($c.Name)_client.log"
  Remove-Item Env:BENCH_PORT, Env:BENCH_FILL -ErrorAction SilentlyContinue
  Start-Sleep 3
  taskkill /T /F /PID $p.Id | Out-Null
  Start-Sleep 2
  try { $errTask.Wait(3000) | Out-Null; $errTask.Result | Set-Content $log -Encoding UTF8 } catch {}
  "[$($c.Name)] terminado" | Add-Content "$b\fa_compare.log"
  Start-Sleep 5
}
"FIN" | Add-Content "$b\fa_compare.log"
