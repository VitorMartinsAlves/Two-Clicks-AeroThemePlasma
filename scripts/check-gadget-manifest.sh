#!/usr/bin/env bash
set -Eeuo pipefail
manifest=${1:?Usage: check-gadget-manifest.sh MANIFEST}
[[ -r "$manifest" ]] || { echo "Missing readable manifest: $manifest" >&2; exit 1; }
for gadget in clock cpu notes rssfeeds slideshow weather; do
    if ! grep -Fxq "/usr/share/plasma/plasmoids/io.gitgud.catpswin56.gadgets.$gadget/metadata.json" "$manifest"; then
        printf "Missing AeroShell Gadget metadata: %s\n" "$gadget" >&2
        exit 1
    fi
done
