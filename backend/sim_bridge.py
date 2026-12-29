from __future__ import annotations

import json
import os
import subprocess
import threading
from pathlib import Path
from typing import Any, Dict, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent
_SIM_BINARY_NAME = "traffic_sim.exe" if os.name == "nt" else "traffic_sim"
_ENV_SIM_EXE = os.environ.get("TRAFFIC_SIM_EXE")
DEFAULT_SIM_EXE = (
    Path(_ENV_SIM_EXE)
    if _ENV_SIM_EXE
    else ROOT_DIR / "cpp_engine" / "build" / _SIM_BINARY_NAME
)


class SimulationBridgeError(RuntimeError):
    """Raised when communication with the C++ simulation engine fails."""


class CppSimulationBridge:
    """Thread-safe JSON-lines subprocess bridge to the C++17 simulation engine."""

    def __init__(self, exe_path: Optional[Path] = None) -> None:
        self.exe_path = Path(exe_path) if exe_path else DEFAULT_SIM_EXE
        self._lock = threading.Lock()
        self._proc: Optional[subprocess.Popen[str]] = None

    def _ensure_process(self) -> subprocess.Popen[str]:
        if not self.exe_path.exists():
            hint = "Run build.ps1 first." if os.name == "nt" else "Compile cpp_engine/src/*.cpp into cpp_engine/build/traffic_sim or set TRAFFIC_SIM_EXE."
            raise SimulationBridgeError(
                f"C++ simulation binary not found at {self.exe_path}. {hint}"
            )
        if self._proc is None or self._proc.poll() is not None:
            self._proc = subprocess.Popen(
                [str(self.exe_path), "--interactive"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
            )
        return self._proc

    def send_command(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock:
            proc = self._ensure_process()
            assert proc.stdin is not None and proc.stdout is not None
            try:
                line = json.dumps(payload, separators=(",", ":"))
                proc.stdin.write(line + "\n")
                proc.stdin.flush()
                raw = proc.stdout.readline()
                if not raw:
                    stderr_out = ""
                    if proc.stderr is not None and proc.poll() is not None:
                        stderr_out = proc.stderr.read().strip()
                    self._proc = None
                    raise SimulationBridgeError(
                        f"C++ simulation engine terminated unexpectedly. {stderr_out}".strip()
                    )
                resp = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise SimulationBridgeError(f"Malformed JSON from C++ engine: {exc}") from exc
            except OSError as exc:
                self._proc = None
                raise SimulationBridgeError(f"IPC error with C++ engine: {exc}") from exc

            if not resp.get("ok", False):
                raise SimulationBridgeError(resp.get("error", "Unknown C++ engine error"))
            return resp

    def ping(self) -> Dict[str, Any]:
        return self.send_command({"cmd": "ping"})

    def close(self) -> None:
        with self._lock:
            if self._proc is not None and self._proc.poll() is None:
                try:
                    assert self._proc.stdin is not None
                    self._proc.stdin.write('{"cmd":"shutdown"}\n')
                    self._proc.stdin.flush()
                    self._proc.wait(timeout=2.0)
                except Exception:
                    self._proc.kill()
            self._proc = None
