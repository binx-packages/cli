#!/bin/sh
# Runs the package's tests with coverage: ./test.sh [binx test arguments]
#
# Every line must run (100%). The completion scripts are checked in the real
# shells apart: python3 interop/shells.py
set -eu
cd "$(dirname "$0")"

binx test --coverage --min 100 "$@"
