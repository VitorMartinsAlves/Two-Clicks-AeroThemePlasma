import configparser
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("caption", ROOT / "scripts/patch-smod-caption.py")
caption = importlib.util.module_from_spec(spec)
spec.loader.exec_module(caption)


def luminance(rgb):
    values = [int(v) / 255 for v in rgb.split(",")]
    assert len(values) == 3 and all(0 <= x <= 1 for x in values)
    r, g, b = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in values]
    return 0.2126*r + 0.7152*g + 0.0722*b


class AppearanceTests(unittest.TestCase):
    def test_light_palette_contrast(self):
        for path in ("plasma/color_scheme/Aero.colors", "plasma/desktoptheme/Seven-Black/colors",
                     "plasma/desktoptheme/Seven-Black/translucent/colors"):
            cfg = configparser.ConfigParser()
            cfg.read(ROOT / path)
            for name in ("Button", "View", "Window", "Complementary", "Tooltip", "Selection"):
                for bg in ("BackgroundNormal", "BackgroundAlternate"):
                    a = luminance(cfg["Colors:" + name][bg])
                    b = luminance(cfg["Colors:" + name]["ForegroundNormal"])
                    self.assertGreaterEqual((max(a,b)+.05)/(min(a,b)+.05), 4.5, (path,name,bg))
                    self.assertGreater(a, .6, (path, name, bg, cfg["Colors:" + name][bg]))

    def test_caption_patch(self):
        upstream = """        QLabel label(caption);
        QPixmap glowPixmap(":/decoration/frame/glow");
        qreal opacity = c->isActive() ? glowMargins.active_opacity : glowMargins.inactive_opacity;
        fm.boundingRect(caption.replace(foo), emojiOpt);
        int glowWidth = rect.width() + 32;
            label.setFixedWidth(captionRect.width() * scale);
            painter->drawPixmap(captionRect, text_pixmap, text_pixmap.rect().toRectF());
            painter->drawPixmap(captionRect, text_pixmap, text_pixmap.rect().toRectF());
        }

        painter->restore();"""
        fixed = caption.patch_caption(upstream)
        self.assertEqual(fixed.count("painter->drawText("), 1)
        self.assertNotIn("label.grab", fixed)
        self.assertNotIn("drawPixmap(captionRect", fixed)
        self.assertIn("0.45 *", fixed)
        self.assertIn("QString(caption).replace", fixed)
        with self.assertRaises(ValueError):
            caption.patch_caption(fixed)

    def test_notification_auto_placement(self):
        source = (ROOT / "plasma/plasmoids/src/notifications_src/notifications/global/Globals.qml").read_text()
        auto = source.split("case NotificationManager.Settings.CloseToWidget:", 1)[1].split("case NotificationManager.Settings.TopLeft:", 1)[0]
        self.assertIn("return Qt.AlignBottom | Qt.AlignRight;", auto)
        self.assertIn("if (!plasmoidItem || !plasmoidItem.plasmoid)", source)
        self.assertIn("case NotificationManager.Settings.TopRight:", source)

    def test_tray_bottom_anchor(self):
        source = (ROOT / "plasma/plasmoids/src/systemtray_src/systemtray/package/contents/ui/main.qml").read_text()
        self.assertIn("let py = area.y + area.height - height - margin;", source)
        self.assertIn("root.mapToGlobal(0, 0)", source)
        self.assertNotIn("onYChanged: {", source)

    def test_white_text_on_glass(self):
        start = ROOT / "plasma/plasmoids/io.gitgud.wackyideas.SevenStart/contents/ui"
        sidebar = (start / "SidePanelItemDelegate.qml").read_text()
        self.assertIn('color: "#ffffff"', sidebar)
        self.assertNotIn("id: label_highlight", sidebar)
        menu = (start / "MenuRepresentation.qml").read_text()
        self.assertIn('color: searching ? shutdownTextColor : "#ffffff"', menu)
        self.assertIn('property color leftPanelBackgroundColor: "white"', menu)
        clock = (ROOT / "plasma/plasmoids/io.gitgud.wackyideas.digitalclocklite/contents/ui/DigitalClock.qml").read_text()
        self.assertIn('onTaskbar ? "#ffffff" : Kirigami.Theme.textColor', clock)
        for label in ("timeLabel", "timezoneLabel", "dateLabel"):
            self.assertRegex(clock, r"id: " + label + r"\s+color: main\.glassTextColor")
        self.assertEqual(clock.count("styleColor: main.glassTextOutline"), 3)
