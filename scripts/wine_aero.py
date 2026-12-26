#!/usr/bin/env python3
"""Apply a reversible, per-prefix Wine appearance without replacing Wine itself."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys

THEME = r"HKCU\Software\Microsoft\Windows\CurrentVersion\ThemeManager"
METRICS = r"HKCU\Control Panel\Desktop\WindowMetrics"
SUBSTITUTES = r"HKLM\Software\Microsoft\Windows NT\CurrentVersion\FontSubstitutes"
FONTS = r"HKLM\Software\Microsoft\Windows NT\CurrentVersion\Fonts"
COLORS = r"HKCU\Control Panel\Colors"
METRIC_NAMES = ("CaptionFont", "IconFont", "MenuFont", "MessageFont", "SmCaptionFont", "StatusFont")
SEGOE_FILES = {
    "segoeui.ttf": "Segoe UI", "segoeuib.ttf": "Segoe UI Bold",
    "segoeuii.ttf": "Segoe UI Italic", "segoeuiz.ttf": "Segoe UI Bold Italic",
    "segoeuil.ttf": "Segoe UI Light", "seguisb.ttf": "Segoe UI Semibold",
    "seguisym.ttf": "Segoe UI Symbol",
}
# A light, blue-gray palette for classic Win32 controls; themed controls may ignore it.
PALETTE = {
    "ButtonFace": "235 241 246", "ButtonText": "22 35 48",
    "Window": "255 255 255", "WindowText": "22 35 48",
    "Menu": "246 249 251", "MenuText": "22 35 48",
    "Hilight": "47 111 161", "HilightText": "255 255 255",
    "ActiveTitle": "111 166 200", "InactiveTitle": "183 199 212",
}

def logfont(face):
    name = face.encode("utf-16le") + b"\0\0"
    if len(name) > 64:
        raise ValueError("Nome da fonte excede 31 unidades UTF-16.")
    return (struct.pack("<5i8B", -12, 0, 0, 0, 400, 0, 0, 0, 1, 0, 0, 5, 0)
            + name.ljust(64, b"\0")).hex()

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

class Wine:
    def __init__(self, prefix, binary):
        self.env = dict(os.environ, WINEPREFIX=str(prefix), WINEDEBUG="-all")
        self.binary = binary

    def run(self, *args, check=True):
        result = subprocess.run([self.binary, "reg", *args], env=self.env,
                                text=True, errors="replace", capture_output=True, timeout=60)
        if check and result.returncode:
            raise RuntimeError(f"wine reg {args[0]} falhou: {result.stderr.strip() or result.stdout.strip()}")
        return result

    def get(self, key, name):
        result = self.run("query", key, "/v", name, check=False)
        if result.returncode:
            # Distinguish an unavailable runner from a missing registry value.
            self.run("query", key.split("\\", 1)[0])
            return None
        for line in result.stdout.splitlines():
            match = re.match(r"^\s*" + re.escape(name) + r"\s+(REG_\w+)\s*(.*?)\s*$", line, re.I)
            if match:
                typ, data = match.groups()
                if typ not in ("REG_SZ", "REG_BINARY", "REG_EXPAND_SZ", "REG_DWORD"):
                    raise RuntimeError(f"Tipo de registro nao suportado: {typ}")
                return [typ, data.lower() if typ == "REG_BINARY" else data]
        raise RuntimeError(f"Nao foi possivel interpretar o valor {name}.")

    def set(self, key, name, value):
        if value is None:
            if self.get(key, name) is not None:
                self.run("delete", key, "/v", name, "/f")
        else:
            self.run("add", key, "/v", name, "/t", value[0], "/d", value[1], "/f")
        if self.get(key, name) != value:
            raise RuntimeError(f"Falha na verificacao de {name}.")

def save(path, state):
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(path)

def font_available(face):
    if not shutil.which("fc-match"):
        return False
    result = subprocess.run(["fc-match", "-f", "%{family}", face],
                            text=True, capture_output=True, timeout=10)
    return result.returncode == 0 and face.casefold() in {
        fam.strip().casefold() for fam in result.stdout.split(",")}

def safe_target(prefix, file):
    # Never overwrite files reached through a symlink that escapes the prefix.
    if not file.resolve().is_relative_to(prefix) or file.is_symlink():
        raise RuntimeError(f"Caminho fora do prefixo ou link simbolico: {file}")

def apply(args, prefix, wine, state, snapshot):
    windows = prefix / "drive_c/windows"
    themes = windows / "resources/themes"
    changes = []
    copies = []
    def add(key, name, data, typ="REG_SZ"):
        changes.append((key, name, [typ, data]))

    # Prefer an explicitly supplied compatible theme, then the user's existing
    # VistaVG installation, then Wine's own bundled visual style.
    custom = args.theme or os.environ.get("ATP_WINE_THEME")
    if custom:
        source = Path(custom).expanduser().resolve(strict=True)
        if source.suffix.lower() != ".msstyles" or not source.is_file():
            raise ValueError("Forneca um arquivo .msstyles compativel com o Wine.")
        theme = themes / "ATP-user" / "custom.msstyles"
        copies.append((source, theme))
    else:
        theme = next((p for p in [
            themes / "VistaVG Ultimate/VistaVG Ultimate.msstyles",
            themes / "aero/aero.msstyles",
            themes / "light/light.msstyles",
        ] if p.is_file()), None)
    if theme:
        add(THEME, "ThemeActive", "1")
        add(THEME, "DllName", "C:\\windows\\" + str(theme.relative_to(windows)).replace("/", "\\"))
        add(THEME, "ColorName", args.color_name)
        add(THEME, "SizeName", args.size_name)
        print(f"Estilo Wine: {theme.name}")
    else:
        print("Nenhum .msstyles encontrado; aplicando apenas cores e fontes.")

    font_dir = args.font_dir or os.environ.get("ATP_WINE_FONT_DIR")
    if font_dir:
        font_dir = Path(font_dir).expanduser().resolve(strict=True)
        if not font_dir.is_dir() or not (font_dir / "segoeui.ttf").is_file():
            raise ValueError("O diretorio de fontes precisa conter segoeui.ttf.")
        for filename, name in SEGOE_FILES.items():
            source = font_dir / filename
            if source.is_file():
                copies.append((source, windows / "Fonts" / filename))
                add(FONTS, name + " (TrueType)", "C:\\windows\\Fonts\\" + filename)
    # Register existing, locally installed Segoe files too, without downloading them.
    fonts_dir = windows / "Fonts"
    for filename, name in SEGOE_FILES.items():
        if (fonts_dir / filename).is_file() and not any(c[1] == name + " (TrueType)" for c in changes):
            add(FONTS, name + " (TrueType)", "C:\\windows\\Fonts\\" + filename)
    face = args.font_family or (
        "Segoe UI" if font_dir or (fonts_dir / "segoeui.ttf").is_file() or font_available("Segoe UI")
        else next((f for f in ("Noto Sans", "Liberation Sans", "DejaVu Sans") if font_available(f)), None)
    )
    if face:
        for name in METRIC_NAMES:
            add(METRICS, name, logfont(face), "REG_BINARY")
        for name in ("MS Shell Dlg", "MS Shell Dlg 2"):
            add(SUBSTITUTES, name, face)
        print(f"Fonte Wine: {face}, 9 pt a 96 DPI")
    else:
        print("Nenhuma fonte de interface detectada; mantendo fonte atual.")
    for name, value in PALETTE.items():
        add(COLORS, name, value)

    # Preflight all file destinations before touching the registry.
    for source, target in copies:
        safe_target(prefix, target)
        if target.exists() and (not target.is_file() or sha(source) != sha(target)):
            raise RuntimeError(f"Arquivo existente diferente; preservado: {target}")
    for source, target in copies:
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            state["files"][str(target)] = sha(source)
            save(snapshot, state)
            with target.open("xb") as output, source.open("rb") as input_file:
                shutil.copyfileobj(input_file, output)

    for key, name, desired in changes:
        current = wine.get(key, name)
        record = next((r for r in state["values"] if (r["key"], r["name"]) == (key, name)), None)
        if record and current not in (record["before"], record["after"]):
            print(f"Aviso: alteracao posterior preservada: {name}", file=sys.stderr)
            continue
        if current == desired:
            continue
        if record:
            record["after"] = desired
        else:
            state["values"].append(dict(key=key, name=name, before=current, after=desired))
        save(snapshot, state)
        wine.set(key, name, desired)
    print("Aparencia Wine aplicada. Feche e reabra os aplicativos para ver as mudancas.")

def restore(prefix, wine, state, snapshot):
    conflict = False
    for record in list(reversed(state["values"])):
        key, name = record["key"], record["name"]
        current = wine.get(key, name)
        if current == record["after"]:
            wine.set(key, name, record["before"])
        elif current != record["before"]:
            print(f"Aviso: alteracao posterior preservada: {name}", file=sys.stderr)
            conflict = True
            continue
        state["values"].remove(record)
        save(snapshot, state)
    if not conflict:
        for filename, digest in list(state["files"].items()):
            path = Path(filename)
            safe_target(prefix, path)
            if path.exists():
                if not path.is_file() or sha(path) != digest:
                    print(f"Aviso: arquivo modificado preservado: {path}", file=sys.stderr)
                    conflict = True
                    continue
                path.unlink()
            del state["files"][filename]
            save(snapshot, state)
    if not conflict:
        snapshot.unlink(missing_ok=True)
        print("Aparencia anterior restaurada. Reabra os aplicativos Wine.")
    else:
        print(f"Restauracao parcial; snapshot preservado: {snapshot}", file=sys.stderr)
    return int(conflict)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prefix", default=os.environ.get("WINEPREFIX") or str(Path.home() / ".wine"))
    parser.add_argument("--wine-binary", default=os.environ.get("ATP_WINE_BIN", "wine"))
    parser.add_argument("--theme", help="Arquivo .msstyles local e compativel, obtido legalmente")
    parser.add_argument("--font-dir", help="Diretorio local com fontes Segoe UI licenciadas")
    parser.add_argument("--font-family", help="Nome de uma fonte ja instalada")
    parser.add_argument("--color-name", default="NormalColor")
    parser.add_argument("--size-name", default="NormalSize")
    parser.add_argument("--restore", action="store_true")
    parser.add_argument("--optional", action="store_true", help="Ignorar Wine/prefixo ausente")
    args = parser.parse_args()
    prefix = Path(args.prefix).expanduser().resolve()
    if os.geteuid() == 0:
        parser.error("Execute como usuario normal, nao como root.")
    if not (prefix / "user.reg").is_file() or not (prefix / "drive_c/windows").is_dir():
        print(f"Prefixo Wine nao inicializado: {prefix}")
        return 0 if args.optional else 1
    if not shutil.which(args.wine_binary):
        print(f"Wine nao encontrado: {args.wine_binary}")
        return 0 if args.optional else 1
    os.umask(0o077)
    root = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state") / "aerothemeplasma/wine"
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    token = hashlib.sha256(os.fsencode(prefix)).hexdigest()
    snapshot = root / (token + ".json")
    with (root / (token + ".lock")).open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        state = json.loads(snapshot.read_text()) if snapshot.exists() else {
            "prefix": str(prefix), "values": [], "files": {}}
        if state["prefix"] != str(prefix):
            raise RuntimeError("Snapshot pertence a outro prefixo.")
        wine = Wine(prefix, args.wine_binary)
        if args.restore:
            if not snapshot.exists():
                print("Nenhuma alteracao Wine registrada neste prefixo.")
                return 0
            return restore(prefix, wine, state, snapshot)
        try:
            apply(args, prefix, wine, state, snapshot)
        except Exception:
            if snapshot.exists():
                print(f"Snapshot preservado em {snapshot}. Use --restore para reverter.", file=sys.stderr)
            raise
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as error:
        print(f"Wine Aero: {error}", file=sys.stderr)
        sys.exit(1)
