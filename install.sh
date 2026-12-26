#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
CUR_DIR="$SCRIPT_DIR"

# Keep an uninstallable inventory across upgrades and repeated installs.
# shellcheck source=scripts/install_manifest.sh
source "$SCRIPT_DIR/scripts/install_manifest.sh"
# Prevent concurrent runs from sharing build directories or writing manifests at once.
# shellcheck source=scripts/installer_lock.sh
source "$SCRIPT_DIR/scripts/installer_lock.sh"

# AeroThemePlasma's upstream branches follow the Plasma major/minor release.
# Plasma 6.8 is the branch currently published by the AeroShell repositories.
BRANCH_VERSION="${ATP_BRANCH:-Plasma/6.8}"

log() {
    printf '\033[1;34m==>\033[0m %s\n' "$*"
}

warn() {
    printf '\033[1;33mAviso:\033[0m %s\n' "$*" >&2
}

die() {
    printf '\033[1;31mErro:\033[0m %s\n' "$*" >&2
    exit 1
}

on_error() {
    local exit_code=$?
    local line_no=$1
    printf '\n\033[1;31mA instalacao falhou na linha %s (codigo %s).\033[0m\n' "$line_no" "$exit_code" >&2
    printf 'Verifique a mensagem logo acima. Depois corrija o problema e execute este arquivo novamente.\n' >&2
    exit "$exit_code"
}
trap 'on_error $LINENO' ERR

ORIGINAL_ARGS=("$@")
INSTALL_ARGS=()
SKIP_DEPS=0
NO_HOST_SPAWN=0
ASSUME_YES=0
BUILD_FROM_SOURCE=0
REPAIR_LOGIN=0
WINE_ONLY=0
SKIP_WINE=0
WALLPAPER_ONLY=0

for arg in "$@"; do
    case "$arg" in
        --wallpaper-only)
            WALLPAPER_ONLY=1
            ;;
        --wallpaper=*)
            ATP_WALLPAPER="${arg#*=}"
            ;;
        --wine-only)
            WINE_ONLY=1
            ;;
        --skip-wine)
            SKIP_WINE=1
            ;;
        --repair-login)
            REPAIR_LOGIN=1
            ;;
        --build-from-source)
            BUILD_FROM_SOURCE=1
            ;;
        --help|-h)
            printf '%s\n' 'Uso: bash install.sh [--yes] [--skip-deps] [--build-from-source] [--repair-login] [--wine-only|--skip-wine] [--wallpaper-only] [--wallpaper=arquivo.webp]' \
                'Por padrao, instala os binarios publicados (Arch/CachyOS x86_64).' \
                '--build-from-source: compila localmente, somente se solicitado.' \
                '--wallpaper-only: atualiza apenas o wallpaper do Aero ja instalado.' \
                '--wallpaper=arquivo.webp: usa a imagem local escolhida pelo usuario.' \
                '--wine-only: aplica a aparencia somente no prefixo Wine atual (WINEPREFIX ou ~/.wine).' \
                '--skip-wine: pula a integracao opcional com Wine.' \
                '--repair-login: corrige a tela de bloqueio e ativa o tema SDDM ja instalado, sem recompilar.'
            exit 0
            ;;
        --skip-deps)
            SKIP_DEPS=1
            ;;
        --no-host-spawn)
            NO_HOST_SPAWN=1
            ;;
        --yes|-y)
            ASSUME_YES=1
            ;;
        *)
            INSTALL_ARGS+=("$arg")
            ;;
    esac
done

if [[ -f /.flatpak-info && -z "${ATP_HOST_SPAWNED:-}" && "$NO_HOST_SPAWN" -eq 0 ]]; then
    if command -v flatpak-spawn >/dev/null 2>&1; then
        log "Detectei que voce esta dentro de um sandbox Flatpak; reexecutando no sistema host."
        # shellcheck disable=SC2016 # The command is evaluated by bash on the host.
        exec flatpak-spawn --host env ATP_HOST_SPAWNED=1 bash -lc \
            'cd "$1" || exit 1; shift; exec bash ./install.sh "$@"' \
            bash "$CUR_DIR" "${ORIGINAL_ARGS[@]}"
    elif command -v host-spawn >/dev/null 2>&1; then
        log "Detectei que voce esta dentro de um sandbox Flatpak; reexecutando no sistema host."
        # shellcheck disable=SC2016 # The command is evaluated by bash on the host.
        exec host-spawn env ATP_HOST_SPAWNED=1 bash -lc \
            'cd "$1" || exit 1; shift; exec bash ./install.sh "$@"' \
            bash "$CUR_DIR" "${ORIGINAL_ARGS[@]}"
    else
        die "Este terminal esta em Flatpak e nao encontrei flatpak-spawn/host-spawn para entrar no host."
    fi
fi

if [[ "$(id -u)" -eq 0 ]]; then
    die "Nao execute este script como root. Rode como usuario normal; ele pedira sudo/doas quando precisar."
fi

if [[ "$WINE_ONLY" -eq 1 ]]; then
    [[ "$SKIP_WINE" -eq 0 && "$REPAIR_LOGIN" -eq 0 && "$BUILD_FROM_SOURCE" -eq 0 && "$WALLPAPER_ONLY" -eq 0 ]] || die "Use --wine-only separadamente de outras operacoes."
    exec python3 "$SCRIPT_DIR/scripts/wine_aero.py"
fi

apply_wine_appearance() {
    if [[ "$SKIP_WINE" -eq 0 && "${ATP_CI_BUILD:-0}" != 1 ]]; then
        python3 "$SCRIPT_DIR/scripts/wine_aero.py" --optional \
            || warn "Ajuste Wine incompleto. Confira a mensagem acima e execute bash install.sh --wine-only."
    fi
}

SU_CMD=sudo
if ! command -v "$SU_CMD" >/dev/null 2>&1; then
    SU_CMD=doas
    if ! command -v "$SU_CMD" >/dev/null 2>&1; then
        die "Nao encontrei sudo nem doas no sistema."
    fi
fi

LOCK_DIR=/tmp
if [[ -n "${XDG_RUNTIME_DIR:-}" && -d "$XDG_RUNTIME_DIR" && -w "$XDG_RUNTIME_DIR" ]]; then
    LOCK_DIR="$XDG_RUNTIME_DIR"
fi
LOCK_FILE="$LOCK_DIR/aerothemeplasma-install-${UID}.lock"
acquire_installer_lock "$LOCK_FILE" || die "Ja existe outra instalacao do AeroThemePlasma em execucao para este usuario."
log "Bloqueio de instalacao adquirido."

has_arg() {
    local wanted=$1
    local arg
    for arg in "${INSTALL_ARGS[@]}"; do
        [[ "$arg" == "$wanted" ]] && return 0
    done
    return 1
}

source_os_release() {
    if [[ -r /etc/os-release ]]; then
        # shellcheck disable=SC1091
        . /etc/os-release
    fi
}

detect_pkg_manager() {
    if command -v pacman >/dev/null 2>&1; then
        echo pacman
    elif command -v dnf >/dev/null 2>&1; then
        echo dnf
    elif command -v zypper >/dev/null 2>&1; then
        echo zypper
    elif command -v apt-get >/dev/null 2>&1; then
        echo apt
    else
        echo none
    fi
}

install_arch_deps() {
    local packages=(
        git
        cmake
        extra-cmake-modules
        ninja
        curl
        unzip
        qt6-virtualkeyboard
        qt6-multimedia
        qt6-5compat
        qt6-svg
        qt6-wayland
        plasma-wayland-protocols
        wayland-protocols
        vulkan-headers
        libepoxy
        plasma5support
        shared-mime-info
        kvantum
        sddm
        sddm-kcm
        base-devel
        plasma-nm
        plasma-pa
        plasma-workspace
        plasma-desktop
        kwin
        kdecoration
        libplasma
        libksysguard
        plasma-activities
        plasma-activities-stats
        layer-shell-qt
        polkit-qt6
        kunitconversion
        kholidays
    )

    local missing
    missing="$(pacman -T "${packages[@]}" || true)"
    if [[ -z "$missing" ]]; then
        log "Dependencias do CachyOS/Arch ja estao instaladas."
        return
    fi

    log "Instalando dependencias do CachyOS/Arch com pacman."
    printf '%s\n' "$missing"
    local pacman_flags=(-S --needed)
    if [[ "$ASSUME_YES" -eq 1 ]]; then
        pacman_flags+=(--noconfirm)
    fi
    "$SU_CMD" pacman "${pacman_flags[@]}" "${packages[@]}"
}

install_dependencies() {
    [[ "$SKIP_DEPS" -eq 1 ]] && {
        warn "Pulando instalacao de dependencias por causa de --skip-deps."
        return
    }

    source_os_release
    local manager
    manager="$(detect_pkg_manager)"

    case "$manager" in
        pacman)
            install_arch_deps
            ;;
        dnf|zypper|apt)
            warn "Detectei '$manager'. Para esta distro, instale as dependencias listadas no INSTALL.md e rode novamente."
            ;;
        none)
            warn "Nao encontrei gerenciador de pacotes conhecido. Instale as dependencias do INSTALL.md e rode novamente."
            ;;
    esac
}

set_install_dirs() {
    if command -v dnf >/dev/null 2>&1; then
        LIBEXEC_DIR="${LIBEXEC_DIR:-libexec}"
        UAC_LIBEXEC_DIR="${UAC_LIBEXEC_DIR:-libexec/kf6}"
    else
        LIBEXEC_DIR="${LIBEXEC_DIR:-lib}"
        UAC_LIBEXEC_DIR="${UAC_LIBEXEC_DIR:-lib}"
    fi

    export LIBEXEC_DIR UAC_LIBEXEC_DIR
}

ensure_command() {
    command -v "$1" >/dev/null 2>&1 || die "Comando obrigatorio nao encontrado: $1"
}

ensure_tools() {
    ensure_command git
    ensure_command cmake
    ensure_command python3
    ensure_command update-mime-database
}

clone_or_update() {
    local url=$1
    local dir=$2
    local branch=${3:-$BRANCH_VERSION}

    if [[ -d "$dir/.git" ]]; then
        log "Atualizando $dir ($branch)"
        git -C "$dir" fetch --prune origin
        if git -C "$dir" show-ref --verify --quiet "refs/remotes/origin/$branch"; then
            git -C "$dir" checkout "$branch"
            git -C "$dir" pull --ff-only origin "$branch"
        else
            git -C "$dir" checkout "$branch" 2>/dev/null \
                || die "O branch '$branch' nao existe em $url."
        fi
    elif [[ -e "$dir" ]]; then
        die "A pasta $dir ja existe, mas nao e um repositorio git. Renomeie/remova essa pasta e rode de novo."
    else
        log "Clonando $dir ($branch)"
        git clone --branch "$branch" "$url" "$dir"
    fi
}

build_install_cmake() {
    local source_dir=$1
    local build_dir=$2
    shift 2

    local jobs="${ATP_JOBS:-}"
    if [[ -z "$jobs" ]]; then
        # 28 threads / 14 physical cores + 15 GB of RAM: one job per physical
        # core is the practical ceiling here; more than that starts swapping.
        # Override with ATP_JOBS if your machine has more RAM/cores.
        jobs=$(( $(nproc) < 14 ? $(nproc) : 14 ))
    fi

    local generator=()
    if [[ -z "${CMAKE_GENERATOR:-}" && ! -f "$build_dir/CMakeCache.txt" ]] \
        && command -v ninja >/dev/null 2>&1; then
        generator=(-G Ninja)
    fi

    log "Configurando $source_dir ($build_dir)"
    cmake -DCMAKE_INSTALL_PREFIX=/usr -DCMAKE_BUILD_TYPE=RelWithDebInfo \
        "${generator[@]}" "$@" -B "$build_dir" "$source_dir"
    log "Compilando $source_dir (jobs=$jobs)"
    cmake --build "$build_dir" --parallel "$jobs"
    log "Instalando $source_dir"
    "$SU_CMD" cmake --install "$build_dir"
}

copy_manifest() {
    local manifest_source=$1
    local manifest_target=$2
    local manifest_destination="$CUR_DIR/manifest/$manifest_target"

    if ! record_install_manifest "$manifest_source" "$manifest_destination"; then
        die "O componente ja pode ter instalado arquivos, mas seu manifesto nao foi registrado. Nao apague os diretorios de build; eles contem o manifesto original para recuperacao: $manifest_source"
    fi

    log "Manifest acumulado: $manifest_target"
}

repair_login() {
    "$SU_CMD" python3 "$SCRIPT_DIR/scripts/repair_login.py"
}

# shellcheck source=scripts/install_wallpaper.sh
source "$CUR_DIR/scripts/install_wallpaper.sh"

if [[ "$WALLPAPER_ONLY" -eq 1 ]]; then
    [[ "$REPAIR_LOGIN" -eq 0 && "$BUILD_FROM_SOURCE" -eq 0 ]] || die "Use --wallpaper-only separadamente."
    resolve_wallpaper_source
    install_wallpaper_system
    install_wallpaper_user
    exit 0
fi

if [[ "$REPAIR_LOGIN" -eq 1 ]]; then
    repair_login
    exit 0
fi

if [[ "${ATP_CI_BUILD:-0}" != 1 ]]; then
    resolve_wallpaper_source
fi

if [[ "$BUILD_FROM_SOURCE" -eq 0 ]]; then
    # shellcheck source=scripts/prebuilt.sh
    source "$SCRIPT_DIR/scripts/prebuilt.sh"
    install_prebuilt
    install_wallpaper_system
    install_wallpaper_user
    apply_wine_appearance
    repair_login || warn "Tema de login nao ativado. Confira o erro acima e execute bash install.sh --repair-login."
    exit 0
fi

install_dependencies
set_install_dirs
ensure_tools

if has_arg --skip-x11; then
    warn "O branch $BRANCH_VERSION do AeroThemePlasma tem apenas componentes Wayland; --skip-x11 sera ignorado."
fi

mkdir -p "$CUR_DIR/repos" "$CUR_DIR/manifest"
[[ -d "$CUR_DIR/manifest" && -w "$CUR_DIR/manifest" && ! -L "$CUR_DIR/manifest" ]] || die "O diretorio manifest/ precisa ser gravavel e nao pode ser link simbolico."
cd "$CUR_DIR/repos"

clone_or_update https://gitgud.io/aeroshell/libplasma.git libplasma
build_install_cmake "$CUR_DIR/repos/libplasma" "$CUR_DIR/repos/libplasma/build"
copy_manifest "$CUR_DIR/repos/libplasma/build/install_manifest.txt" libplasma_install_manifest.txt

clone_or_update https://gitgud.io/aeroshell/uac-polkit-agent.git uac-polkit-agent
build_install_cmake "$CUR_DIR/repos/uac-polkit-agent" "$CUR_DIR/repos/uac-polkit-agent/build" \
    "-DCMAKE_INSTALL_LIBEXECDIR=$UAC_LIBEXEC_DIR"
copy_manifest "$CUR_DIR/repos/uac-polkit-agent/build/install_manifest.txt" uac-polkit-agent_install_manifest.txt

clone_or_update https://gitgud.io/aeroshell/smod.git smod
# Keep upstream checkout clean: restore the original source even if the build fails.
(
    smod_source="$CUR_DIR/repos/smod/kdecoration/smoddecoration.cpp"
    git -C "$CUR_DIR/repos/smod" diff --quiet HEAD -- kdecoration/smoddecoration.cpp || die "SMOD caption source has local edits; refusing to overwrite."
    smod_original="$(mktemp)"
    cp -p -- "$smod_source" "$smod_original"
    trap 'cp -p -- "$smod_original" "$smod_source"; rm -f -- "$smod_original"' EXIT
    python3 "$CUR_DIR/scripts/patch-smod-caption.py" "$smod_source"
    build_install_cmake "$CUR_DIR/repos/smod" "$CUR_DIR/repos/smod/build"
)
copy_manifest "$CUR_DIR/repos/smod/build/install_manifest.txt" smod_install_manifest.txt

clone_or_update https://gitgud.io/aeroshell/aeroshell-workspace.git aeroshell-workspace
build_install_cmake "$CUR_DIR/repos/aeroshell-workspace" "$CUR_DIR/repos/aeroshell-workspace/build"
"$SU_CMD" mkdir -p /usr/share/mime/packages
"$SU_CMD" update-mime-database /usr/share/mime
copy_manifest "$CUR_DIR/repos/aeroshell-workspace/build/install_manifest.txt" aeroshell-workspace_install_manifest.txt

clone_or_update https://gitgud.io/aeroshell/aeroshell-kwin-components.git aeroshell-kwin-components
build_install_cmake "$CUR_DIR/repos/aeroshell-kwin-components" "$CUR_DIR/repos/aeroshell-kwin-components/build" \
    -DKWIN_BUILD_WAYLAND=ON
copy_manifest "$CUR_DIR/repos/aeroshell-kwin-components/build/install_manifest.txt" aeroshell-kwin-components_install_manifest.txt

# The native KWin blur and the Aero Glass Blur effect both try to blur the
# decoration. Keeping both enabled makes translucent titlebars flicker.
if [[ "${ATP_CI_BUILD:-0}" != 1 && -x "$CUR_DIR/scripts/fix_blur_conflict.sh" ]]; then
    "$CUR_DIR/scripts/fix_blur_conflict.sh" || warn "Nao foi possivel ajustar o conflito entre os efeitos de blur."
fi

clone_or_update https://gitgud.io/aeroshell/aeroshell-sddm-kcm.git aeroshell-sddm-kcm master
build_install_cmake "$CUR_DIR/repos/aeroshell-sddm-kcm" "$CUR_DIR/repos/aeroshell-sddm-kcm/build"
copy_manifest "$CUR_DIR/repos/aeroshell-sddm-kcm/build/install_manifest.txt" aeroshell-sddm-kcm_install_manifest.txt

clone_or_update https://gitgud.io/aeroshell/atp/aerothemeplasma-icons.git aerothemeplasma-icons master
build_install_cmake "$CUR_DIR/repos/aerothemeplasma-icons" "$CUR_DIR/repos/aerothemeplasma-icons/build"
copy_manifest "$CUR_DIR/repos/aerothemeplasma-icons/build/install_manifest.txt" icons_install_manifest.txt

clone_or_update https://gitgud.io/aeroshell/atp/aerothemeplasma-sounds.git aerothemeplasma-sounds master
build_install_cmake "$CUR_DIR/repos/aerothemeplasma-sounds" "$CUR_DIR/repos/aerothemeplasma-sounds/build"
copy_manifest "$CUR_DIR/repos/aerothemeplasma-sounds/build/install_manifest.txt" sounds_install_manifest.txt

# AeroShell Gadgets: catpswin56 and upstream contributors (AGPL-3.0).
# The upstream uses master, not the Plasma/6.8 branch; use a reviewed revision.
clone_or_update https://github.com/aeroshell-desktop/aeroshell-gadgets.git aeroshell-gadgets master
git -C "$CUR_DIR/repos/aeroshell-gadgets" checkout --detach b2e999165eb92c9fdd7f712e368531a205af1b70
build_install_cmake "$CUR_DIR/repos/aeroshell-gadgets" "$CUR_DIR/repos/aeroshell-gadgets/build"
copy_manifest "$CUR_DIR/repos/aeroshell-gadgets/build/install_manifest.txt" aeroshell-gadgets_install_manifest.txt
bash "$CUR_DIR/scripts/check-gadget-manifest.sh" "$CUR_DIR/repos/aeroshell-gadgets/build/install_manifest.txt"

build_install_cmake "$CUR_DIR" "$CUR_DIR/build" "-DCMAKE_INSTALL_LIBEXECDIR=$LIBEXEC_DIR"
copy_manifest "$CUR_DIR/build/install_manifest.txt" aerothemeplasma_install_manifest.txt

if [[ "${ATP_CI_BUILD:-0}" != 1 ]]; then
    install_wallpaper_user
    apply_wine_appearance
    repair_login || warn "Tema de login nao ativado. Confira o erro acima e execute bash install.sh --repair-login."
fi

log "Instalacao concluida. Gadgets: catpswin56 e colaboradores AeroShell (AGPL-3.0)."
printf 'Reinicie a sessao do Plasma (ou entre na sessao AeroThemePlasma no SDDM) para carregar todos os componentes.\n'
