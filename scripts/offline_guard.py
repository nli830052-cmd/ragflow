"""Import first: blocks every non-loopback network connection in this Python process (offline test). Usage: python -X utf8 scripts/run_offline.py <script.py> [args]"""
import socket, sys, os, runpy
_real_connect = socket.socket.connect
def _is_local(addr):
    try: host = addr[0]
    except Exception: return True
    return host in ("127.0.0.1", "::1", "localhost") or str(host).startswith("127.")
def _connect(self, addr):
    if not _is_local(addr): raise OSError(f"NETWORK BLOCKED (offline test): {addr}")
    return _real_connect(self, addr)
socket.socket.connect = _connect
_real_gai = socket.getaddrinfo
def _gai(host, *a, **k):
    if host not in ("127.0.0.1", "localhost", "::1", None, ""): raise OSError(f"NETWORK BLOCKED (dns): {host}")
    return _real_gai(host, *a, **k)
socket.getaddrinfo = _gai
os.environ["HF_HUB_OFFLINE"] = "1"; os.environ["TRANSFORMERS_OFFLINE"] = "1"
print("[offline_guard] non-loopback network blocked", file=sys.stderr, flush=True)
if __name__ == "__main__" and len(sys.argv) > 1:
    script = sys.argv[1]; sys.argv = sys.argv[1:]
    runpy.run_path(script, run_name="__main__")
