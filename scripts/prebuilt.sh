#!/usr/bin/env bash
# Sourced by install.sh after the user/privilege and concurrency checks.

install_prebuilt() (
    local package missing_count=0
    local -a missing=()
    local asset=atp-arch-x86_64
    local release=https://github.com/VitorMartinsAlves/Two-Clicks-AeroThemePlasma/releases/latest/download
    local temp

    command -v pacman >/dev/null && [[ "$(uname -m)" == x86_64 ]] \
        || die "Binarios disponiveis apenas para Arch/CachyOS x86_64. Para compilar: bash install.sh --build-from-source."
    source_os_release
    case " ${ID:-} ${ID_LIKE:-} " in
        *" arch "*|*" cachyos "*) ;;
        *) die "Distribuicao fora do suporte binario. Use --build-from-source explicitamente." ;;
    esac
    if [[ -n "${ATP_BRANCH:-}${LIBEXEC_DIR:-}${UAC_LIBEXEC_DIR:-}" ]]; then
        die "ATP_BRANCH, LIBEXEC_DIR e UAC_LIBEXEC_DIR personalizados exigem --build-from-source."
    fi
    for package in curl sha256sum tar python3 ldd od tr; do
        ensure_command "$package"
    done

    temp="$(mktemp -d)"
    trap 'rm -rf -- "$temp"' EXIT
    cd "$temp"
    log "Baixando pacote pre-compilado (sem CMake, Ninja ou compiladores)."
    for package in "$asset.tar.gz" "$asset.abi" "$asset.runtime" "$asset.sha256"; do
        curl --fail --silent --show-error --location --retry 3 \
            --proto '=https' --proto-redir '=https' \
            "$release/$package" -o "$package" \
            || die "Release binaria indisponivel. Confira https://github.com/VitorMartinsAlves/Two-Clicks-AeroThemePlasma/actions/workflows/prebuilt.yml e GitHub Releases; nenhuma compilacao sera iniciada."
    done
    sha256sum --check --strict "$asset.sha256" || die "Falha na verificacao SHA-256."
    [[ -s "$asset.abi" && -s "$asset.runtime" ]] || die "Metadados binarios vazios."
    # Reject stale releases that predate the Gadgets integration before modifying the host.
    python3 "$SCRIPT_DIR/scripts/validate_prebuilt.py" "$asset.tar.gz" > install_manifest.txt
    bash "$SCRIPT_DIR/scripts/check-gadget-manifest.sh" install_manifest.txt || die "Release ainda nao inclui os seis Gadgets. Confira os builds recentes no GitHub."

    # Ignore only the Arch packaging revision (pkgrel), not the upstream
    # version or epoch. CachyOS can rebuild identical upstream versions.
    check_abi() {
        local name version installed
        while read -r name version; do
            [[ "$name" =~ ^[a-zA-Z0-9@._+-]+$ && -n "$version" ]] \
                || die "Metadados ABI invalidos."
            if installed="$(pacman -Q -- "$name" 2>/dev/null)"; then
                installed="${installed#* }"
                [[ "${installed%-*}" == "${version%-*}" ]] \
                    || die "ABI incompativel: $name instalado=$installed, pacote=$version. Atualize o sistema inteiro ou aguarde uma release compativel; sem build automatico."
            elif [[ "$1" == final ]]; then
                die "Dependencia ABI ausente: $name"
            fi
        done < "$asset.abi"
    }
    check_abi initial

    while IFS= read -r package; do
        [[ "$package" =~ ^[a-zA-Z0-9@._+-]+$ ]] || die "Lista de dependencias invalida."
        if ! pacman -Q -- "$package" >/dev/null 2>&1; then
            missing+=("$package")
            missing_count=$((missing_count + 1))
        fi
    done < "$asset.runtime"
    if (( missing_count > 0 )); then
        [[ "$SKIP_DEPS" -eq 0 ]] || die "Dependencias ausentes com --skip-deps: ${missing[*]}"
        local -a flags=(-S --needed)
        [[ "$ASSUME_YES" -eq 0 ]] || flags+=(--noconfirm)
        "$SU_CMD" pacman "${flags[@]}" "${missing[@]}"
    fi
    check_abi final
    ensure_command update-mime-database

    # Validate every path before extracting, and check all dynamic libraries
    # in a private staging directory before writing anything to /usr.
    mkdir staged
    tar -xzf "$asset.tar.gz" -C staged --no-same-owner --no-same-permissions
    local path output
    while IFS= read -r path; do
        [[ -f "staged$path" && ! -L "staged$path" ]] || continue
        if [[ "$(od -An -tx1 -N4 "staged$path" | tr -d ' \n')" == 7f454c46 ]]; then
            output="$(LD_LIBRARY_PATH="$temp/staged/usr/lib" ldd "staged$path" 2>&1 || true)"
            if grep -qE 'not found|undefined symbol' <<<"$output"; then
                printf '%s\n' "$output" >&2
                die "Biblioteca incompativel em $path. Nenhum arquivo do tema foi instalado."
            fi
        fi
    done < install_manifest.txt

    log "Instalando os binarios verificados."
    # Record paths before writing so an interrupted installation remains
    # discoverable by uninstall.sh. Existing distro-owned files are preserved
    # by uninstall.sh and must be restored by pacman as documented.
    merge_install_manifest "$temp/install_manifest.txt" "$CUR_DIR/manifest/prebuilt_install_manifest.txt"
    "$SU_CMD" tar -xzf "$asset.tar.gz" -C / --no-same-owner --no-overwrite-dir
    "$SU_CMD" mkdir -p /usr/share/mime/packages
    "$SU_CMD" update-mime-database /usr/share/mime
    if [[ -x "$CUR_DIR/scripts/fix_blur_conflict.sh" ]]; then
        "$CUR_DIR/scripts/fix_blur_conflict.sh" || warn "Nao foi possivel ajustar o conflito de blur."
    fi
    log "Instalacao binaria concluida. Nenhum componente foi compilado localmente."
    log "Gadgets: catpswin56 e colaboradores AeroShell (AGPL-3.0)."
    printf '%s\n' 'Reinicie a sessao do Plasma para carregar todos os componentes.'
)
