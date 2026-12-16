"""Sandbox worker: runs ONE student file in its own process.

Started by runner.py as:  python -I -B _worker.py <student_file>
* Commands: {"cmd": "call", "function": "niveau1", "args": [...]}, {"cmd": "inspect"}, {"cmd": "quit"}.
* JSON lines on private copies of stdin/stdout (the student's print() goes nowhere).
* The file is re-executed in a fresh namespace at every call: no state survives.
* An audit hook blocks processes, network, file writes, reading files outside
  the Python installation, input(), turtle, tkinter...
Standalone on purpose: it must not import the parking package.
"""
import builtins
import inspect
import io
import json
import os
import random
import sys
import time
import traceback

MODULE_NAME = "__strategie__"
BLOCKED_MODULES = {
    "ctypes", "_ctypes", "socket", "_socket", "ssl", "_ssl", "select", "selectors",
    "subprocess", "_posixsubprocess", "multiprocessing", "_multiprocessing", "asyncio",
    "concurrent", "http", "urllib", "ftplib", "smtplib", "webbrowser", "tkinter",
    "_tkinter", "turtle", "pygame", "pty", "signal", "resource", "shutil", "tempfile",
    "sqlite3", "pickle", "marshal", "winreg", "_winapi", "msvcrt",
}
BLOCKED_EVENTS = (
    "os.system", "os.exec", "os.posix_spawn", "os.spawn", "os.fork", "os.forkpty",
    "os.kill", "os.killpg", "os.remove", "os.rmdir", "os.rename", "os.mkdir", "os.chmod",
    "os.chown", "os.truncate", "os.link", "os.symlink", "os.utime", "os.chdir", "os.putenv",
    "os.unsetenv", "os.startfile", "subprocess.", "socket.", "ctypes.", "shutil.", "urllib.",
    "webbrowser.", "winreg.", "_winapi.", "pty.", "sys.addaudithook", "sys.setprofile",
    "sys.settrace", "sys.remote_exec",
)


class Interdit(PermissionError):
    pass


def _no_input(*args, **kwargs):
    raise Interdit("input()")


def _install_hook():
    roots = {sys.prefix, sys.base_prefix, sys.exec_prefix, sys.base_exec_prefix,
             os.path.dirname(os.__file__), os.path.dirname(os.devnull)}
    try:
        import site
        roots.update(site.getsitepackages())
    except Exception:
        pass
    roots.update({"/System/Library", "/usr/lib", "/usr/lib64", "/usr/share", "/lib", "/lib64"})
    roots = tuple(os.path.realpath(r) for r in roots if r)
    write_flags = os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC

    def allowed(path):
        p = os.path.realpath(os.fsdecode(path))
        return any(p == r or p.startswith(r + os.sep) for r in roots)

    def hook(event, args):
        if event == "open":
            path, mode, flags = (tuple(args) + (None, None, None))[:3]
            if isinstance(path, int):
                raise Interdit("ouverture de fichier")
            if (isinstance(mode, str) and any(c in mode for c in "wax+")) or \
                    (isinstance(flags, int) and flags & write_flags):
                raise Interdit("écriture de fichier")
            if not allowed(path):
                raise Interdit("lecture de fichier")
        elif event == "import":
            name = str(args[0])
            if name.split(".")[0] in BLOCKED_MODULES:
                raise Interdit(f"module {name}")
        elif event in ("os.listdir", "os.scandir"):
            path = args[0] if args and args[0] not in (None, "") else "."
            if isinstance(path, int) or not allowed(path):
                raise Interdit("lecture de dossier")
        elif event.startswith(BLOCKED_EVENTS):
            raise Interdit(event)

    sys.addaudithook(hook)


def _apply_limits():
    try:
        import resource
        import signal
    except ImportError:          # Windows
        return
    for res, value in ((resource.RLIMIT_CPU, 300), (resource.RLIMIT_FSIZE, 0)):
        try:
            hard = resource.getrlimit(res)[1]
            value = value if hard == resource.RLIM_INFINITY else min(value, hard)
            resource.setrlimit(res, (value, value))
        except (ValueError, OSError):
            pass
    if hasattr(signal, "SIGXFSZ"):
        signal.signal(signal.SIGXFSZ, signal.SIG_IGN)


def _read_source(path):
    with open(path, "rb") as f:
        data = f.read()
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            pass
    return data.decode("latin-1")


def _describe(value):
    if isinstance(value, str):
        text = str.__str__(value)[:200]
        return {"type": "str", "text": text, "shown": json.dumps(text, ensure_ascii=False)}
    try:
        shown = repr(value)
    except Exception:
        shown = "?"
    return {"type": type(value).__name__, "shown": shown[:200]}


def main():
    path = os.path.abspath(sys.argv[1])
    proto_in = os.fdopen(os.dup(0), "r", encoding="utf-8")
    proto_out = os.fdopen(os.dup(1), "w", encoding="utf-8")
    null_fd = os.open(os.devnull, os.O_RDWR)
    os.dup2(null_fd, 0)
    os.dup2(null_fd, 1)
    sys.stdin = io.StringIO("")

    # Private references: student code cannot monkeypatch them.
    perf, dumps, loads, seed, extract_tb = (time.perf_counter, json.dumps, json.loads,
                                            random.seed, traceback.extract_tb)

    def send(obj):
        proto_out.write(dumps(obj) + "\n")
        proto_out.flush()

    code, lines, syntax, load_error = None, [], None, None
    try:
        source = _read_source(path)
        lines = source.splitlines()
        code = compile(source, path, "exec", dont_inherit=True)
    except SyntaxError as e:
        n = e.lineno or 0
        text = e.text if e.text is not None else (lines[n - 1] if 0 < n <= len(lines) else "")
        syntax = {"exc_type": type(e).__name__, "message": e.msg or str(e), "line": n,
                  "offset": e.offset or 0, "code": (text or "").rstrip("\n")}
    except (OSError, ValueError) as e:
        load_error = f"{type(e).__name__}: {e}"

    base_builtins = dict(builtins.__dict__, input=_no_input)

    def fresh_namespace():
        return {"__name__": MODULE_NAME, "__file__": path, "__builtins__": dict(base_builtins)}

    def error(exc, stage, t0):
        kind = ("forbidden" if isinstance(exc, Interdit)
                else "exit" if isinstance(exc, SystemExit) else "exception")
        frames = [{"line": fr.lineno, "code": (fr.line or (lines[fr.lineno - 1] if 0 < (fr.lineno or 0) <= len(lines) else "")).strip()}
                  for fr in extract_tb(exc.__traceback__) if fr.filename == path]
        try:
            message = str(exc)[:300]
        except Exception:
            message = ""
        return {"ok": False, "kind": kind, "stage": stage, "exc_type": type(exc).__name__,
                "message": message, "frames": frames[-3:], "elapsed": perf() - t0}

    def do_call(function, args):
        seed(f"{function}:{dumps(args)}")      # random reproductible : même situation, même tirage
        t0, stage = perf(), "load"
        try:
            ns = fresh_namespace()
            exec(code, ns)
            stage = "call"
            func = ns.get(function)
            if func is None or not callable(func):
                return {"ok": False, "kind": "missing_function" if func is None else "not_callable",
                        "function": function}
            value = func(*args)
            return {"ok": True, "value": _describe(value), "elapsed": perf() - t0}
        except BaseException as exc:      # noqa: BLE001 - we really want everything
            return error(exc, stage, t0)

    def do_inspect():
        t0 = perf()
        try:
            ns = fresh_namespace()
            exec(code, ns)
        except BaseException as exc:      # noqa: BLE001
            return error(exc, "load", t0)
        variable = "NOM_EQUIPE" if "NOM_EQUIPE" in ns else "PRENOM" if "PRENOM" in ns else None
        info = {"ok": True, "elapsed": perf() - t0, "name_variable": variable,
                "name_value": _describe(ns.get(variable)) if variable else None,
                "names": sorted(k for k in ns if not k.startswith("__")), "functions": {}}
        for name, value in ns.items():
            if name.startswith("__") or not callable(value):
                continue
            params = None
            try:
                params = [{"kind": p.kind.name, "default": p.default is not p.empty}
                          for p in inspect.signature(value).parameters.values()]
            except (TypeError, ValueError):
                pass
            info["functions"][name] = {
                "is_function": inspect.isfunction(value) and not inspect.iscoroutinefunction(value)
                and not inspect.isgeneratorfunction(value), "params": params}
        return info

    _apply_limits()
    _install_hook()          # permanent from here on
    send({"type": "ready", "syntax_error": syntax, "load_error": load_error})

    for line in proto_in:
        try:
            msg = loads(line)
        except ValueError:
            continue
        cmd = msg.get("cmd")
        if cmd == "quit":
            break
        if code is None:
            send({"ok": False, "kind": "syntax"})
        elif cmd == "call":
            send(do_call(msg["function"], msg["args"]))
        elif cmd == "inspect":
            send(do_inspect())


if __name__ == "__main__":
    main()
