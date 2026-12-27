#!/usr/bin/env python3
"""Checks the completion scripts in the real shells, by pressing Tab.

    python3 interop/shells.py [bash zsh fish]

Builds examples/shop.bx, starts each installed shell in a terminal of its own,
loads the script that `shop completion <shell>` writes, types a line, presses
Tab and compares what the shell made of it. A shell that isn't installed is
said and left out.
"""

import os
import pty
import re
import select
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# What's typed before Tab, and what the line is after it.
LINES = [
    ("shop ord", "shop orders "),
    ("shop orders sh", "shop orders show "),
    ("shop orders list --ci", "shop orders list --city "),
    ("shop orders list --state sh", "shop orders list --state shipped "),
    ("shop orders list --state=pa", "shop orders list --state=paid "),
    ("shop orders list --city 'Saint Jean' --li", "shop orders list --city 'Saint Jean' --limit "),
    ("shop orders show 17", "shop orders show 17 "),
    ("shop -v ord", "shop -v orders "),
    ("shop import mont", "shop import montreal.csv "),
    ("shop import two", "shop import two\\ words.csv "),
    ("shop import fold", "shop import folder/"),
    ("shop completion z", "shop completion zsh "),
    # Nothing fits, so nothing changes: no names of files where none belong.
    ("shop orders show mont", "shop orders show mont"),
    ("shop import note", "shop import note"),
]

# zsh offers any file when none has the right ending: it's how `_files` works.
OTHER = {("zsh", "shop import note"): "shop import notes.txt "}

START = {
    "bash": ["bash", "--noprofile", "--norc", "-i"],
    "zsh": ["zsh", "-f", "-i"],
    "fish": ["fish", "--no-config", "-i"],
}
LOAD = {
    "bash": 'PS1="> "; bind "set bell-style none"; eval "$(shop completion bash)"',
    "zsh": 'PS1="> "; unsetopt beep; autoload -Uz compinit; compinit -u -D; eval "$(shop completion zsh)"; '
    "keep() {{ print -rn -- $BUFFER > {folder}/line }}; zle -N keep; bindkey '^g' keep",
    "fish": "shop completion fish | source; bind \\cg 'commandline > {folder}/line'",
}


def read(fd, quiet=0.4, most=6.0):
    """Everything the shell writes until it's silent for `quiet` seconds."""
    out = b""
    end = time.time() + most
    while time.time() < end:
        ready, _, _ = select.select([fd], [], [], quiet)
        if not ready:
            break
        try:
            out += os.read(fd, 65536)
        except OSError:
            break
    return out.decode("utf-8", "replace")


def line_after(shell, folder, typed):
    """Types `typed` and Tab, and gives the line the shell has then."""
    env = {
        "PATH": folder + ":/usr/bin:/bin:/opt/homebrew/bin:/usr/local/bin",
        "HOME": folder,
        "TERM": "xterm",
        "LANG": "en_US.UTF-8",
    }
    kept = os.path.join(folder, "line")
    if os.path.exists(kept):
        os.remove(kept)

    pid, fd = pty.fork()
    if pid == 0:
        os.chdir(os.path.join(folder, "files"))
        os.execvpe(START[shell][0], START[shell], env)
    read(fd)
    os.write(fd, (LOAD[shell].format(folder=folder) + "\n").encode())
    read(fd, 0.7)
    os.write(fd, typed.encode() + b"\t")
    read(fd, 0.7)
    if shell == "bash":
        # bash 3.2 can't give its line to a function: it goes in the history.
        os.write(fd, b"\x01#\n")
        read(fd, 0.2)
        os.write(fd, ("history 2 | head -1 > " + kept + "\n").encode())
    else:
        os.write(fd, b"\x07")
    read(fd, 0.3)
    os.close(fd)
    os.waitpid(pid, 0)

    text = open(kept).read().rstrip("\n") if os.path.exists(kept) else "(nothing)"
    return re.sub(r"^\s*\d+\s+#", "", text) if shell == "bash" else text


def main():
    folder = os.path.realpath(tempfile.mkdtemp(prefix="cli-shells-"))
    wrong = 0
    try:
        program = os.path.join(folder, "shop")
        subprocess.run(
            ["binx", "build", "examples/shop.bx", "-o", program], cwd=ROOT, check=True, stdout=subprocess.DEVNULL
        )
        os.makedirs(os.path.join(folder, "files", "folder"))
        for name in ["montreal.csv", "two words.csv", "notes.txt"]:
            open(os.path.join(folder, "files", name), "w").close()

        for shell in sys.argv[1:] or ["bash", "zsh", "fish"]:
            if not shutil.which(shell):
                print(f"{shell}: not installed, left out")
                continue
            right = 0
            for typed, wanted in LINES:
                wanted = OTHER.get((shell, typed), wanted)
                got = line_after(shell, folder, typed)
                if got == wanted:
                    right += 1
                else:
                    wrong += 1
                    print(f"{shell}: {typed!r} became {got!r}, not {wanted!r}")
            print(f"{shell}: {right} of {len(LINES)} lines completed as they should")
    finally:
        shutil.rmtree(folder)
    sys.exit(1 if wrong else 0)


main()
