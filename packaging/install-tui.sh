#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
#
# Installs the terminal interface as $PREFIX/lib/venator/venator-tui.
# Called by `make install`.
#
#   1. Builds it from tui/ if the user has Blood 0.0.28, as that user,
#      never as root.
#   2. Otherwise downloads the ready-made program of this version from GitHub
#      and installs it only if its SHA-256 checksum is the one in
#      packaging/venator-tui.sha256. That file is part of the source, so a
#      changed download can't bring its own checksum.
#
# If neither works, the rest of Venator still installs, so this never fails.
# Blood itself is never installed.
#
# DESTDIR, PREFIX   as in the Makefile
# VENATOR_TUI_URL   another place to download from
set -u

BLOOD_VERSION=0.0.28
ASSET=venator-tui-x86_64

root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
version=$(sed -n 's/^VERSION = "\(.*\)"$/\1/p' "$root/cli/venator")
url=${VENATOR_TUI_URL:-https://github.com/Exyons/Venator/releases/download/v$version}
target="${DESTDIR:-}${PREFIX:-/usr/local}/lib/venator/venator-tui"

step() { printf '==> %s\n' "$*"; }
warn() { printf '!! %s\n' "$*" >&2; }

# Run a command without root's rights: as USER when we are root.
as() {
    local user=$1; shift
    if [ "$(id -u)" -eq 0 ]; then runuser -u "$user" -- "$@"; else "$@"; fi
}

# --version only works if the system has everything the program needs.
runs_here() { as "$1" "$2" --version >/dev/null 2>&1; }

# Some systems don't allow programs in every folder, often not in /tmp.
allows_programs() { # FOLDER
    local try=$1/.venator-try status
    printf '#!/bin/sh\n' >"$try" && chmod 755 "$try" && as nobody "$try" 2>/dev/null
    status=$?
    rm -f "$try"
    return $status
}

put_in_place() {
    install -Dm755 "$1" "$target.new" && mv -f "$target.new" "$target" && return
    rm -f "$target.new"
    return 1
}

build() {
    local user home blood out
    if [ "$(id -u)" -eq 0 ]; then
        user=${SUDO_USER:-}
        [ -n "$user" ] && [ "$user" != root ] || return 1
        home=$(getent passwd "$user" | cut -d: -f6)
    else
        user=$(id -un) home=${HOME:-}
    fi
    blood=$home/.blood/bin/blood
    [ -n "$home" ] && [ -x "$blood" ] || return 1
    case "$(as "$user" env HOME="$home" "$blood" --version 2>/dev/null </dev/null)" in
        "blood $BLOOD_VERSION" | "blood $BLOOD_VERSION "*) ;;
        *) return 1 ;;
    esac
    step "Building the interface with Blood $BLOOD_VERSION as $user (this can take a minute)"
    out=$root/tui/build/venator-tui
    if as "$user" env HOME="$home" sh -c 'cd "$1" && mkdir -p build && exec "$2" build venator_tui.main --release -o "$3"' \
            sh "$root/tui" "$blood" "$out" </dev/null >"$tmp/build.log" 2>&1 &&
            runs_here "$user" "$out" && put_in_place "$out"; then
        return 0
    fi
    warn "Building the interface failed:"
    tail -n 5 "$tmp/build.log" >&2
    return 1
}

fetch() { # NAME
    local only='=https'
    [ -z "${VENATOR_TUI_URL:-}" ] || only='=https,file'
    if command -v curl >/dev/null 2>&1; then
        curl -fsSL --proto "$only" --proto-redir =https --connect-timeout 10 --max-time 120 -o "$tmp/$1" "$url/$1" 2>/dev/null
    elif command -v wget >/dev/null 2>&1; then
        wget -q --timeout=30 --tries=1 -O "$tmp/$1" "$url/$1"
    else
        return 1
    fi
}

download() {
    local wanted got
    if [ "$(uname -m)" != x86_64 ]; then
        warn "The ready-made interface needs a 64-bit Intel or AMD processor."
        return 1
    fi
    wanted=$(awk -v version="v$version" '$2 == version { print $1; exit }' "$root/packaging/venator-tui.sha256" 2>/dev/null)
    if [ -z "$wanted" ]; then
        warn "There is no ready-made interface for v$version yet."
        return 1
    fi
    step "Downloading the interface for v$version"
    if ! fetch "$ASSET"; then
        warn "Couldn't download the interface for v$version."
        return 1
    fi
    got=$(sha256sum "$tmp/$ASSET" | cut -d' ' -f1)
    if [ "$wanted" != "$got" ]; then
        warn "The downloaded interface has a wrong checksum. It was not installed."
        return 1
    fi
    chmod 755 "$tmp/$ASSET"
    if runs_here nobody "$tmp/$ASSET"; then
        put_in_place "$tmp/$ASSET"
        return
    fi
    if ! allows_programs "$tmp"; then
        # Try it where it will be used.
        if install -Dm755 "$tmp/$ASSET" "$target.new" && runs_here nobody "$target.new"; then
            mv -f "$target.new" "$target" && return
        fi
        rm -f "$target.new"
        if ! allows_programs "${target%/*}"; then
            warn "The ready-made interface can't run from ${target%/*}: programs aren't allowed there."
            return 1
        fi
    fi
    warn "The ready-made interface doesn't run here. It needs glibc 2.34 or newer."
    return 1
}

tmp=$(mktemp -d) || exit 0
trap 'rm -rf "$tmp"' EXIT
chmod 755 "$tmp"        # so that `nobody` can try the download

if build || download; then
    step "Installed the interface to $target"
elif [ -e "$target" ]; then
    warn "The interface that was already installed stays. Run this again to update it."
else
    warn "This install has no interface, so \`venator tui\` won't work."
    warn "Everything else is installed, and every setting works as a command."
fi
exit 0
