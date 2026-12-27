# B02 - Comprobacion de privilegios y entorno de ejecucion (solo lectura, no modifica nada).
#   powershell -NoProfile -File E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\scripts\B02_privilegios_entorno.ps1
# Informa el nivel de privilegio de la sesion y de los procesos clave. No muestra secretos ni variables de entorno.
$ErrorActionPreference = 'Stop'
$Out = 'E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\reports\B02_resultado.json'
$id = [Security.Principal.WindowsIdentity]::GetCurrent()
$admin = ([Security.Principal.WindowsPrincipal]::new($id)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
Add-Type @"
using System;using System.Runtime.InteropServices;
public class TK2{
[DllImport("advapi32.dll",SetLastError=true)]static extern bool OpenProcessToken(IntPtr h,uint a,out IntPtr t);
[DllImport("advapi32.dll",SetLastError=true)]static extern bool GetTokenInformation(IntPtr t,int c,out int v,int l,out int r);
[DllImport("kernel32.dll")]static extern IntPtr OpenProcess(uint a,bool i,int p);
[DllImport("kernel32.dll")]static extern bool CloseHandle(IntPtr h);
public static string E(int pid){IntPtr h=OpenProcess(0x1000,false,pid);if(h==IntPtr.Zero)return "sin_acceso";IntPtr t;if(!OpenProcessToken(h,8,out t)){CloseHandle(h);return "sin_token";}int v,r;GetTokenInformation(t,20,out v,4,out r);CloseHandle(t);CloseHandle(h);return v==2?"FULL":(v==3?"LIMITED":"DEFAULT");}}
"@
$procs = foreach($n in 'explorer','Cindy','ollama','hermes','powershell'){
  Get-Process $n -ErrorAction SilentlyContinue | Select-Object -First 1 | ForEach-Object { [ordered]@{ proceso=$n; pid=$_.Id; tipo_token=[TK2]::E($_.Id) } } }
$integ = (whoami /groups | Select-String 'S-1-16-(\d+)').Matches.Value
$res = [ordered]@{
  id='B02'; fecha=(Get-Date -Format s); usuario_es_admin_grupo=$admin;
  nivel_integridad_sid=$integ   # alto=S-1-16-12288, medio=S-1-16-8192
}
$res.procesos = @($procs)
$res.uac_EnableLUA = (Get-ItemProperty HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System).EnableLUA
$res.status = if($admin){ 'BLOCKED' } else { 'PASS' }
$res.nota = if($admin){ 'La sesion normal del titular tambien es administrativa: los procedimientos B03-B07 no se ejecutaran.' } else { 'Sesion estandar: se puede continuar con B01 y siguientes.' }
($res | ConvertTo-Json -Depth 5) | Set-Content $Out -Encoding utf8
Get-Content $Out
"RESULTADO B02: " + $res.status
