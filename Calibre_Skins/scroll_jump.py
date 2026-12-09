#!/usr/bin/env python
# -*- coding: utf-8 -*-

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

"""Click on the book list's scroll bar track to jump straight to that spot.

The skin draws the scroll bars with a style sheet. Qt then pages a screen at
a time when the track is clicked, while macOS (and some Linux setups) jump to
the clicked spot, the quick way to get back to the top of a long list. This
restores the jump on the book list's scroll bars only. A click on the handle
itself still drags it as usual.
"""


def _make_filter_class():
    from qt.core import QEvent, QObject, Qt

    class TrackJump(QObject):

        def eventFilter(self, sb, ev):
            if ev.type() != QEvent.Type.MouseButtonPress or ev.button() != Qt.MouseButton.LeftButton:
                return False
            try:
                vertical = sb.orientation() == Qt.Orientation.Vertical
                length = sb.height() if vertical else sb.width()
                lo, hi, page = sb.minimum(), sb.maximum(), max(1, sb.pageStep())
                if hi <= lo or length <= 0:
                    return False
                # handle size, as the style sheet draws it (min 40 px)
                handle = max(40.0, length * page / float(hi - lo + page))
                handle = min(handle, float(length))
                track = max(1.0, length - handle)
                start = track * (sb.value() - lo) / float(hi - lo)
                pos = ev.position()
                p = pos.y() if vertical else pos.x()
                if start <= p <= start + handle:
                    return False          # on the handle: drag as usual
                frac = min(1.0, max(0.0, (p - handle / 2.0) / track))
                sb.setValue(int(round(lo + frac * (hi - lo))))
                return True
            except Exception:
                return False

    return TrackJump


class ScrollJump(object):

    def __init__(self):
        self.filter = None
        self.bars = []

    def apply(self, gui):
        self.remove()
        lv = getattr(gui, 'library_view', None)
        if lv is None:
            return
        if self.filter is None:
            self.filter = _make_filter_class()()
        views = [lv]
        pv = getattr(lv, 'pin_view', None)
        if pv is not None:
            views.append(pv)
        for v in views:
            for sb in (v.verticalScrollBar(), v.horizontalScrollBar()):
                sb.installEventFilter(self.filter)
                self.bars.append(sb)

    def remove(self):
        for sb in self.bars:
            try:
                sb.removeEventFilter(self.filter)
            except Exception:
                pass
        self.bars = []


scroll_jump = ScrollJump()
