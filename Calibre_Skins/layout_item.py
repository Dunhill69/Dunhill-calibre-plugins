#!/usr/bin/env python
# -*- coding: utf-8 -*-

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

"""'Views' item for calibre's Layout panel (the popup of the Layout button,
where Tag browser, Cover browser, Book details... are shown and hidden).

calibre builds each item of that panel from a button: it draws the button's
label, icon and a "Hide"/"Show" line, and calls button.click() when the item
is clicked. Here the button is a hidden stand-in whose click opens the views
menu, and the bottom line says "Open" instead of Hide/Show."""

from qt.core import QPushButton, QStyle, QStyleOption, QStylePainter, Qt


class _ViewsButton(QPushButton):
    """Hidden stand-in for calibre's LayoutButton."""

    def __init__(self, icon, label, tip, on_click, parent):
        QPushButton.__init__(self, icon, label, parent)
        self.setVisible(False)
        self.label = label
        self.shortcut = None          # calibre's panel looks for a shortcut
        self.setToolTip(tip)
        self.setStatusTip(tip)
        self._on_click = on_click

    def click(self):
        from qt.core import QTimer
        QTimer.singleShot(0, self._on_click)

    def isChecked(self):
        return True                    # always drawn with the bright icon


def make_views_item(inner, icon, label, bottom_text, tip, on_click):
    from calibre.gui2.layout_menu import LayoutItem

    class ViewsItem(LayoutItem):
        def paintEvent(self, ev):
            ls = self.fm.lineSpacing()
            painter = QStylePainter(self)
            if self.mouse_over:
                tool = QStyleOption()
                tool.initFrom(self)
                tool.rect = self.rect()
                tool.state = (QStyle.StateFlag.State_Raised | QStyle.StateFlag.State_Active |
                              QStyle.StateFlag.State_MouseOver)
                painter.drawPrimitive(QStyle.PrimitiveElement.PE_PanelButtonTool, tool)
            br = painter.drawText(0, 0, self.width(), ls,
                                  Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextSingleLine, self.text)
            top = br.bottom()
            bottom = self.height() - ls
            f = self.font()
            f.setBold(True)
            painter.setFont(f)
            painter.drawText(0, bottom, self.width(), ls,
                             Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextSingleLine, bottom_text)
            height = bottom - top - 2 * self.VMARGIN
            x = (self.width() - height) // 2
            painter.drawPixmap(x, top + self.VMARGIN, self.bright_icon(height))
            painter.end()

    button = _ViewsButton(icon, label, tip, on_click, inner)
    item = ViewsItem(button, inner)
    item.update_tips()
    return item
