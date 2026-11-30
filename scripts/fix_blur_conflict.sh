#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ORIGINAL_ARGS=("$@")

if [[ -n "${FLATPAK_ID:-}" && -z "${ATP_BLUR_HOST_SPAWNED:-}" ]]; then
    if command -v flatpak-spawn >/dev/null 2>&1; then
        exec flatpak-spawn --host env ATP_BLUR_HOST_SPAWNED=1 bash -lc \
            'cd "$1" || exit 1; shift; exec bash ./scripts/fix_blur_conflict.sh "$@"' \
            bash "$SCRIPT_DIR/.." "${ORIGINAL_ARGS[@]}"
    elif command -v host-spawn >/dev/null 2>&1; then
        exec host-spawn env ATP_BLUR_HOST_SPAWNED=1 bash -lc \
            'cd "$1" || exit 1; shift; exec bash ./scripts/fix_blur_conflict.sh "$@"' \
            bash "$SCRIPT_DIR/.." "${ORIGINAL_ARGS[@]}"
    fi
fi

log() {
    printf '==> %s\n' "$*"
}

warn() {
    printf 'Aviso: %s\n' "$*" >&2
}

if ! command -v kreadconfig6 >/dev/null 2>&1 || ! command -v kwriteconfig6 >/dev/null 2>&1; then
    warn "kreadconfig6/kwriteconfig6 nao encontrados; nada foi alterado."
    exit 0
fi

aero_blur_enabled="$(kreadconfig6 --file kwinrc --group Plugins --key aeroglassblurEnabled --default false)"
if [[ "$aero_blur_enabled" != "true" ]]; then
    log "O Aero Glass Blur nao esta ativo; nenhum conflito para corrigir."
    exit 0
fi

native_blur_enabled="$(kreadconfig6 --file kwinrc --group Plugins --key blurEnabled --default true)"
if [[ "$native_blur_enabled" == "false" ]]; then
    log "O Blur nativo do KWin ja esta desativado."
else
    kwriteconfig6 --file kwinrc --group Plugins --key blurEnabled false
    log "Blur nativo do KWin desativado (ele conflita com o Aero Glass Blur e causa cintilacao)."
fi

reconfigure_kwin() {
    if command -v qdbus6 >/dev/null 2>&1; then
        qdbus6 org.kde.KWin /KWin reconfigure >/dev/null 2>&1 || true
        qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.unloadEffect blur >/dev/null 2>&1 || true
    elif command -v qdbus >/dev/null 2>&1; then
        qdbus org.kde.KWin /KWin reconfigure >/dev/null 2>&1 || true
        qdbus org.kde.KWin /Effects org.kde.kwin.Effects.unloadEffect blur >/dev/null 2>&1 || true
    else
        warn "qdbus/qdbus6 nao encontrados; reinicie a sessao para aplicar a mudanca."
    fi
}

reconfigure_kwin

log "Pronto. Se a janela ainda estiver piscando, saia e entre novamente na sessao do Plasma."
