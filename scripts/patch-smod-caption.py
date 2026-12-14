#!/usr/bin/env python3
"""Adapt upstream SMOD's caption renderer without changing its glass frame.

Original renderer: AeroShell SMOD contributors, AGPL-3.0.
Local changes are distributed in this script alongside corresponding source.
Fail closed if upstream changed the expected implementation.
"""
from pathlib import Path
import sys


def patch_caption(source: str) -> str:
    start = "        QLabel label(caption);"
    end = "        QPixmap glowPixmap("
    if source.count(start) != 1 or source.count(end) != 1:
        raise ValueError("Unsupported SMOD caption setup")
    first = source.index(start)
    last = source.index(end, first)
    setup = """        if (invertText) {
            textColor = QColor(255, 255, 255);
        }

        const QFont font = settings()->font();
        QFontMetrics fm(font);

        if (titleAlignment == InternalSettings::AlignCenterFullWidth) {
            QRect textRect = fm.boundingRect(caption);
            textRect.moveLeft((size().width() / 2 - textRect.width() / 2));
            if (textRect.intersects(m_leftButtons->geometry().toRect())) {
                titleAlignment = InternalSettings::AlignLeft;
            } else if (textRect.intersects(m_rightButtons->geometry().toRect())) {
                titleAlignment = InternalSettings::AlignRight;
            }
        }

        int textAlignment = Qt::AlignLeft | Qt::AlignVCenter | Qt::TextSingleLine;
        if (titleAlignment == InternalSettings::AlignRight) {
            textAlignment = Qt::AlignRight | Qt::AlignVCenter | Qt::TextSingleLine;
        } else if (titleAlignment == InternalSettings::AlignCenter
                   || titleAlignment == InternalSettings::AlignCenterFullWidth) {
            textAlignment = Qt::AlignHCenter | Qt::AlignVCenter | Qt::TextSingleLine;
            if (titleAlignment == InternalSettings::AlignCenterFullWidth) {
                captionRect.setX(0);
                captionRect.setWidth(size().width());
            }
        }

"""
    source = source[:first] + setup + source[last:]
    for old, new in (
        ("qreal opacity = c->isActive() ? glowMargins.active_opacity : glowMargins.inactive_opacity;",
         "qreal opacity = 0.45 * (c->isActive() ? glowMargins.active_opacity : glowMargins.inactive_opacity);"),
        ("fm.boundingRect(caption.replace(", "fm.boundingRect(QString(caption).replace("),
        ("int glowWidth = rect.width() + 32;", "int glowWidth = rect.width() + 24;"),
    ):
        if source.count(old) != 1:
            raise ValueError(f"Unsupported SMOD caption anchor: {old}")
        source = source.replace(old, new, 1)
    start = "            label.setFixedWidth(captionRect.width() * scale);"
    end = "\n        }\n\n        painter->restore();"
    if source.count(start) != 1:
        raise ValueError("Unsupported SMOD caption rendering")
    first = source.index(start)
    last = source.index(end, first)
    old = source[first:last]
    if old.count("painter->drawPixmap(captionRect, text_pixmap, text_pixmap.rect().toRectF());") != 2:
        raise ValueError("SMOD caption draw count changed")
    render = """            // Return to logical coordinates and draw glyphs once, without
            // a styled QLabel grab or a second semi-transparent text pass.
            painter->scale(scale, scale);
            painter->setFont(font);
            painter->setPen(textColor);
            painter->setRenderHint(QPainter::TextAntialiasing, true);
            painter->drawText(captionRect, textAlignment, caption);"""
    return source[:first] + render + source[last:]


if __name__ == "__main__":
    path = Path(sys.argv[1])
    original = path.read_text(encoding="utf-8")
    path.write_text(patch_caption(original), encoding="utf-8")
