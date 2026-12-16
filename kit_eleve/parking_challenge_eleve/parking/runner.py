"""Run a student's strategy file in a separate, isolated process.

The 2-second limit is enforced from the outside: if the worker does not
answer in time it is killed. Nothing a student writes can block the game.
"""
from __future__ import annotations

import json
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from .rules import Decision, arguments, function_name

TIMEOUT = 2.0      # seconds allowed for each decision
GRACE = 0.75       # extra time for process overhead before killing
WORKER = Path(__file__).with_name("_worker.py")


@dataclass
class CallOutcome:
    ok: bool
    kind: str = ""                 # exception, forbidden, timeout, crash, exit, syntax, ...
    value: Dict[str, Any] = field(default_factory=dict)   # {"type", "shown", "text"?}
    stage: str = ""                # "load" (code outside the function) or "call"
    exc_type: str = ""
    message: str = ""
    frames: List[Dict[str, Any]] = field(default_factory=list)
    elapsed: float = 0.0
    extra: Dict[str, Any] = field(default_factory=dict)   # full worker answer

    @property
    def line(self) -> Optional[int]:
        return self.frames[-1].get("line") if self.frames else None

    @property
    def code(self) -> str:
        return self.frames[-1].get("code", "") if self.frames else ""


class StrategyRunner:
    """One worker process for one student file. Use it as a context manager."""

    def __init__(self, path, timeout: float = TIMEOUT, grace: float = GRACE):
        self.path = Path(path).resolve()
        self.timeout, self.grace = timeout, grace
        self.proc: Optional[subprocess.Popen] = None
        self.ready: Dict[str, Any] = {}
        self._queue: "queue.Queue[Optional[str]]" = queue.Queue()
        self._tmp: Optional[str] = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def start(self) -> Dict[str, Any]:
        """Start the worker if needed; returns its "ready" message."""
        if self.proc is not None and self.proc.poll() is None:
            return self.ready
        self._kill()
        self._tmp = tempfile.mkdtemp(prefix="parking_")
        env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "LANG", "TMPDIR") if k in os.environ}
        env["PYTHONIOENCODING"] = "utf-8"
        self.proc = subprocess.Popen(
            [sys.executable, "-I", "-B", str(WORKER), str(self.path)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            cwd=self._tmp, env=env, text=True, encoding="utf-8", bufsize=1,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self._queue = queue.Queue()
        threading.Thread(target=self._reader, args=(self.proc, self._queue), daemon=True).start()
        try:
            line = self._queue.get(timeout=20)
        except queue.Empty:
            line = None
        if not line:
            self._kill()
            raise RuntimeError("Python n'a pas pu démarrer ce fichier.")
        self.ready = json.loads(line)
        return self.ready

    @staticmethod
    def _reader(proc, q):
        try:
            for line in proc.stdout:
                q.put(line)
        except (OSError, ValueError):
            pass
        q.put(None)

    def _kill(self):
        if self.proc is not None:
            try:
                self.proc.kill()
                self.proc.wait(timeout=5)
            except Exception:
                pass
            for stream in (self.proc.stdin, self.proc.stdout):
                try:
                    stream.close()
                except Exception:
                    pass
            self.proc = None
        if self._tmp:
            shutil.rmtree(self._tmp, ignore_errors=True)
            self._tmp = None

    def close(self):
        if self.proc is not None and self.proc.poll() is None:
            try:
                self.proc.stdin.write('{"cmd": "quit"}\n')
                self.proc.stdin.flush()
                self.proc.wait(timeout=1)
            except Exception:
                pass
        self._kill()

    def _request(self, msg: Dict[str, Any]) -> CallOutcome:
        try:
            ready = self.start()
        except Exception as e:  # noqa: BLE001
            return CallOutcome(ok=False, kind="crash", message=str(e))
        if ready.get("syntax_error"):
            return CallOutcome(ok=False, kind="syntax", extra=ready["syntax_error"])
        if ready.get("load_error"):
            return CallOutcome(ok=False, kind="crash", message=ready["load_error"])
        limit = self.timeout + self.grace
        try:
            self.proc.stdin.write(json.dumps(msg) + "\n")
            self.proc.stdin.flush()
            line = self._queue.get(timeout=limit)
        except queue.Empty:
            self._kill()
            return CallOutcome(ok=False, kind="timeout", elapsed=limit)
        except (OSError, ValueError):
            line = None
        if not line:
            self._kill()
            return CallOutcome(ok=False, kind="crash", message="Le programme s'est arrêté brutalement.")
        data = json.loads(line)
        out = CallOutcome(ok=bool(data.get("ok")), kind=data.get("kind") or "",
                          value=data.get("value") or {}, stage=data.get("stage", ""),
                          exc_type=data.get("exc_type", ""), message=data.get("message", ""),
                          frames=data.get("frames") or [], elapsed=float(data.get("elapsed") or 0),
                          extra=data)
        if out.elapsed > self.timeout:
            out.ok, out.kind = False, "timeout"
        return out

    def call(self, function: str, args: List[Any]) -> CallOutcome:
        """Appelle function(*args) dans le fichier de l'élève (ré-exécuté à chaque appel)."""
        return self._request({"cmd": "call", "function": function, "args": args})

    def inspect(self) -> CallOutcome:
        """NOM_EQUIPE (ou PRENOM) et fonctions définies dans le fichier."""
        return self._request({"cmd": "inspect"})

    def car(self, level: int, free: List[bool]) -> Callable[[List[bool]], Decision]:
        """La voiture de cet élève pour une rue : places_visibles -> Decision (voir rules.drive)."""
        return lambda visible: to_decision(self.call(function_name(level), arguments(level, visible, free)))


def to_decision(out: CallOutcome) -> Decision:
    """Réponse du programme -> Decision, avec une étiquette courte (affichée sur la voiture)
    et un message court (affiché dans le terminal)."""
    if out.ok:
        text = out.value.get("text") if out.value.get("type") == "str" else None
        return Decision(value=text, shown=out.value.get("shown", ""))
    where = f" ligne {out.line}" if out.line else ""
    function = out.extra.get("function", "la fonction")
    labels = {
        "exception": (out.exc_type or "Erreur", f"{out.exc_type}{where}"),
        "forbidden": ("Interdit", f"opération interdite{where} : {out.message}"),
        "timeout": ("Trop lent", f"trop lente (plus de {TIMEOUT:g} s)"),
        "exit": ("exit()", f"appelle exit() ou quit(){where}"),
        "syntax": ("Erreur de syntaxe", f"erreur de syntaxe ligne {out.extra.get('line')}"),
        "missing_function": ("Fonction absente", f"fonction {function} introuvable"),
        "not_callable": ("Fonction absente", f"{function} n'est pas une fonction"),
    }
    label, message = labels.get(out.kind, ("Programme arrêté", "programme arrêté brutalement"))
    return Decision(error=label, message=message)
