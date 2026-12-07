#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
for tool in cc patchelf ldd; do
    if ! command -v "$tool" >/dev/null; then
        echo "SKIP: SMOD RUNPATH fixture needs $tool"
        exit 0
    fi
done
TMP="$(mktemp -d)"
trap 'rm -rf -- "$TMP"' EXIT
root="$TMP/stage"
plugin_dir="$root/usr/lib/qt6/plugins/kwin/effects/plugins"
dep_dir="$root/usr/lib/qt6/plugins/org.kde.kdecoration3"
mkdir -p "$plugin_dir" "$dep_dir"
printf '%s\n' 'int smod_fixture(void) { return 42; }' > "$TMP/dep.c"
printf '%s\n' 'extern int smod_fixture(void); int glow_fixture(void) { return smod_fixture(); }' > "$TMP/plugin.c"
cc -shared -fPIC -Wl,-soname,org.smod.smod.so "$TMP/dep.c" -o "$dep_dir/org.smod.smod.so"
cc -shared -fPIC "$TMP/plugin.c" -L"$dep_dir" -l:org.smod.smod.so \
    -Wl,-rpath,'$ORIGIN/existing' -o "$plugin_dir/smodglow.so"
plugin="$plugin_dir/smodglow.so"
before="$(env -u LD_LIBRARY_PATH ldd "$plugin")"
grep -Fq 'org.smod.smod.so => not found' <<< "$before"
bash "$ROOT/scripts/fix-prebuilt-rpath.sh" "$root"
expected='$ORIGIN/../../../org.kde.kdecoration3'
actual="$(patchelf --print-rpath "$plugin")"
[[ ":$actual:" == *":$expected:"* && ":$actual:" == *':$ORIGIN/existing:'* ]]
bash "$ROOT/scripts/fix-prebuilt-rpath.sh" "$root"
[[ "$(patchelf --print-rpath "$plugin")" == "$actual" ]]
# The payload must also work after relocation, as in the client staging check.
mv "$root" "$TMP/relocated"
env -u LD_LIBRARY_PATH python3 - "$TMP/relocated/usr/lib/qt6/plugins/kwin/effects/plugins/smodglow.so" <<'PY'
import ctypes
import sys
assert ctypes.CDLL(sys.argv[1]).glow_fixture() == 42
PY
echo "PASS: SMOD private dependency resolves after relocation; existing RUNPATH preserved."
