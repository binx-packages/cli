#!/usr/bin/env python3
"""Measures this package beside cobra and clap, on the same small program.

    python3 bench/run.py

Builds the three, then takes turns, three rounds, and keeps the best of each:
the time to make the program and run one command line in it, the time to make a
page of help (both inside one process), the time a user waits for the whole
program (200 starts), its size and the most memory it takes.
"""

import os
import re
import subprocess
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LINE = ["orders", "list", "--city", "Laval", "--limit", "10"]
STARTS = 200


def main():
    folder = tempfile.mkdtemp(prefix="cli-bench-")
    names = ["BinX cli", "Go cobra", "Rust clap"]
    programs = [os.path.join(folder, n) for n in ["binx", "go", "rust"]]
    quiet = {"check": True, "stdout": subprocess.DEVNULL}
    subprocess.run(["binx", "build", "bench/shop.bx", "-o", programs[0]], cwd=ROOT, **quiet)
    subprocess.run(["go", "build", "-ldflags=-s -w", "-o", programs[1], "."], cwd=os.path.join(HERE, "go"), **quiet)
    subprocess.run(["cargo", "build", "--release", "--quiet"], cwd=os.path.join(HERE, "rust"), **quiet)
    os.rename(os.path.join(HERE, "rust", "target", "release", "shop"), programs[2])

    best = {n: {} for n in names}

    def keep(name, what, value):
        best[name][what] = min(value, best[name].get(what, value))

    for _ in range(3):
        for name, program in zip(names, programs):
            out = subprocess.run([program, "--bench"], check=True, capture_output=True, text=True).stdout
            for line in out.splitlines():
                what, ns = line.split()
                keep(name, what, int(ns) / 1000)
            start = time.perf_counter()
            for _ in range(STARTS):
                subprocess.run([program, *LINE], **quiet)
            keep(name, "start", (time.perf_counter() - start) / STARTS * 1000)
            said = subprocess.run(["/usr/bin/time", "-l", program, *LINE], capture_output=True, text=True).stderr
            memory = re.search(r"(\d+)\s+maximum resident", said)
            keep(name, "memory", int(memory.group(1)) / 1e6 if memory else 0)

    print("|  | " + " | ".join(names) + " |\n|---|" + "---:|" * len(names))
    rows = [
        ("make the program, run one line", "run", "{:.1f} µs"),
        ("make one page of help", "help", "{:.1f} µs"),
        ("the whole program, from the start to its end", "start", "{:.2f} ms"),
        ("most memory", "memory", "{:.1f} MB"),
    ]
    for title, what, form in rows:
        print(f"| {title} | " + " | ".join(form.format(best[n][what]) for n in names) + " |")
    sizes = [os.path.getsize(p) / 1e6 for p in programs]
    print("| size of the program | " + " | ".join(f"{s:.1f} MB" for s in sizes) + " |")

    for p in programs:
        os.remove(p)
    os.rmdir(folder)


main()
