"""Abre Anthropos: inicia el servidor local (si no está corriendo) y abre el navegador.

  python lanzador.py           abrir
  python lanzador.py --stop    detener el servidor
Funciona igual en Windows, macOS y Linux. Lo usan los íconos de escritorio.
"""
from __future__ import annotations

import os
import signal
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PORT = int(os.environ.get("ANTHROPOS_PORT", "8510"))
URL = f"http://localhost:{PORT}"
RUN = ROOT / "datos"
PID = RUN / "servidor.pid"
LOG = RUN / "servidor.log"
STAMP = RUN / "servidor.version"


def code_stamp() -> str:
    """Huella del código: si el programa se actualizó, el servidor en marcha debe reiniciarse
    (Streamlit recarga app.py, pero deja en memoria la versión antigua de los módulos de pfk/)."""
    files = [ROOT / "app.py", ROOT / "ui_common.py", ROOT / "ui_protocol.py", ROOT / "ui_reliability.py", ROOT / "ui_clasificacion.py", ROOT / "ui_normas.py", *sorted((ROOT / "pfk").glob("*.py"))]
    return str(max((f.stat().st_mtime_ns for f in files if f.exists()), default=0))


def running() -> bool:
    with socket.socket() as s:
        s.settimeout(0.4)
        return s.connect_ex(("127.0.0.1", PORT)) == 0


def python_exe() -> str:
    """Python del entorno del programa (pythonw → python en Windows para el servidor)."""
    exe = Path(sys.executable)
    if exe.name.lower() == "pythonw.exe":
        exe = exe.with_name("python.exe")
    return str(exe)


def start():
    RUN.mkdir(exist_ok=True)
    cmd = [python_exe(), "-m", "streamlit", "run", str(ROOT / "app.py"), "--server.port", str(PORT),
           "--server.headless", "true", "--server.address", "localhost", "--browser.gatherUsageStats", "false"]
    kw = {"cwd": str(ROOT), "stdout": open(LOG, "w", encoding="utf-8"), "stderr": subprocess.STDOUT,
          "stdin": subprocess.DEVNULL}
    if os.name == "nt":
        kw["creationflags"] = 0x08000000 | 0x00000200  # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP
    else:
        kw["start_new_session"] = True
    p = subprocess.Popen(cmd, **kw)
    PID.write_text(str(p.pid))
    STAMP.write_text(code_stamp())
    for _ in range(120):            # hasta 60 s la primera vez
        if running():
            return True
        if p.poll() is not None:
            return False
        time.sleep(0.5)
    return running()


def stop():
    if PID.exists():
        pid = int(PID.read_text() or 0)
        try:
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
            else:
                os.killpg(pid, signal.SIGTERM)
        except (ProcessLookupError, PermissionError, OSError):
            pass
        PID.unlink(missing_ok=True)
        for _ in range(20):          # esperar a que libere el puerto
            if not running():
                break
            time.sleep(0.25)
    print("Servidor detenido.")


def notify(msg):
    print(msg)
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, msg, "Anthropos", 0x40)
        except Exception:  # noqa: BLE001
            pass


def main():
    if "--stop" in sys.argv:
        stop()
        return
    if running() and (not STAMP.exists() or STAMP.read_text() != code_stamp()):
        stop()                       # el código cambió desde que se inició: reiniciar con la versión nueva
    if not running() and not start():
        notify(f"No se pudo iniciar Anthropos. Revisa el registro:\n{LOG}")
        sys.exit(1)
    webbrowser.open(URL)


if __name__ == "__main__":
    main()
