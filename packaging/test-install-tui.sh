#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
#
# Tests how the interface is installed, in a temporary folder: nothing of the
# system changes and nothing is downloaded. Needs no root.
#   ./packaging/test-install-tui.sh
set -u
cd "$(dirname "$0")/.." || exit 1
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
version=$(sed -n 's/^VERSION = "\(.*\)"$/\1/p' cli/venator)
failed=0
ok() { if [ "$2" = "$3" ]; then echo "ok    $1"; else echo "FAIL  $1: '$2' instead of '$3'"; failed=1; fi; }

program() { printf '#!/bin/sh\necho "venator-tui %s"\n# %s\n' "$1" "$2"; }
release() { # NAME TEXT: a folder like a release has
    mkdir -p "$work/$1"
    program "$version" "$2" >"$work/$1/venator-tui-x86_64"
}
expect() { # NAME [VERSION]: this release's program is the one the source knows
    echo "$(sha256sum <"$work/$1/venator-tui-x86_64" | cut -d' ' -f1)  v${2:-$version}" >"$work/src/packaging/venator-tui.sha256"
}
compiler() { # HOME VERSION COMMANDS: a stand-in for Blood
    mkdir -p "$work/$1/.blood/bin"
    printf '#!/bin/sh\nif [ "$1" = --version ]; then echo "blood %s"; exit; fi\nwhile [ "$1" != -o ]; do shift; done\n%s\n' "$2" "$3" >"$work/$1/.blood/bin/blood"
    chmod +x "$work/$1/.blood/bin/blood"
}
# install HOME RELEASE ROOT [COMMAND...]; the source is a copy, so a build
# made here before isn't replaced.
mkdir -p "$work/src/tui"; cp -r Makefile cli packaging systemd udev modules-load.d "$work/src/"
run() {
    local home=$1 from=$2 root=$3; shift 3
    env -u SUDO_USER HOME="$work/$home" PATH="${STUBS:-}/usr/bin:/bin" DESTDIR="$work/$root" PREFIX=/usr/local \
        VENATOR_TUI_URL="file://$work/$from" "$@" bash "$work/src/packaging/install-tui.sh" >"$work/out" 2>&1
}
is() { tail -n1 "$work/$1/usr/local/lib/venator/venator-tui" 2>/dev/null; }
left() { find "$work/$1" -type f 2>/dev/null | wc -l; }

release good downloaded; expect good
mkdir -p "$work/none"
run none good a; ok "a download with the right checksum: status" $? 0
ok "it is installed" "$(is a)" "# downloaded"
ok "it can be run" "$(stat -c %a "$work/a/usr/local/lib/venator/venator-tui")" 755
ok "nothing else is left there" "$(left a)" 1

# Whoever changes the program can change a checksum beside it too.
release bad changed; (cd "$work/bad" && sha256sum venator-tui-x86_64 >SHA256SUMS)
run none bad b; ok "a wrong checksum: status" $? 0
ok "it is not installed" "$(left b)" 0
ok "it says so" "$(grep -c 'checksum' "$work/out")" 1

expect good 0.9
run none good c; ok "a checksum of another version doesn't count" "$(left c)" 0
rm "$work/src/packaging/venator-tui.sha256"
run none good c; ok "without a checksum nothing is installed" "$(left c)" 0
expect good

run none missing d; ok "no Blood and no download: status" $? 0
ok "it says that the interface is missing" "$(grep -c 'has no interface' "$work/out")" 1
ok "nothing is left behind" "$(left d)" 0

run none missing a; ok "a failed update keeps what was there" "$(is a)" "# downloaded"

mkdir -p "$work/broken"; printf '#!/bin/sh\nexit 1\n' >"$work/broken/venator-tui-x86_64"
expect broken
run none broken e; ok "a program that doesn't run here is not installed" "$(left e)" 0
expect good

# Some systems don't run programs from /tmp.
if unshare -rm true 2>/dev/null && [ "$(id -u)" -ne 0 ]; then
    mkdir -p "$work/noexec" "$work/plain"
    printf '#!/bin/sh\nshift 3\nexec "$@"\n' >"$work/plain/runuser"; chmod +x "$work/plain/runuser"
    strict() { # RELEASE ROOT [FOLDER]: programs don't run from the temporary folder, nor from FOLDER
        mkdir -p "$work/$2/usr/local/lib/venator"
        STUBS="$work/plain:" run none "$1" "$2" TMPDIR="$work/noexec" unshare -rm sh -c '
            for dir in "$TMPDIR" ${1:+"$1"}; do mount -t tmpfs -o noexec tmpfs "$dir" || exit 9; done
            shift; "$@"; status=$?
            ls -A "$DESTDIR$PREFIX/lib/venator" >"'"$work"'/there"; exit $status' sh "${3:-}"
    }
    strict good k; ok "programs can't run in /tmp: status" $? 0
    ok "it is installed all the same" "$(is k)" "# downloaded"
    ok "nothing else is left there" "$(left k)" 1
    expect broken
    strict broken l; ok "one that doesn't run anywhere is not installed" "$(left l)" 0
    ok "and glibc is named" "$(grep -c glibc "$work/out")" 1
    expect good
    strict good n "$work/n/usr/local/lib/venator"; ok "nor where it is installed: status" $? 0
    ok "nothing is left there" "$(cat "$work/there")" ""
    ok "the folder is named, not glibc" "$(grep -c "n/usr/local/lib/venator" "$work/out") $(grep -c glibc "$work/out")" "1 0"
else
    echo "skip  /tmp without programs: no mounts here"
fi

program "$version" built >"$work/built"; chmod +x "$work/built"
compiler has 0.0.28 "cp '$work/built' \"\$2\"; id -un >'$work/builder'"
run has good f; ok "with Blood it is built" "$(is f)" "# built"
compiler older 0.0.27 "cp '$work/built' \"\$2\""
run older good g; ok "another version of Blood is not used" "$(is g)" "# downloaded"
rm -rf "$work/src/tui/build"
compiler fails 0.0.28 "exit 1"
run fails good h; ok "after a failed build it is downloaded" "$(is h)" "# downloaded"

# As root the compiler has to run as the person who called sudo.
if unshare -r true 2>/dev/null; then
    me=$(id -un)
    mkdir -p "$work/stubs"
    printf '#!/bin/sh\n[ "$1" = -u ] || exit 9\necho "$2" >>"%s/users"\nshift 3\nexec "$@"\n' "$work" >"$work/stubs/runuser"
    printf '#!/bin/sh\necho "$2:x:1:1::%s/has:/bin/sh"\n' "$work" >"$work/stubs/getent"
    chmod +x "$work/stubs/"*
    STUBS="$work/stubs:" run none good i SUDO_USER="$me" unshare -r
    ok "under sudo it is built" "$(is i)" "# built"
    ok "by the person who called sudo" "$(sort -u "$work/users")" "$me"
    : >"$work/users"
    STUBS="$work/stubs:" run none good j unshare -r
    ok "root alone never builds" "$(is j)" "# downloaded"
    ok "and doesn't run the download as root" "$(sort -u "$work/users")" nobody
else
    echo "skip  as root: no user namespaces here"
fi

# The Makefile, into a folder.
mkdir -p "$work/m/usr/local/share/venator/tui"; touch "$work/m/usr/local/share/venator/tui/tui.py"   # from v1.0
make -s -C "$work/src" install DESTDIR="$work/m" HOME="$work/none" VENATOR_TUI_URL="file://$work/good" >"$work/out" 2>&1
ok "make install: status" $? 0
ok "make install has the interface" "$(is m)" "# downloaded"
ok "the old Python interface is gone" "$(ls "$work/m/usr/local/share/venator/tui" 2>/dev/null)" ""
ok "and the command" "$([ -x "$work/m/usr/local/bin/venator" ] && echo yes)" yes
mkdir -p "$work/spy"
for c in rmmod lsmod systemctl udevadm rpm dnf sudo; do printf '#!/bin/sh\necho "%s $*" >>"%s/touched"\necho "venator 1 0"\n' "$c" "$work" >"$work/spy/$c"; chmod +x "$work/spy/$c"; done
grep -q 'ifeq ($(DESTDIR),)' Makefile || { echo "FAIL  uninstall from a folder would touch the system"; exit 1; }
PATH="$work/spy:$PATH" make -s uninstall DESTDIR="$work/m" >"$work/out" 2>&1
ok "make uninstall: status" $? 0
ok "make uninstall leaves nothing behind" "$(cd "$work/m" && find . -type f)" ""
ok "and doesn't touch the running system" "$(cat "$work/touched" 2>/dev/null)" ""

[ $failed = 0 ] && echo "all passed"
exit $failed
