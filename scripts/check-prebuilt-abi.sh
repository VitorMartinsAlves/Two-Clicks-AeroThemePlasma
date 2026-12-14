#!/usr/bin/env bash
# Compare complete upstream versions, ignoring only Arch's package revision.
# Never waive the ABI check based on a package's name.
check_prebuilt_abi() {
    local manifest="$1" phase="$2" name version installed extra
    local failed=0 count=0
    [[ -s "$manifest" ]] || return 1
    [[ "$phase" == initial || "$phase" == final ]] || return 1
    while read -r name version extra || [[ -n "$name" ]]; do
        if [[ ! "$name" =~ ^[a-zA-Z0-9@._+-]+$ || ! "$version" =~ ^[a-zA-Z0-9._:+~-]+$ || -n "$extra" ]]; then
            printf 'Metadados ABI invalidos: %s\n' "$name" >&2
            return 1
        fi
        count=$((count + 1))
        if installed="$(pacman -Q -- "$name" 2>/dev/null)"; then
            installed="${installed#* }"
            if [[ "${installed%-*}" != "${version%-*}" ]]; then
                printf 'ABI incompativel: %s instalado=%s, pacote=%s\n' "$name" "$installed" "$version" >&2
                failed=1
            fi
        elif [[ "$phase" == final ]]; then
            printf 'Dependencia ABI ausente: %s\n' "$name" >&2
            failed=1
        fi
    done < "$manifest"
    (( count > 0 && failed == 0 ))
}
