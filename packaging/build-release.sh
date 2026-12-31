#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
#
# Builds the interface for a GitHub release, dist/venator-tui-x86_64, and
# writes its checksum to packaging/venator-tui.sha256, which the installer
# compares downloads with. It has to run on any 64-bit Intel or AMD processor
# and with glibc 2.34, so both are checked. Nothing is uploaded.
set -euo pipefail

NEWEST_GLIBC=2.34
cd "$(dirname "$0")/.."
fail() { echo "xx $*" >&2; exit 1; }

version=$(sed -n 's/^VERSION = "\(.*\)"$/\1/p' cli/venator)
blood=$(command -v blood || echo "$HOME/.blood/bin/blood")
out=$PWD/dist/venator-tui-x86_64

[ "$(uname -m)" = x86_64 ] || fail "This has to run on x86_64."
case "$("$blood" --version </dev/null)" in
    "blood 0.0.28"*) ;;
    *) fail "This needs Blood 0.0.28." ;;
esac

rm -rf dist; mkdir -p dist
(cd tui-blood && BLOOD_CPU=generic "$blood" build venator_tui.main --release -o "$out" </dev/null)

[ "$("$out" --version)" = "venator-tui $version" ] ||
    fail "The interface says $("$out" --version), the command is $version."

needs=$(objdump -T "$out" | grep -o 'GLIBC_[0-9.]*' | sed 's/GLIBC_//' | sort -Vu | tail -n 1)
[ "$(printf '%s\n' "$needs" "$NEWEST_GLIBC" | sort -V | tail -n 1)" = "$NEWEST_GLIBC" ] ||
    fail "It needs glibc $needs; $NEWEST_GLIBC is the newest allowed."

# AVX instructions use ymm or zmm registers, or start with a v.
avx=$(objdump -d --no-show-raw-insn "$out" | grep -cE '%[yz]mm|^ *[0-9a-f]+:[[:space:]]+v[a-z]' || true)
[ "$avx" = 0 ] || fail "It has $avx AVX instructions; older processors can't run it."

echo "$(sha256sum <"$out" | cut -d' ' -f1)  v$version" >packaging/venator-tui.sha256
echo "dist/venator-tui-x86_64 for v$version: glibc $needs or newer, no AVX."
echo "Commit packaging/venator-tui.sha256, tag that commit v$version and add"
echo "dist/venator-tui-x86_64 to the GitHub release. Building again changes both."
