#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
source "$ROOT/scripts/check-prebuilt-abi.sh"
temp="$(mktemp -d)"
trap 'rm -rf -- "$temp"' EXIT
pacman() {
    case "$3" in
        breeze-icons) echo "breeze-icons 6.32.0-1.1" ;;
        kwin) echo "kwin 6.8.4-2.1" ;;
        qt6-base) echo "qt6-base 6.11.0-1" ;;
        epoch-pkg) echo "epoch-pkg 1:6.32.0-1" ;;
        *) return 1 ;;
    esac
}
printf '%s\n' 'breeze-icons 6.32.0-1' 'kwin 6.8.4-1' > "$temp/abi"
check_prebuilt_abi "$temp/abi" final
printf '%s\n' 'breeze-icons 6.33.0-1' 'qt6-base 6.11.1-1' 'kwin 6.8.4-1' > "$temp/abi"
if check_prebuilt_abi "$temp/abi" initial 2>"$temp/errors"; then exit 1; fi
grep -Fq 'breeze-icons instalado=6.32.0-1.1' "$temp/errors"
grep -Fq 'qt6-base instalado=6.11.0-1' "$temp/errors"
printf '%s\n' 'missing 6.0-1' > "$temp/abi"
check_prebuilt_abi "$temp/abi" initial
if check_prebuilt_abi "$temp/abi" final; then exit 1; fi
printf '%s\n' 'epoch-pkg 2:6.32.0-1' > "$temp/abi"
if check_prebuilt_abi "$temp/abi" initial; then exit 1; fi
printf '%s\n' 'breeze-icons 6.32.0-1 unexpected' > "$temp/abi"
if check_prebuilt_abi "$temp/abi" initial; then exit 1; fi
: > "$temp/abi"
if check_prebuilt_abi "$temp/abi" initial; then exit 1; fi
echo "ABI checks passed."
