#!/usr/bin/env bash
# Run only in the disposable Arch Linux CI container, never on the host.
set -Eeuo pipefail
[[ -f /.dockerenv && "$(id -u)" -eq 0 && -d /src && -d /out ]] \
    || { echo "Run in the CI container with /src and /out mounted." >&2; exit 1; }

pacman-key --init
pacman -Syu --noconfirm --needed \
    base-devel sudo git cmake ninja pkgconf python curl unzip binutils patchelf \
    kf6 qt6-base qt6-declarative qt6-tools qt6-shadertools qt6-virtualkeyboard \
    qt6-multimedia qt6-5compat qt6-svg qt6-wayland \
    plasma-wayland-protocols wayland-protocols vulkan-headers libepoxy \
    plasma5support shared-mime-info kvantum sddm sddm-kcm plasma-nm plasma-pa \
    plasma-workspace plasma-desktop kwin kdecoration libplasma libksysguard \
    plasma-activities plasma-activities-stats layer-shell-qt polkit-qt6 \
    polkit-kde-agent libdrm kunitconversion kholidays

[[ "$(pacman -Q plasma-workspace)" == "plasma-workspace 6.8."* ]] \
    || { echo "Arch repositories are outside the supported Plasma 6.8 branch." >&2; exit 1; }

useradd -m -s /bin/bash builder
printf 'builder ALL=(ALL) NOPASSWD: ALL\n' > /etc/sudoers.d/atp-ci
chmod 0440 /etc/sudoers.d/atp-ci
mkdir -p /build/source
# The checkout is read-only; build and replace libraries only inside the container.
tar -C /src --exclude=./dist -cf - . | tar -C /build/source -xf -
chown -R builder:builder /build
cd /build/source
runuser -u builder -- env ATP_CI_BUILD=1 ATP_JOBS=2 \
    bash ./install.sh --build-from-source --skip-deps --yes

# Repair the upstream private plugin dependency before archiving or checking ELF libraries.
bash scripts/fix-prebuilt-rpath.sh /

asset=atp-arch-x86_64
# Capture the final installed files from all CMake manifests, including Gadgets.
cat manifest/*_install_manifest.txt | awk 'NF' | sort -u > /tmp/atp-manifest
[[ -s /tmp/atp-manifest ]]
bash scripts/check-gadget-manifest.sh /tmp/atp-manifest
while IFS= read -r path; do
    [[ "$path" == /* && ( -f "$path" || -L "$path" ) ]] \
        || { echo "Missing or invalid installed file: $path" >&2; exit 1; }
done < /tmp/atp-manifest
sed 's|^/||' /tmp/atp-manifest > /tmp/atp-tar-list
tar -C / --no-recursion --hard-dereference -czf "/out/$asset.tar.gz" -T /tmp/atp-tar-list
python3 scripts/validate_prebuilt.py "/out/$asset.tar.gz" > /tmp/atp-validated
cmp /tmp/atp-manifest /tmp/atp-validated

# Identify runtime package owners from ELF dependencies. Keep the UI/runtime
# packages that are needed for QML or external programs even without ELF links.
cat > /tmp/atp-runtime <<'EOF'
curl
python
shared-mime-info
qt6-virtualkeyboard
qt6-multimedia
qt6-5compat
qt6-svg
qt6-wayland
qt6-declarative
qt6-base
plasma5support
kvantum
sddm
sddm-kcm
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
polkit-kde-agent
kunitconversion
kholidays
EOF
while IFS= read -r path; do
    [[ -f "$path" && ! -L "$path" ]] || continue
    readelf -h "$path" >/dev/null 2>&1 || continue
    output="$(ldd "$path" 2>&1 || true)"
    if grep -qE 'not found|undefined symbol' <<<"$output"; then
        printf 'Unresolved libraries in %s:\n%s\n' "$path" "$output" >&2
        exit 1
    fi
    while IFS= read -r library; do
        pacman -Qoq -- "$library" >> /tmp/atp-runtime 2>/dev/null || true
    done < <(awk '$2=="=>" && $3 ~ /^\// {print $3} $1 ~ /^\// {print $1}' <<<"$output")
done < /tmp/atp-manifest
sort -u /tmp/atp-runtime > "/out/$asset.runtime"
pacman -Q > /tmp/atp-packages
pacman -Qgq kf6 | sort -u > /tmp/atp-kf6
# Exact upstream versions for KDE/Qt and other private ABI-sensitive packages.
while IFS= read -r package; do
    case "$package" in
        qt6-*|kwin|kdecoration|libplasma|libksysguard|plasma-*|plasma5support|layer-shell-qt|polkit-qt6|polkit-kde-agent)
            pacman -Q -- "$package" ;;
        *)
            if grep -Fxq "$package" /tmp/atp-kf6; then
                pacman -Q -- "$package"
            fi ;;
    esac
done < "/out/$asset.runtime" | sort -u > "/out/$asset.abi"
[[ -s "/out/$asset.abi" ]]

# Distribute corresponding upstream source snapshots alongside the binaries.
mkdir -p /tmp/atp-sources
runuser -u builder -- git rev-parse HEAD > /tmp/atp-sources/fork-commit.txt
runuser -u builder -- git archive --format=tar.gz --prefix=Two-Clicks-AeroThemePlasma/ HEAD \
    > /tmp/atp-sources/Two-Clicks-AeroThemePlasma.tar.gz
for repo in repos/*; do
    [[ -d "$repo/.git" ]] || continue
    name="$(basename "$repo")"
    printf '%s %s %s\n' "$name" \
        "$(runuser -u builder -- git -C "$repo" remote get-url origin)" \
        "$(runuser -u builder -- git -C "$repo" rev-parse HEAD)" \
        >> /tmp/atp-sources/upstream-commits.txt
    runuser -u builder -- git -C "$repo" archive --format=tar.gz --prefix="$name/" HEAD \
        > "/tmp/atp-sources/$name.tar.gz"
done
cp /tmp/atp-packages /tmp/atp-sources/build-packages.txt
tar -C /tmp/atp-sources -czf "/out/$asset-sources.tar.gz" .
cd /out
sha256sum "$asset.tar.gz" "$asset.abi" "$asset.runtime" > "$asset.sha256"
