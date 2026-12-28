#!/usr/bin/env python3
"""Compares this package with Go's pflag and Rust's clap on random lines.

    python3 interop/compare.py [lines] [seed] [--keep]

Makes command lines from a seed, gives them to three programs with the same
options (lines.bx, go/ and rust/), and compares the values. When one refuses a
line and another doesn't, the reason must be one of those below: they are the
differences the README names. `--keep` writes the lines and this package's
answers to tests/data/lines.txt, which the ordinary tests read.
"""

import json
import os
import random
import re
import subprocess
import sys
import tempfile
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

LONG = ["all", "brief", "city", "size", "ratio", "verbose", "tag", "ids"]
SHORT = "abcsrvti"
TEXTS = ["Laval", "a=b", "", "two words", "Québec", "x,y", "7", "-", "it's", "=", "東京", "a\\b", "\"q\""]
NUMBERS = ["0", "7", "-3", "42", "1.5", "-0.25", "9223372036854775807", "9223372036854775808", "x", "1e3", ""]


def value(r, name):
    if name in ("size", "s"):
        return r.choice(NUMBERS)
    if name in ("ratio", "r"):
        return r.choice(NUMBERS)
    if name in ("ids", "i"):
        return ",".join(r.choice(["1", "22", "-3", "4"]) for _ in range(r.randint(1, 3))) + r.choice(["", "", "", ",", ",x"])
    return r.choice(TEXTS)


def line(r):
    out = []
    for _ in range(r.randint(0, 6)):
        kind = r.random()
        if kind < 0.25:
            name = r.choice(LONG)
            out.append("--" + name)
            if name not in ("all", "brief", "verbose") and r.random() < 0.9:
                out.append(value(r, name))
        elif kind < 0.45:
            name = r.choice(LONG)
            text = r.choice(["true", "false", "maybe"]) if name in ("all", "brief") else value(r, name)
            out.append(f"--{name}={text}")
        elif kind < 0.7:
            word = "-" + "".join(r.choice(SHORT) for _ in range(r.randint(1, 3)))
            out.append(word + (r.choice(["", "="]) + value(r, word[-1]) if r.random() < 0.4 else ""))
            if r.random() < 0.6:
                out.append(value(r, word[-1]))
        elif kind < 0.9:
            out.append(r.choice(TEXTS + ["-5", "12"]))
        elif kind < 0.94:
            out.append("--")
        else:
            out.append(r.choice(["--nope", "-x", "--ctiy=1", "-", "---"]))
    return out


def same(ours, theirs):
    """The same values; a Float is compared as a number."""
    for k in ours:
        a, b = ours[k], theirs[k]
        if a != b and not (k == "ratio" and float(a) == float(b)):
            return False
    return True


# Why one refuses what the other takes: a name, and a test of (words, ours, theirs).
def number(words):
    return any(re.match(r"-\d", w) for w in words)


def dashed_value(words):
    """Is a word that starts with a dash where a value goes?"""
    for a, b in zip(words, words[1:]):
        takes = a in ("--city", "--size", "--ratio", "--tag", "--ids") or re.fullmatch(r"-[abv]*[csrti]", a)
        if takes and b.startswith("-") and b != "-":
            return True
    return False


REASONS = {
    "pflag": [
        ("pflag takes any word after an option as its value, an option too", lambda w, o, t: "error" in o and dashed_value(w)),
        ("pflag reads -5 as an option", lambda w, o, t: "error" in t and "error" not in o and number(w)),
        ("pflag reads -c= as the value =", lambda w, o, t: any(re.fullmatch(r"-[abv]*[ct]=", x) for x in w)),
    ],
    "clap": [
        ("clap's switches take no value: --all=true", lambda w, o, t: "error" in t and any(re.search(r"^(--(all|brief|verbose)|-[abv]+)=", x) for x in w)),
    ],
}


def ask(command, path):
    if command[0].endswith("bx"):
        out = subprocess.run([*command, path], check=True, capture_output=True).stdout
    else:
        with open(path) as f:
            out = subprocess.run(command, stdin=f, check=True, capture_output=True).stdout
    return [json.loads(x) for x in out.decode().splitlines()]


def main():
    numbers = [a for a in sys.argv[1:] if a.isdigit()]
    count = int(numbers[0]) if numbers else 20000
    r = random.Random(int(numbers[1]) if len(numbers) > 1 else 1)
    lines = [line(r) for _ in range(count)]

    folder = tempfile.mkdtemp(prefix="cli-compare-")
    path = os.path.join(folder, "lines")
    program = os.path.join(folder, "bx")
    with open(path, "w") as f:
        f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in lines)
    subprocess.run(["binx", "build", "interop/lines.bx", "-o", program], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    subprocess.run(["go", "build", "-o", "box", "."], cwd=os.path.join(HERE, "go"), check=True)
    subprocess.run(["cargo", "build", "--release", "--quiet"], cwd=os.path.join(HERE, "rust"), check=True)

    ours = ask([program], path)
    others = {
        "pflag": ask([os.path.join(HERE, "go", "box")], path),
        "clap": ask([os.path.join(HERE, "rust", "target", "release", "clap-box")], path),
    }
    os.remove(path)
    os.remove(program)
    os.rmdir(folder)

    bad = 0
    print(f"{count} lines, {sum('error' in o for o in ours)} refused by this package")
    for name, theirs in others.items():
        seen = Counter()
        for words, o, t in zip(lines, ours, theirs):
            if "error" in o and "error" in t:
                seen["both refuse"] += 1
            elif "error" not in o and "error" not in t and same(o, t):
                seen["the same values"] += 1
            else:
                why = next((why for why, test in REASONS[name] if test(words, o, t)), None)
                seen[why or "NOT EXPLAINED"] += 1
                if why is None:
                    bad += 1
                    if bad <= 12:
                        print(f"  {name}: {json.dumps(words, ensure_ascii=False)}\n    ours   {o}\n    theirs {t}")
        for why, n in seen.most_common():
            print(f"{name}: {n:7}  {why}")

    if "--keep" in sys.argv:
        with open(os.path.join(ROOT, "tests/data", "lines.txt"), "w") as f:
            for words, o in zip(lines, ours):
                f.write(json.dumps(words, ensure_ascii=False) + "\t" + json.dumps(o, ensure_ascii=False, separators=(",", ":")) + "\n")
    sys.exit(1 if bad else 0)


main()
