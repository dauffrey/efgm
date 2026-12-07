#!/bin/sh
set -eu
cd "$(dirname "$0")"
if find EFGM -name '*.lean' -exec grep -nE '\b(sorry|admit|native_decide|axiom|unsafe)\b' {} +; then
    echo "Forbidden proof escape found" >&2
    exit 1
fi
lake build
audit=$(lake env lean Audit.lean)
printf '%s\n' "$audit"
if test "$(printf '%s\n' "$audit" | grep -c "^'EFGM\.")" -ne "$(grep -hc '^theorem ' EFGM/*.lean | awk '{ n += $1 } END { print n }')"; then
    echo "Incomplete axiom coverage" >&2
    exit 1
fi
if printf '%s\n' "$audit" | grep -E 'depends on axioms:' |
    grep -Ev '\[(propext|Classical\.choice|Quot\.sound)(, (propext|Classical\.choice|Quot\.sound))*\]$'; then
    echo "Unexpected axiom dependency" >&2
    exit 1
fi
