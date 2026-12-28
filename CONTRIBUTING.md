# Contributing to cli

Thanks for helping! cli makes command-line programs in BinX: commands, options, help, errors, completion for the shell and man pages.

## Reporting a problem or an idea

Questions and open-ended ideas go to the [discussions board](https://github.com/orgs/binx-lang/discussions), shared by every BinX repository. For a bug or a concrete change, use the issue forms: they ask for what's needed to act on it (the smallest program and command line that show it, `binx --version`, your system and shell). Search the issues first; it may already be there. A security problem (a crash or a hang on hostile input, a secret that is shown) goes to GitHub's private [Report a vulnerability](https://github.com/binx-packages/cli/security/advisories/new) form, never a public issue.

## Pull requests

Every change comes with a test, and `./test.sh` passes: it requires every line of the package to run. Format with `binx fmt`, and say what changed in the README.

Some changes need one more check, with programs that `./test.sh` doesn't use:

- How a command line is read: `python3 interop/compare.py` compares with pflag and clap (needs Go and Rust).
- Completion: `python3 interop/shells.py` presses Tab in the shells you have.
- Colors, widths and questions: `python3 interop/terminal.py`.
- Speed: `python3 bench/run.py`, before and after.

Every text the package says is a key of `TEXTS` in `languages/fr.bx` too; a test finds the ones that are missing.

For anything bigger than a fix, open an issue first. One pull request per change.

Everything else (how to behave, what makes a good change) is in the [BinX contributing guide](https://github.com/binx-lang/compiler/blob/main/CONTRIBUTING.md).

## License of contributions

This repository is licensed under the [Apache License, Version 2.0](LICENSE). By sending a pull request, you agree that your contribution is licensed the same way (section 5 of the license), including its patent grant. Only send code you wrote yourself, or code whose license allows it.
