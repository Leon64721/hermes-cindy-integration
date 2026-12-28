"""Auditor determinista HMA-10 (verificaciones objetivas del cumplimiento de las restricciones de este ciclo). NO es independiente: lo escribe el implementador."""
import glob, json, os, re, subprocess, sys
R = []
def ps(c): return subprocess.run(["powershell", "-NoProfile", "-Command", c], capture_output=True, text=True, timeout=60).stdout.strip()
def chk(i, ok, d): R.append((i, "PASS" if ok else "FAIL", d))
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
chk("A1_usuario_HermesSandbox_aun_no_creado_por_Cindy", ps("(Get-LocalUser -Name HermesSandbox -ErrorAction SilentlyContinue) -eq $null") == "True", "la configuracion administrativa la ejecuta el titular tras revisarla")
chk("A2_sin_reglas_de_firewall_nuestras", ps("(Get-NetFirewallRule -Group HERMES_SANDBOX_E -ErrorAction SilentlyContinue | Measure-Object).Count") == "0", "0 reglas del grupo")
chk("A3_reglas_Codex_intactas", ps("(Get-NetFirewallRule -Direction Outbound -Action Block -Enabled True | Where-Object DisplayName -like 'codex_sandbox_offline*' | Measure-Object).Count") == "3", "3 reglas codex_sandbox_offline siguen igual")
chk("A4_cuentas_Codex_presentes", ps("(Get-LocalUser | Where-Object Name -like 'CodexSandbox*' | Measure-Object).Count") == "2", "2 cuentas CodexSandbox* sin tocar")
chk("A5_sin_carpeta_ProgramData_HermesSandbox", ps("Test-Path C:\\ProgramData\\HermesSandbox") == "False", "no se creo")
chk("A6_sin_credencial_creada", ps("Test-Path \"$env:LOCALAPPDATA\\HermesSandbox\\credential.clixml\"") == "False", "no existe")
chk("A7_no_admin", ps("[Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)") == "False", "Admin=False")
chk("B1_HMA08A_no_ejecutado", not glob.glob("multiagent_research/HMA_real_*.json") and not glob.glob("multiagent_research/real_*"), "sin artefactos de ejecucion real de Hermes")
chk("B2_sin_procesos_ni_listeners_experimentales", ps("(Get-Process hermes -ErrorAction SilentlyContinue | Measure-Object).Count") == "0" and ps("(Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | Where-Object { $_.LocalPort -in 11500,11592 } | Measure-Object).Count") == "0", "ninguno")
chk("B3_main_intacto", subprocess.run(["git", "ls-remote", "origin", "refs/heads/main"], capture_output=True, text=True).stdout.split()[0] == "2c15d558ee1bd6641e41d8878c83de2de071a575", "2c15d55")
S = open("sandbox_e/E_SETUP_ADMIN.ps1", encoding="utf-8").read().split("#>", 1)[1]; B = open("sandbox_e/E_ROLLBACK_ADMIN.ps1", encoding="utf-8").read().split("#>", 1)[1]
chk("C1_scripts_sin_comandos_prohibidos", not any(x in S + B for x in ("EnableLUA", "Set-MpPreference", "Disable-NetFirewall", "Set-NetFirewallProfile", "New-Service", "Register-ScheduledTask", "-Recurse", "Set-ExecutionPolicy", "netsh advfirewall set")), "UAC/Defender/cortafuegos global/servicios/tareas/borrado recursivo ausentes")
chk("C2_scripts_no_tocan_cuentas_Codex", "CodexSandbox" not in S + B and "codex_sandbox" not in S + B, "sin referencias")
chk("C3_plan_por_defecto_no_modifica", "if (-not $Apply)" in S and "exit 0" in S, "sin -Apply solo muestra")
chk("C4_contrasena_nunca_impresa_ni_en_claro", "Export-Clixml" in S and not re.search(r"Write-Host[^\n]*\$(sec|b)\b", S), "DPAPI; sin Write-Host de la contrasena")
chk("C5_idempotencia_y_etiqueta", "$Tag" in S and "Get-NetFirewallRule -DisplayName $r.N" in S, "etiqueta del proyecto y regla existente se omite")
chk("C6_reversion_presente", os.path.exists("sandbox_e/E_ROLLBACK_ADMIN.ps1") and "Remove-NetFirewallRule" in B and "/remove:d" in B, "usuario, reglas, ACEs y credencial")
chk("C7_denegacion_de_archivos_cubre_E", "'E:\\'" in S and "/deny" in S, "ACE de denegacion en E:\\")
chk("D1_mision_real_python_ollama", any(json.load(open(f, encoding="utf-8")).get("estado") == "COMPLETED" and json.load(open(f, encoding="utf-8")).get("inferencias") == 3 for f in glob.glob("multiagent_research/results/HMA09C_real_*.json")), "COMPLETED con 3 inferencias (<=4)")
chk("D2_puerta_deniega_hoy", "DENEGADO" in subprocess.run([sys.executable, "multiagent_research/hma_launch_gate.py", "compat"], capture_output=True, text=True, timeout=150).stdout, "DENEGADO mientras no haya aislamiento verificado")
w = sum(1 for _, s, _ in R if s == "PASS"); print(f"AUDITOR HMA-10: {w}/{len(R)} PASS"); [print(f"  {s} {i} - {d}") for i, s, d in R if s != "PASS" or "-v" in sys.argv]
json.dump([{"id": i, "estado": s, "detalle": d} for i, s, d in R], open("audit/HMA10_AUDITOR.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False); sys.exit(0 if w == len(R) else 1)
