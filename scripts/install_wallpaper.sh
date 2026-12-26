#!/usr/bin/env bash
# Sourced by install.sh. System files are recorded for uninstall; the optional
# user-supplied image is installed in the user's home, never in the release.

install_wallpaper_system() (
    local manifest path i
    local -a sources=(
        "plasma/look-and-feel/authui7/contents/defaults"
        "plasma/wallpapers/metadata.json"
        "docs/assets/win7-wallpaper.svg"
        "scripts/atp-aero-wallpaper-session"
        "misc/xdg/autostart/x-atp-wallpaper.desktop"
    )
    local -a targets=(
        "/usr/share/plasma/look-and-feel/authui7/contents/defaults"
        "/usr/share/wallpapers/AeroThemePlasmaWallpaper/metadata.json"
        "/usr/share/wallpapers/AeroThemePlasmaWallpaper/contents/images/1920x1080.svg"
        "/usr/bin/atp-aero-wallpaper-session"
        "/etc/xdg/autostart/x-atp-wallpaper.desktop"
    )
    for path in "${sources[@]}"; do
        [[ -r "$CUR_DIR/$path" ]] || die "Arquivo de wallpaper ausente: $path"
    done
    [[ -f /usr/share/plasma/look-and-feel/authui7/metadata.json ]] \
        || die "Instale o AeroThemePlasma antes de usar --wallpaper-only."
    manifest="$(mktemp)"
    trap 'rm -f -- "$manifest"' EXIT
    printf '%s\n' "${targets[@]}" > "$manifest"
    copy_manifest "$manifest" wallpaper_install_manifest.txt
    for i in "${!targets[@]}"; do
        local mode=0644
        [[ "${sources[i]}" != scripts/atp-aero-wallpaper-session ]] || mode=0755
        "$SU_CMD" install -D -m "$mode" -- "$CUR_DIR/${sources[i]}" "${targets[i]}"
    done
)

resolve_wallpaper_source() {
    local requested="${ATP_WALLPAPER:-}"
    local name="windows-7-official-3840x2160-13944.webp"
    local downloads="$HOME/Downloads" pictures="$HOME/Pictures"
    if [[ -z "$requested" ]]; then
        if command -v xdg-user-dir >/dev/null; then
            downloads="$(xdg-user-dir DOWNLOAD || printf '%s' "$downloads")"
            pictures="$(xdg-user-dir PICTURES || printf '%s' "$pictures")"
        fi
        local candidate
        for candidate in "$CUR_DIR/$name" "$downloads/$name" "$pictures/$name"; do
            if [[ -f "$candidate" ]]; then
                requested="$candidate"
                break
            fi
        done
    fi
    if [[ -n "$requested" ]]; then
        [[ -f "$requested" && -r "$requested" ]] || die "Papel de parede nao encontrado: $requested"
        ATP_WALLPAPER="$(realpath -- "$requested")"
        # Reject mislabeled files before installation; do not decode or execute them.
        python3 - "$ATP_WALLPAPER" <<'PY'
import sys
with open(sys.argv[1], 'rb') as file:
    header = file.read(12)
if len(header) != 12 or header[:4] != b'RIFF' or header[8:] != b'WEBP':
    sys.exit('O papel de parede precisa ser uma imagem WebP valida.')
PY
    fi
}

install_wallpaper_user() {
    [[ "${ATP_CI_BUILD:-0}" != 1 ]] || return 0
    local package="${XDG_DATA_HOME:-$HOME/.local/share}/wallpapers/AeroThemePlasmaWallpaper"
    if [[ -n "${ATP_WALLPAPER:-}" ]]; then
        install -D -m 0644 -- "$CUR_DIR/plasma/wallpapers/metadata.json" "$package/metadata.json"
        if [[ ! -f "$package/contents/images/2048x1152.webp" ]] ||
                ! cmp -s -- "$ATP_WALLPAPER" "$package/contents/images/2048x1152.webp"; then
            install -D -m 0644 -- "$ATP_WALLPAPER" "$package/contents/images/2048x1152.webp"
        fi
        log "Papel de parede pessoal instalado para o tema Aero."
    elif [[ -f "$package/contents/images/2048x1152.webp" ]]; then
        log "Papel de parede pessoal Aero preservado."
    else
        log "Usando o papel de parede Aero padrao. Forneca seu WebP com --wallpaper=/caminho/imagem.webp."
    fi
    # An explicit wallpaper-only update requests reapplication, including the same file.
    if [[ "${WALLPAPER_ONLY:-0}" == 1 && -n "${ATP_WALLPAPER:-}" ]]; then
        rm -f -- "${XDG_STATE_HOME:-$HOME/.local/state}/aerothemeplasma/wallpaper-applied"
    fi
    # Apply immediately only in the dedicated Aero session, never in regular KDE.
    if [[ "${PLASMA_DEFAULT_SHELL:-}" == io.gitgud.wackyideas.desktop ]]; then
        bash "$CUR_DIR/scripts/atp-aero-wallpaper-session" || warn "O wallpaper sera tentado novamente no proximo login Aero."
    fi
}
