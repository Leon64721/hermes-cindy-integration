# B02 v2 - Privilegios efectivos por proceso (solo lectura; no pide privilegios adicionales; B02 v1 se conserva como evidencia historica).
#   powershell -NoProfile -File E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\scripts\B02_v2_privilegios_entorno.ps1
# Distingue: TokenElevationType (clase 18), TokenIsElevated (clase 20), nivel de integridad (clase 25), errores de acceso y UNKNOWN.
# Nunca convierte un fallo de consulta en un valor por defecto: cada campo es un valor medido o UNKNOWN(motivo).
$ErrorActionPreference = 'Stop'
$Out = 'E:\PROYECTOS\_AI_INFRASTRUCTURE\HERMES\reports\B02_v2_resultado.json'
Add-Type @"
using System;using System.Runtime.InteropServices;
public class TK3{
[DllImport("advapi32.dll",SetLastError=true)]static extern bool OpenProcessToken(IntPtr h,uint a,out IntPtr t);
[DllImport("advapi32.dll",SetLastError=true)]static extern bool GetTokenInformation(IntPtr t,int c,IntPtr b,int l,out int r);
[DllImport("kernel32.dll",SetLastError=true)]static extern IntPtr OpenProcess(uint a,bool i,int p);
[DllImport("kernel32.dll")]static extern bool CloseHandle(IntPtr h);
static string Err(string w){return "UNKNOWN("+w+",win32="+Marshal.GetLastWin32Error()+")";}
public static string[] Q(int pid){
  IntPtr h=OpenProcess(0x1000,false,pid); if(h==IntPtr.Zero){string e=Err("OpenProcess");return new[]{e,e,e};}
  IntPtr t; if(!OpenProcessToken(h,8,out t)){string e=Err("OpenProcessToken");CloseHandle(h);return new[]{e,e,e};}
  string et,el,il; IntPtr b=Marshal.AllocHGlobal(256); int r;
  if(GetTokenInformation(t,18,b,4,out r)){int v=Marshal.ReadInt32(b); et=v==1?"Default":(v==2?"Full":(v==3?"Limited":"UNKNOWN(valor "+v+")"));} else et=Err("TokenElevationType");
  if(GetTokenInformation(t,20,b,4,out r)){el=Marshal.ReadInt32(b)!=0?"Elevado":"NoElevado";} else el=Err("TokenElevation");
  if(GetTokenInformation(t,25,b,256,out r)){IntPtr sid=Marshal.ReadIntPtr(b);int n=Marshal.ReadByte(sid,1);int rid=Marshal.ReadInt32(sid,8+4*(n-1));il=rid>=16384?"Sistema":(rid>=12288?"Alta":(rid>=8192?"Media":"Baja"))+" (RID "+rid+")";} else il=Err("TokenIntegrityLevel");
  Marshal.FreeHGlobal(b);CloseHandle(t);CloseHandle(h);return new[]{et,el,il};}}
"@
$p = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
$admin = $p.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
$self = [TK3]::Q($PID)
$procs = foreach($n in 'explorer','Cindy','claude','ollama','hermes','python','powershell'){
  Get-Process $n -ErrorAction SilentlyContinue | Select-Object -First 3 | ForEach-Object { $q=[TK3]::Q($_.Id); [ordered]@{ proceso=$n; pid=$_.Id; TokenElevationType=$q[0]; TokenIsElevated=$q[1]; integridad=$q[2] } } }
$res = [ordered]@{ id='B02v2'; fecha=(Get-Date -Format s); este_proceso=[ordered]@{ pid=$PID; es_admin_rol=$admin; TokenElevationType=$self[0]; TokenIsElevated=$self[1]; integridad=$self[2] };
  uac_EnableLUA=(Get-ItemProperty HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System).EnableLUA; procesos=@($procs) }
$res.status = if($self[1] -eq 'NoElevado' -and -not $admin){'PASS'} elseif($self[1] -like 'UNKNOWN*'){'BLOCKED'} else {'BLOCKED'}
$res.nota = 'PASS = este proceso no esta elevado. Procesos con UNKNOWN(win32=5) son de mayor integridad que este proceso (acceso denegado), no valores por defecto.'
($res | ConvertTo-Json -Depth 5) | Set-Content $Out -Encoding utf8; Get-Content $Out; "RESULTADO B02v2: " + $res.status
