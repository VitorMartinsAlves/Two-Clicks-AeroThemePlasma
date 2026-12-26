#!/usr/bin/env python3
"""Validate a release payload and emit its absolute uninstall manifest."""
import posixpath
import sys
import tarfile


def allowed(path):
    return (
        path.startswith("/usr/")
        or path.startswith("/etc/xdg/aerothemeplasma/")
        or path in {
            "/etc/xdg/autostart/x-atpootb.desktop",
            "/etc/xdg/autostart/x-atp-wallpaper.desktop",
            "/etc/xdg/autostart/uac-polkit-agent.desktop",
            "/etc/systemd/user/plasma-polkit-agent.service.d/uac-polkit-agent.conf",
            "/etc/fonts/conf.d/95-segoeui-hinting.conf",
        }
    )


def validate(archive):
    paths = set()
    with tarfile.open(archive, "r:gz") as tar:
        for member in tar:
            name = member.name
            path = "/" + name
            if (
                name.startswith("/")
                or any(part in ("", ".", "..") for part in name.split("/"))
                or any(ord(char) < 32 or ord(char) == 127 for char in name)
                or not allowed(path)
                or path in paths
                or not (member.isfile() or member.issym())
                or member.mode & 0o6000
            ):
                raise ValueError(f"Unsafe archive entry: {name!r}")
            paths.add(path)
            if member.issym():
                target = posixpath.normpath(
                    posixpath.join(posixpath.dirname(path), member.linkname)
                )
                if not allowed(target):
                    raise ValueError(f"Unsafe symlink: {name!r} -> {member.linkname!r}")
    if not paths:
        raise ValueError("Empty release payload")
    for path in paths:
        parent = posixpath.dirname(path)
        while parent != "/":
            if parent in paths:
                raise ValueError(f"Archive entry has a non-directory parent: {path}")
            parent = posixpath.dirname(parent)
    return sorted(paths)


if __name__ == "__main__":
    try:
        for entry in validate(sys.argv[1]):
            print(entry)
    except (IndexError, OSError, ValueError, tarfile.TarError) as exc:
        sys.exit(str(exc))
