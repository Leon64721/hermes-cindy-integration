# Lanza hermes.exe con HERMES_HOME del sandbox y un entorno construido con lista explicita de variables
# (NO hereda OPENAI_*/GEMINI_*/ANTHROPIC_*). Argumentos como lista; sin shell. Uso:
#   . .\hermes_clean.ps1; Invoke-HermesClean -Args @('tools','--summary') -Cwd <dir>
function Invoke-HermesClean {
  param([string[]]$Args, [string]$Cwd = 'E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\sandbox\workspace_synth',
        [string]$HermesHome = 'E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\sandbox\hermes_home_test', [int]$TimeoutMs = 180000,
        [hashtable]$ExtraEnv = @{})
  $base = 'E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\sandbox'
  $psi = New-Object System.Diagnostics.ProcessStartInfo
  $psi.FileName = "$env:LOCALAPPDATA\hermes\bin\hermes.exe"
  foreach ($a in $Args) { [void]$psi.ArgumentList.Add($a) }
  $psi.WorkingDirectory = $Cwd; $psi.UseShellExecute = $false; $psi.CreateNoWindow = $true
  $psi.RedirectStandardOutput = $true; $psi.RedirectStandardError = $true
  $psi.EnvironmentVariables.Clear()
  $allow = @{ SystemRoot=$env:SystemRoot; windir=$env:SystemRoot; PATH="$env:LOCALAPPDATA\hermes\bin;$env:SystemRoot\System32";
    TEMP="$base\tmp"; TMP="$base\tmp"; USERPROFILE=$base; HOME=$base; APPDATA="$base\appdata"; LOCALAPPDATA=$env:LOCALAPPDATA;
    HERMES_HOME=$HermesHome; PYTHONIOENCODING='utf-8'; PYTHONUTF8='1' }
  foreach ($k in $ExtraEnv.Keys) { $allow[$k] = $ExtraEnv[$k] }
  foreach ($k in $allow.Keys) { $psi.EnvironmentVariables[$k] = $allow[$k] }
  $p = [System.Diagnostics.Process]::Start($psi)
  $so = $p.StandardOutput.ReadToEndAsync(); $se = $p.StandardError.ReadToEndAsync()
  if (-not $p.WaitForExit($TimeoutMs)) { try { $p.Kill($true) } catch {}; return [pscustomobject]@{ExitCode=-1; Out=''; Err='TIMEOUT'} }
  [pscustomobject]@{ ExitCode=$p.ExitCode; Out=$so.Result; Err=$se.Result }
}
