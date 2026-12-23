#!/usr/bin/env python3
"""Repair the installed lock-screen label and activate the installed SDDM theme."""

import base64
import hashlib
import json
import os
from pathlib import Path
import pwd
import re
import stat
import subprocess
import sys

from restore_config import atomic_json, atomic_write

THEME_DIR = Path("/usr/share/sddm/themes")
THEME = "sddm-theme-mod"
CONFIG = Path("/etc/sddm.conf")
MANIFEST = Path("/var/lib/aerothemeplasma/rollback/system.json")
LOCK_UI = Path("/usr/share/plasma/shells/io.gitgud.wackyideas.desktop/contents/lockscreen/AuthUI.qml")


def set_sddm_theme(content):
    """Edit only the two theme keys, preserving other groups, comments and values."""
    values = {"Current": THEME, "ThemeDir": str(THEME_DIR)}
    lines = content.splitlines(keepends=True)
    section = ""
    last_theme_end = None
    found = set()
    for i, line in enumerate(lines):
        match = re.match(r"^\s*\[([^\]]+)\]\s*(?:[#;].*)?$", line.rstrip("\r\n"))
        if match:
            if section == "Theme":
                last_theme_end = i
            section = match[1]
            continue
        if section == "Theme":
            match = re.match(r"^\s*(Current|ThemeDir)\s*=", line)
            if match:
                key = match[1]
                lines[i] = f"{key}={values[key]}\n"
                found.add(key)
    if section == "Theme":
        last_theme_end = len(lines)
    missing = [f"{key}={value}\n" for key, value in values.items() if key not in found]
    if last_theme_end is None:
        if lines and not lines[-1].endswith("\n"):
            lines[-1] += "\n"
        lines.extend(["\n[Theme]\n", *missing])
    elif missing:
        if last_theme_end and not lines[last_theme_end - 1].endswith("\n"):
            lines[last_theme_end - 1] += "\n"
        lines[last_theme_end:last_theme_end] = missing
    return "".join(lines)


def fix_lock_label(content):
    """Patch the installed version in place rather than replacing its QML wholesale."""
    pattern = (
        r'(?m)^([ \t]*)text: i18nd\("kscreenlocker_greet", "Switch User"\)[ \t]*\n'
        r'((?:[ \t]*//[^\n]*\n)*)(?:[ \t]*label\.color:[^\n]*\n)?'
        r'([ \t]*label\.font\.pointSize: 11[ \t]*)$'
    )
    fixed, count = re.subn(
        pattern,
        lambda m: m[1] + 'text: i18nd("kscreenlocker_greet", "Switch User")\n'
        + m[2] + m[1] + 'label.color: "white"\n' + m[3],
        content,
    )
    if count != 1:
        raise ValueError("Switch User button not recognized in the installed AuthUI.qml; install an updated release first.")
    return fixed


def digest(data):
    return hashlib.sha256(data).hexdigest()


def snapshot(path):
    entry = {"path": str(path), "is_symlink": path.is_symlink()}
    if path.is_symlink():
        entry["symlink_target"] = str(path.resolve())
    if (path.is_symlink() or path.exists()) and not path.is_file():
        return {"path": str(path), "skipped": True, "reason": "not a regular file"}
    exists = path.exists()
    data = path.read_bytes() if exists else b""
    info = path.stat() if exists else None
    return {
        **entry,
        "original_exists": exists,
        "original_data": base64.b64encode(data).decode("ascii"),
        "original_sha256": digest(data) if exists else "",
        "original_permissions": stat.S_IMODE(info.st_mode) if info else 0,
        "original_owner_id": info.st_uid if info else -1,
        "original_group_id": info.st_gid if info else -1,
        "expected_exists": exists,
        "expected_sha256": digest(data) if exists else "",
    }


def write_preserving(path, data):
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError(f"Refusing to replace non-regular file: {path}")
    info = path.stat() if path.exists() else None
    atomic_write(path, data, stat.S_IMODE(info.st_mode) if info else 0o644,
                 info.st_uid if info else None, info.st_gid if info else None)


def activate(config, manifest, rollback_paths):
    if config.is_symlink() or (config.exists() and not config.is_file()):
        raise ValueError(f"Refusing to replace non-regular SDDM configuration: {config}")
    existed = config.exists()
    original = config.read_bytes() if existed else b""
    updated = set_sddm_theme(original.decode("utf-8")).encode("utf-8")
    if updated == original:
        return

    # Share the wizard's rollback format and capture only the file we change.
    # Seed all its paths on a fresh install so the wizard can still restore them.
    if manifest.is_symlink():
        raise ValueError("Rollback manifest is a symbolic link")
    if manifest.exists():
        doc = json.loads(manifest.read_text(encoding="utf-8"))
        if doc.get("version") != 1 or not isinstance(doc.get("files"), list) or doc.get("restore_started"):
            raise ValueError("Invalid or incomplete rollback snapshot; resolve it before repairing login.")
    else:
        doc = {"version": 1, "files": [snapshot(p) for p in rollback_paths]}

    entries = [e for e in doc["files"] if e.get("path") == str(config)]
    if not entries:
        entries = [snapshot(config)]
        doc["files"].extend(entries)
    if len(entries) != 1:
        raise ValueError("Duplicate SDDM rollback entries")
    entry = entries[0]
    if entry.get("skipped") or entry.get("is_symlink") or entry.get("expected_unsafe"):
        raise ValueError("Unsafe existing SDDM snapshot; review it before continuing.")
    if entry.get("expected_exists") != config.exists() or (
        config.exists() and entry.get("expected_sha256") != digest(original)
    ):
        raise ValueError(f"{config} was edited since its rollback snapshot; review the existing snapshot before overwriting.")
    atomic_json(manifest, doc)
    write_preserving(config, updated)
    entry["expected_exists"] = True
    entry["expected_sha256"] = digest(updated)
    try:
        atomic_json(manifest, doc)
    except OSError:
        # Keep the original snapshot consistent if the final capture fails.
        if existed:
            write_preserving(config, original)
        else:
            config.unlink()
        raise


def wizard_paths():
    paths = [Path("/usr/share/icons/default/index.theme"), CONFIG,
             Path("/etc/sddm.conf.d/kde_settings.conf")]
    home = Path(pwd.getpwnam("sddm").pw_dir) / ".config"
    paths.extend(home / name for name in (
        "kdeglobals", "plasmarc", "kcminputrc", "kcmfonts",
        "kwinoutputconfig.json", "fontconfig/fonts.conf",
    ))
    return paths


def configured_manager(link=Path("/etc/systemd/system/display-manager.service")):
    """Prefer the next-boot alias over the currently loaded systemd unit."""
    if link.is_symlink():
        return link.resolve(strict=True).name
    result = subprocess.run(
        ["systemctl", "show", "--property=Id", "--value", "display-manager.service"],
        capture_output=True, text=True, check=False,
    )
    return result.stdout.strip() if result.returncode == 0 else ""


def main():
    if os.geteuid() != 0:
        print("Run via sudo (or install.sh --repair-login).", file=sys.stderr)
        return 1
    try:
        theme = THEME_DIR / THEME
        for name in ("Main.qml", "metadata.desktop", "theme.conf"):
            if not (theme / name).is_file():
                raise ValueError(f"Missing installed SDDM theme file: {theme / name}")
        if not LOCK_UI.is_file() or LOCK_UI.is_symlink():
            raise ValueError(f"Missing or invalid lock screen: {LOCK_UI}")
        original = LOCK_UI.read_text(encoding="utf-8")
        fixed = fix_lock_label(original)
        if fixed != original:
            write_preserving(LOCK_UI, fixed.encode("utf-8"))
        print("Lock screen: Switch User label color corrected.")

        # SDDM and the newer Plasma Login Manager are different services.
        # Never silently switch the display manager or terminate the session.
        manager = configured_manager()
        if manager != "sddm.service":
            raise ValueError(f"Configured display manager is {manager or 'unknown'}, not sddm.service. Select SDDM explicitly before applying its theme (Arch/CachyOS: sudo systemctl enable --force sddm.service; do not use --now).")
        activate(CONFIG, MANIFEST, wizard_paths())
        print(f"SDDM: {THEME} selected in {CONFIG} (highest configuration precedence).")
        print("No services restarted. Test the theme before rebooting.")
        return 0
    except (OSError, ValueError, KeyError) as error:
        print(f"Login repair stopped: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
