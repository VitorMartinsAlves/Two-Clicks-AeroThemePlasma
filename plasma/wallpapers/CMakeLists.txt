set(wallpaper_dir "${KDE_INSTALL_DATADIR}/wallpapers/AeroThemePlasmaWallpaper")
install(FILES metadata.json DESTINATION "${wallpaper_dir}")
# The existing repository artwork is the redistributable fallback.
install(FILES "${CMAKE_SOURCE_DIR}/docs/assets/win7-wallpaper.svg"
        DESTINATION "${wallpaper_dir}/contents/images" RENAME 1920x1080.svg)
install(PROGRAMS "${CMAKE_SOURCE_DIR}/scripts/atp-aero-wallpaper-session"
        DESTINATION "${KDE_INSTALL_BINDIR}")
