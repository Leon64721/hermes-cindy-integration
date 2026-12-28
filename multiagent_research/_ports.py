"""Puertos efimeros LIBRES para pruebas (corrige H07R-AUD-T01: las suites usaban puertos fijos 11581/11582 solapados). Sin estado compartido entre procesos: asigna el SO; dentro del proceso nunca repite ni toca los puertos reservados del experimento."""
import socket
RESERVED = {11434, 11500, 11592}; _used = set()
def free_port():
    while True:
        s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close()
        if p not in _used and p not in RESERVED: _used.add(p); return p
_by_idx = {}
def port_for(i):
    if i not in _by_idx: _by_idx[i] = free_port()
    return _by_idx[i]
