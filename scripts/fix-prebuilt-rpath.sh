#!/usr/bin/env bash
# Fix the private SMOD decoration dependency without globally exposing Qt
# plugin directories to the dynamic linker. Used only for prebuilt packages.
set -Eeuo pipefail

root="${1:-/}"
[[ "$root" == /* && -d "$root" ]] || { echo "Expected an absolute installation root" >&2; exit 1; }
root="${root%/}"
plugin="$root/usr/lib/qt6/plugins/kwin/effects/plugins/smodglow.so"
dependency="$root/usr/lib/qt6/plugins/org.kde.kdecoration3/org.smod.smod.so"
relative='$ORIGIN/../../../org.kde.kdecoration3'

[[ -f "$plugin" && -f "$dependency" ]] || {
    echo "SMOD plugin layout has changed: expected $plugin and $dependency" >&2
    exit 1
}
if ! patchelf --print-needed "$plugin" | grep -Fxq 'org.smod.smod.so'; then
    echo "SMOD Glow no longer links the expected decoration library; review upstream changes." >&2
    exit 1
fi
# Preserve existing paths and avoid appending duplicates on repeated runs.
old_rpath="$(patchelf --print-rpath "$plugin")"
case ":$old_rpath:" in
    *":$relative:"*) ;;
    *) patchelf --add-rpath "$relative" "$plugin" ;;
esac
# Confirm that the packaged library is the actual resolution, not a copy
# installed elsewhere. No LD_LIBRARY_PATH override is used for this test.
resolved="$(env -u LD_LIBRARY_PATH ldd "$plugin" | awk '$1=="org.smod.smod.so" && $2=="=>" {print $3}')"
[[ -n "$resolved" && -f "$resolved" && "$(realpath -- "$resolved")" == "$(realpath -- "$dependency")" ]] || {
    printf 'SMOD Glow resolved to an unexpected library: %s\n' "$resolved" >&2
    exit 1
}
printf 'Verified SMOD Glow RUNPATH: %s\n' "$(patchelf --print-rpath "$plugin")"
