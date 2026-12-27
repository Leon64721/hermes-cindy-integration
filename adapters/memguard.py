"""Guardian de memoria independiente de la solicitud de inferencia (solo biblioteca estandar, Windows).
Politica (aprobada por el titular 2026-12-26):
  > 6 GiB disponibles   : NORMAL
  5 - 6 GiB             : WARN    (advertir; no aumentar la carga)
  4 - 5 GiB             : HOLD    (no iniciar nuevos escalones; preparar cancelacion)
  < 4 GiB               : CANCEL  (cancelar ordenadamente la prueba pesada controlada)
Muestreo ~300 ms en un hilo propio. Nunca finaliza procesos ajenos: solo invoca el callback de cancelacion
que le pasa el llamador (p. ej. cerrar la conexion HTTP de su propia solicitud)."""
import ctypes, json, threading, time

GIB = 1024 ** 3
NORMAL, WARN, HOLD, CANCEL = "NORMAL", "WARN", "HOLD", "CANCEL"

class _MS(ctypes.Structure):
    _fields_ = [("l", ctypes.c_ulong), ("load", ctypes.c_ulong), ("tp", ctypes.c_ulonglong), ("ap", ctypes.c_ulonglong),
                ("tpf", ctypes.c_ulonglong), ("apf", ctypes.c_ulonglong), ("tv", ctypes.c_ulonglong),
                ("av", ctypes.c_ulonglong), ("ax", ctypes.c_ulonglong)]

def read_windows():
    """(RAM disponible GiB, memoria comprometida GiB, limite de compromiso GiB)."""
    m = _MS(); m.l = ctypes.sizeof(_MS); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ap / GIB, (m.tpf - m.apf) / GIB, m.tpf / GIB

def classify(avail_gib):
    if avail_gib < 4.0: return CANCEL
    if avail_gib < 5.0: return HOLD
    if avail_gib <= 6.0: return WARN
    return NORMAL

class MemGuard:
    def __init__(self, on_cancel=None, interval=0.3, reader=read_windows, clock=time.monotonic, log_path=None):
        self.on_cancel, self.interval, self.reader, self.clock, self.log_path = on_cancel, interval, reader, clock, log_path
        self.events, self.state, self.t_cancel = [], NORMAL, None
        self._stop = threading.Event(); self._th = None
        self.min_avail = None; self.t_min = None; self.t0 = None; self.start_avail = None
        self.max_commit = None; self.samples = 0

    def _ev(self, kind, **kw):
        self.events.append({"t": round(self.clock() - self.t0, 3), "evento": kind, **kw})

    def start(self):
        self.t0 = self.clock(); a, c, lim = self.reader()
        self.start_avail = a; self.min_avail = a; self.t_min = 0.0; self.max_commit = c; self.commit_limit = lim
        self._ev("inicio", ram_disponible_gib=round(a, 2), comprometida_gib=round(c, 2), limite_gib=round(lim, 2))
        self._th = threading.Thread(target=self._loop, daemon=True); self._th.start(); return self

    def allow_new_step(self):
        """El llamador debe consultar esto antes de iniciar un nuevo escalon."""
        a, _, _ = self.reader(); return classify(a) in (NORMAL, WARN) and self.state != CANCEL

    def _loop(self):
        while not self._stop.is_set():
            a, c, _ = self.reader(); self.samples += 1
            if a < self.min_avail: self.min_avail, self.t_min = a, round(self.clock() - self.t0, 3)
            self.max_commit = max(self.max_commit, c)
            s = classify(a)
            if s != self.state:
                self._ev("estado", de=self.state, a=s, ram_disponible_gib=round(a, 2)); self.state = s
                if s == CANCEL and self.t_cancel is None:
                    self.t_cancel = round(self.clock() - self.t0, 3); self._ev("cancelacion_solicitada", ram_disponible_gib=round(a, 2))
                    if self.on_cancel:
                        try: self.on_cancel()
                        except Exception as e: self._ev("error_callback", detalle=repr(e)[:120])
            time.sleep(self.interval)

    def stop(self, wait_recovery_s=0.0):
        """Detiene el muestreo. Opcional: espera a recuperar memoria para medir la liberacion."""
        t_rel = None
        if wait_recovery_s:
            end = self.clock() + wait_recovery_s
            while self.clock() < end:
                a, _, _ = self.reader()
                if a >= self.start_avail - 1.0: t_rel = round(self.clock() - self.t0, 3); break
                time.sleep(0.1)
        self._stop.set()
        if self._th: self._th.join(timeout=2)
        a, c, _ = self.reader()
        rep = {"ram_inicial_gib": round(self.start_avail, 2), "minimo_observado_gib": round(self.min_avail, 2), "t_minimo_s": self.t_min,
               "t_cancelacion_s": self.t_cancel, "t_liberacion_s": t_rel, "ram_final_gib": round(a, 2),
               "memoria_recuperada_gib": round(a - self.min_avail, 2), "comprometida_max_gib": round(self.max_commit, 2),
               "limite_compromiso_gib": round(self.commit_limit, 2), "muestras": self.samples, "intervalo_s": self.interval,
               "paginacion": "NO MUESTREADA por el guardian (sin contador barato en biblioteca estandar)", "eventos": self.events}
        if self.log_path:
            with open(self.log_path, "w", encoding="utf-8") as f: json.dump(rep, f, indent=1, ensure_ascii=False)
        return rep
