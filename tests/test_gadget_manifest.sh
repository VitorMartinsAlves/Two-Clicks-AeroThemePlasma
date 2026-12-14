#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
temp="$(mktemp -d)"
trap 'rm -rf -- "$temp"' EXIT
for gadget in clock cpu notes rssfeeds slideshow; do
    printf "/usr/share/plasma/plasmoids/io.gitgud.catpswin56.gadgets.%s/metadata.json\n" "$gadget"
done > "$temp/complete"
printf "%s\n" "/usr/lib/qt6/plugins/plasma/applets/io.gitgud.catpswin56.gadgets.weather.so" >> "$temp/complete"
bash "$ROOT/scripts/check-gadget-manifest.sh" "$temp/complete"
for gadget in clock cpu notes rssfeeds slideshow; do
    grep -v "\.$gadget/metadata.json$" "$temp/complete" > "$temp/missing"
    if bash "$ROOT/scripts/check-gadget-manifest.sh" "$temp/missing"; then
        echo "Incomplete gadget manifest incorrectly accepted" >&2; exit 1
    fi
done

grep -v "\.weather\.so$" "$temp/complete" > "$temp/missing"
if bash "$ROOT/scripts/check-gadget-manifest.sh" "$temp/missing"; then
    echo "Missing weather plugin incorrectly accepted" >&2; exit 1
fi
