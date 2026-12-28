"""Lanzador de procesos COMO HermesSandbox (CreateProcessWithLogonW, sin privilegios de administrador) dentro de un Job Object con KILL_ON_JOB_CLOSE:
cerrar el job termina el arbol completo (procesos hijos incluidos). Entorno MINIMO y controlado (no hereda credenciales ni variables del usuario).
La contrasena se lee del archivo protegido (DPAPI) solo en memoria, nunca se imprime ni se registra. ESTADO: NO PROBADO en ejecucion (el usuario aun no existe)."""
import ctypes, ctypes.wintypes as wt, json, os, subprocess, time
USER = "HermesSandbox"; CRED = os.path.join(os.environ.get("LOCALAPPDATA", ""), "HermesSandbox", "credential.clixml"); WORK = r"C:\ProgramData\HermesSandbox"
LOGON_WITH_PROFILE, CREATE_SUSPENDED, CREATE_UNICODE_ENVIRONMENT, CREATE_NO_WINDOW = 1, 4, 0x400, 0x08000000
JOB_KILL_ON_CLOSE, JobExtendedLimit = 0x2000, 9
def env_block(env):
    """Bloque de entorno Unicode (clave=valor\\0 ... \\0\\0), claves ordenadas (requisito de Windows). Rechaza claves con '=' y valores con NUL."""
    for k, v in env.items():
        if not k or "=" in k or "\0" in k or "\0" in str(v): raise ValueError(f"entorno invalido: {k!r}")
    return ("\0".join(f"{k}={env[k]}" for k in sorted(env, key=str.upper)) + "\0\0")
def minimal_env(extra=None, home=WORK + r"\home"):
    sysroot = os.environ.get("SystemRoot", r"C:\Windows"); e = {"SystemRoot": sysroot, "windir": sysroot, "PATH": sysroot + r"\System32;" + sysroot, "COMSPEC": sysroot + r"\System32\cmd.exe",
         "TEMP": home + r"\tmp", "TMP": home + r"\tmp", "USERPROFILE": home, "HOME": home, "PYTHONIOENCODING": "utf-8", "NO_PROXY": "127.0.0.1,localhost"}
    e.update(extra or {}); return e
def load_password():
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", "$c=Import-Clixml -Path '%s'; [Console]::Out.Write($c.GetNetworkCredential().Password)" % CRED], capture_output=True, text=True, timeout=30)
    if r.returncode != 0 or not r.stdout: raise RuntimeError("credencial protegida no legible")
    return r.stdout
class _SI(ctypes.Structure): _fields_ = [("cb", wt.DWORD), ("lpReserved", wt.LPWSTR), ("lpDesktop", wt.LPWSTR), ("lpTitle", wt.LPWSTR), ("dwX", wt.DWORD), ("dwY", wt.DWORD), ("dwXSize", wt.DWORD), ("dwYSize", wt.DWORD), ("dwXCountChars", wt.DWORD), ("dwYCountChars", wt.DWORD), ("dwFillAttribute", wt.DWORD), ("dwFlags", wt.DWORD), ("wShowWindow", wt.WORD), ("cbReserved2", wt.WORD), ("lpReserved2", ctypes.c_void_p), ("hStdInput", wt.HANDLE), ("hStdOutput", wt.HANDLE), ("hStdError", wt.HANDLE)]
class _PI(ctypes.Structure): _fields_ = [("hProcess", wt.HANDLE), ("hThread", wt.HANDLE), ("dwProcessId", wt.DWORD), ("dwThreadId", wt.DWORD)]
class _BASIC(ctypes.Structure): _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64), ("LimitFlags", wt.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t), ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wt.DWORD), ("Affinity", ctypes.c_size_t), ("PriorityClass", wt.DWORD), ("SchedulingClass", wt.DWORD)]
class _IO(ctypes.Structure): _fields_ = [(n, ctypes.c_uint64) for n in ("a", "b", "c", "d", "e", "f")]
class _EXT(ctypes.Structure): _fields_ = [("Basic", _BASIC), ("Io", _IO), ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]
class Sandboxed:
    """Proceso lanzado como HermesSandbox y metido en un Job. .wait(t) -> codigo o None; .kill() termina TODO el arbol."""
    def __init__(self, pi, job): self.pi, self.job, self.pid = pi, job, pi.dwProcessId
    def wait(self, timeout):
        r = ctypes.windll.kernel32.WaitForSingleObject(self.pi.hProcess, int(timeout * 1000))
        if r != 0: return None
        c = wt.DWORD(); ctypes.windll.kernel32.GetExitCodeProcess(self.pi.hProcess, ctypes.byref(c)); return c.value
    def kill(self): ctypes.windll.kernel32.CloseHandle(self.job); self.job = None   # KILL_ON_JOB_CLOSE
def launch(cmdline, cwd=None, env=None, password=None):
    """cmdline: lista de argumentos. NO redirige salidas (el programa debe escribir sus archivos en WORK\\run). Falla de forma explicita; sin reintentos."""
    k32, adv = ctypes.WinDLL("kernel32", use_last_error=True), ctypes.WinDLL("advapi32", use_last_error=True)
    job = k32.CreateJobObjectW(None, None); ext = _EXT(); ext.Basic.LimitFlags = JOB_KILL_ON_CLOSE
    if not job or not k32.SetInformationJobObject(job, JobExtendedLimit, ctypes.byref(ext), ctypes.sizeof(ext)): raise OSError("no se pudo crear el Job Object")
    si = _SI(); si.cb = ctypes.sizeof(si); pi = _PI(); pw = password or load_password(); blk = ctypes.create_unicode_buffer(env_block(minimal_env(env)), len(env_block(minimal_env(env))))
    cl = ctypes.create_unicode_buffer(subprocess.list2cmdline([str(a) for a in cmdline]))
    ok = adv.CreateProcessWithLogonW(USER, ".", pw, LOGON_WITH_PROFILE, None, cl, CREATE_SUSPENDED | CREATE_UNICODE_ENVIRONMENT | CREATE_NO_WINDOW, blk, cwd or WORK + r"\run", ctypes.byref(si), ctypes.byref(pi)); pw = None
    if not ok: raise OSError(f"CreateProcessWithLogonW fallo (error {ctypes.get_last_error()})")
    if not k32.AssignProcessToJobObject(job, pi.hProcess):
        e = ctypes.get_last_error(); k32.TerminateProcess(pi.hProcess, 1); raise OSError(f"no se pudo asignar al Job (error {e}): el proceso se termino")   # sin Job no hay garantia de cierre del arbol
    k32.ResumeThread(pi.hThread); return Sandboxed(pi, job)
def run_and_wait(cmdline, timeout=30, **kw):
    p = launch(cmdline, **kw); rc = p.wait(timeout)
    if rc is None: p.kill()
    return rc
