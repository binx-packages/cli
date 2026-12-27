#!/usr/bin/env python3
"""Checks what only a real terminal shows: colors, its width, and questions.

    python3 interop/terminal.py

Builds examples/shop.bx and runs it in terminals of its own.
"""

import fcntl
import os
import pty
import select
import struct
import subprocess
import tempfile
import termios
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def play(program, args, answers=(), columns=80, env=None, before=""):
    """Runs it in a terminal, answers each time it waits, and gives the screen
    and the exit code."""
    pid, fd = pty.fork()
    if pid == 0:
        fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", 24, columns, 0, 0))
        os.execve("/bin/sh", ["sh", "-c", f"{before} exec \"$0\" \"$@\"", program, *args], {"TERM": "xterm", **(env or {})})
    screen = b""
    left = list(answers)
    end = time.time() + 10
    while time.time() < end:
        ready, _, _ = select.select([fd], [], [], 0.4)
        if ready:
            try:
                got = os.read(fd, 65536)
            except OSError:
                break
            if not got:
                break
            screen += got
        elif left:
            os.write(fd, left.pop(0).encode())
    _, status = os.waitpid(pid, 0)
    os.close(fd)
    return screen.decode().replace("\r\n", "\n"), os.waitstatus_to_exitcode(status)


def main():
    folder = tempfile.mkdtemp(prefix="cli-terminal-")
    program = os.path.join(folder, "shop")
    failed = 0

    def check(name, ok, seen):
        nonlocal failed
        print(("ok    " if ok else "WRONG ") + name)
        if not ok:
            failed += 1
            print(repr(seen))

    try:
        subprocess.run(["binx", "build", "examples/shop.bx", "-o", program], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)

        seen, _ = play(program, ["--help"])
        check("colors on a terminal", "\x1b[33mUsage:" in seen, seen)
        seen, _ = play(program, ["--help"], env={"NO_COLOR": "1"})
        check("no colors with NO_COLOR", "\x1b" not in seen, seen)
        seen, code = play(program, ["nothing"])
        check("errors in color, exit code 2", "\x1b[1;31merror:" in seen and code == 2, (seen, code))

        for columns in (50, 90, 200):
            seen, _ = play(program, ["orders", "list", "--help"], columns=columns, env={"NO_COLOR": "1"})
            widest = max(len(x) for x in seen.split("\n"))
            check(f"help in {columns} columns: the widest line has {widest}", widest <= min(columns, 100), seen)

        plain = {"NO_COLOR": "1"}
        seen, code = play(program, ["orders", "cancel"], ["17\n", "1234\n", "y\n"], env=plain)
        check("asks, hides the secret, confirms", "Which order? 17\n" in seen and "1234" not in seen and "is cancelled" in seen and code == 0, (seen, code))
        seen, code = play(program, ["orders", "cancel", "17", "--code", "1234"], ["n\n"], env=plain)
        check("no is no", "Cancel order 17? [y/N] n\n" in seen and "nothing was done" in seen and code == 1, (seen, code))
        seen, code = play(program, ["orders", "cancel", "17"], ["\x04"], env=plain)
        check("the end of the input", "--code <code> is missing" in seen and code == 2, (seen, code))

        out = os.path.join(folder, "out")
        with open(out, "w") as f:
            done = subprocess.run([program, "orders", "show", "2000"], stdout=f, stderr=subprocess.PIPE, text=True)
        check("errors stay out of a file", os.path.getsize(out) == 0 and "no order 2000" in done.stderr and done.returncode == 66, done)
        os.remove(out)
        done = subprocess.run([program, "orders", "cancel", "17"], stdin=subprocess.DEVNULL, capture_output=True, text=True)
        check("a script isn't asked", done.returncode == 2 and "is missing" in done.stderr, done)
    finally:
        os.remove(program)
        os.rmdir(folder)
    raise SystemExit(1 if failed else 0)


main()
