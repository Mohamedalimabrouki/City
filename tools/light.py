"""Runs one heavy command without filling the Mac's memory (Ali, 27 December: "that has not to use much RAM").

  .venv/bin/python tools/light.py [--max 3] [--free 35] [--wait 30] COMMAND ...

It waits until no other heavy job runs (its own lock `output/.heavy`, and the lock of the game's session, which it only
looks at) and `--free` percent of the Mac's memory are free, for `--wait` minutes at most. Then it runs the command at low
priority, adds up the memory of the command and of all it starts, and stops them when they pass `--max` GB or when the Mac
has less than 12 percent free. At the end it prints the peak. Commands with workers: give one (`build --workers 1`).

A small job (`--max` of 0.6 or less, for example a picture with `tools/look.py`) does not wait for a heavy one: three small
ones may run beside it. The game's session does not hold up a job that would still leave 40 percent of the memory free.
"""
from __future__ import annotations

import argparse
import ctypes
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

HOME = Path(str(Path(__file__).resolve().parents[1]).split("/.claude/worktrees/")[0])    # worktrees share the project's locks
LOCK = HOME / "output" / ".heavy"
SMALL, SLOTS = 0.6, [HOME / "output" / f".small{k}" for k in (1, 2, 3)]
GAME = Path.home() / "Desktop/Tounes Rush Opus/Workshop/.heavy"       # the game's session: look only, never touch
LEAST = 12                                                            # percent free: below this nothing heavy may go on
SPARE = 40                                                            # percent left free: then the game need not be waited for


def free_percent() -> int:
    """How much of the Mac's memory is free, as `memory_pressure` says it."""
    level = ctypes.c_int(0)
    return level.value if ctypes.CDLL(None).memorystatus_get_level(ctypes.byref(level)) == 0 else 100


def family(pid: int, lib) -> list:
    """A process and all it started, and what those started."""
    kids = (ctypes.c_int * 256)()
    n = lib.proc_listchildpids(pid, kids, ctypes.sizeof(kids))
    return [pid] + [q for k in kids[:max(0, min(n, 256))] if k for q in family(k, lib)]


def footprint(pid: int, lib) -> int:
    """Bytes of memory of one process, as Activity Monitor shows them (`ri_phys_footprint` of rusage_info_v2)."""
    info = (ctypes.c_uint64 * 32)()
    return info[9] if lib.proc_pid_rusage(pid, 2, ctypes.byref(info)) == 0 else 0


def held(lock: Path) -> bool:
    """Whether a job that still runs holds this lock. A lock whose process is gone does not count."""
    try:
        os.kill(int(lock.read_text()), 0)
        return True
    except PermissionError:
        return True
    except (OSError, ValueError):
        return False


def busy(locks: list, most: float) -> str:
    """Who runs now, so that this job of at most `most` GB must wait, or nothing."""
    share = 100 * most * 1e9 / (os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE"))
    if locks == [LOCK] and GAME.exists() and free_percent() - share < SPARE:
        return "the game's session"
    return "another job of the City" if all(held(lock) for lock in locks) else ""


def take(locks: list) -> Path | None:
    """One of the locks, for this process alone."""
    LOCK.parent.mkdir(exist_ok=True)
    for lock in locks:
        if held(lock):
            continue
        lock.unlink(missing_ok=True)
        try:
            with open(lock, "x") as f:
                f.write(str(os.getpid()))
            return lock
        except FileExistsError:
            continue
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--max", type=float, default=3.0, help="GB for the command and all it starts")
    ap.add_argument("--free", type=int, default=35, help="percent of the Mac's memory that must be free before it starts")
    ap.add_argument("--wait", type=float, default=30.0, help="minutes to wait for that")
    ap.add_argument("command", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    command = a.command[1:] if a.command[:1] == ["--"] else a.command
    if not command:
        ap.error("which command?")
    if sys.platform != "darwin":
        return subprocess.call(command)
    end, told, locks = time.time() + 60 * a.wait, "", SLOTS if a.max <= SMALL else [LOCK]
    while True:
        why = busy(locks, a.max) or (f"only {free_percent()}% of the memory is free" if free_percent() < a.free else "")
        mine = None if why else take(locks)
        if mine:
            break
        if time.time() > end:
            print(f"light: not started, {why or 'another job took its turn'}", flush=True)
            return 75
        if why != told:
            print(f"light: waiting, {why}", flush=True)
            told = why
        time.sleep(0.5)
    lib, peak, stop, start = ctypes.CDLL("/usr/lib/libproc.dylib"), 0, "", time.time()
    try:
        os.nice(10)                             # what it starts inherits it: Ali's own programs go first
    except OSError:
        pass
    try:
        run = subprocess.Popen(command, process_group=0)
        while run.poll() is None:
            now = sum(footprint(p, lib) for p in family(run.pid, lib))
            peak = max(peak, now)
            stop = f"it passed {a.max:g} GB" if now > a.max * 1e9 else f"the Mac had only {free_percent()}% free" if free_percent() < LEAST else ""
            if stop:
                os.killpg(run.pid, signal.SIGTERM)
                try:
                    run.wait(10)
                except subprocess.TimeoutExpired:
                    os.killpg(run.pid, signal.SIGKILL)
                break
            time.sleep(0.25)
        code = run.wait()
    except KeyboardInterrupt:
        os.killpg(run.pid, signal.SIGTERM)
        code = 130
    finally:
        mine.unlink(missing_ok=True)
    print(f"light: {'stopped, ' + stop if stop else 'done'}; at most {peak / 1e9:.2f} GB, {time.time() - start:.0f} s, "
          f"{free_percent()}% of the memory is free", flush=True)
    return 1 if stop else code


if __name__ == "__main__":
    sys.exit(main())
