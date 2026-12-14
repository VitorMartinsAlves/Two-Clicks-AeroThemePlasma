# Upstream compatibility and synchronization

The original project is [AeroShell AeroThemePlasma](https://gitgud.io/aeroshell/atp/aerothemeplasma). Its [official read-only GitHub mirror](https://github.com/aeroshell-desktop/aerothemeplasma/tree/Plasma/6.8) currently tracks Plasma/6.8.

Last verified mirror commit: `f51ca15f4668a81d908505b422e5d560f35fe241` (2026-11-08). It is already in this fork's history. A recursive tree comparison on 2026-12-07 found no missing upstream source files; divergent paths are fork-specific installer, rollback, safety, CI and configuration changes. The canonical GitGud API was not accessible during this review, so the mirror is the verified baseline, not proof of the canonical repository's exact HEAD.

The source build already fetches the eight companion projects at their respective upstream branches (Plasma/6.8 or master). Prebuilt releases record the actual companion commit SHAs and corresponding source archives.

## Future updates

The upstream-check workflow checks both the official mirror and canonical GitGud using git ls-remote, then reports the upstream commits absent from this fork. It does not merge them automatically. Review incoming changes for conflicts with the fork's rollback, manifests, binary installer and website before merging.

## Payload compatibility

The first full CI build compiled and installed the components successfully but the archive validator rejected /etc/fonts/conf.d/95-segoeui-hinting.conf. This fontconfig symlink is installed by AeroShell Workspace. The UAC agent also installs an autostart entry and a systemd user service override. Permit these three exact paths in the archive validator and uninstaller, keeping unrelated /etc entries forbidden. Regression tests verify both acceptance and rejection.

## Windows 7 Gadgets integration

AeroShell Gadgets is an additional companion, pinned to the mirror's `master` revision `b2e999165eb92c9fdd7f712e368531a205af1b70` (its CMake version is 6.7.5; Plasma 6.8 build/runtime compatibility requires CI and desktop testing). The source build compiles it and records its install manifest. The binary pipeline checks five widget metadata paths and the compiled weather plugin, resolves runtime dependencies and includes the source archive. Existing Plasma/6.8 companion branches remain managed by the existing build process. The monitoring workflow lists their mirror heads and flags a new Gadgets revision for review. No VistaThemePlasma integration.
