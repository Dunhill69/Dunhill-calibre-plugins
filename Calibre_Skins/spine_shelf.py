#!/usr/bin/env python
# -*- coding: utf-8 -*-

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

"""A shelf of book spines shown in place of calibre's Cover browser.

A widget laid over calibre's cover browser (which keeps working underneath,
untouched) shows the books of the current list as spines on a shelf: each
spine is a slice of the book's cover with some shading, optionally with the
title written along it. It follows the book list: clicking a spine selects
the book, selecting a book in the list scrolls the shelf to it; the mouse
wheel or the bar on the shelf scroll, a double click opens the book.

Only the spines on screen are drawn, and their covers are loaded a few at a
time and cached, so large libraries stay responsive. Nothing is written
anywhere: the shelf only reads the list and the covers."""

import zlib
from collections import OrderedDict

try:
    load_translations()
except NameError:
    pass

SLOT = 38          # average room for one spine (used for margins)
MIN_W, MAX_W = 28, 36
MARGIN = 22        # space before the first and after the last spine
# Spines stand side by side, with no gap. Their widths follow this pattern
# along the shelf, so any position is found with simple arithmetic, even in
# a list of hundreds of thousands of books.
BASE_PATTERN = (33, 36, 31, 38, 34, 30, 37, 32, 35, 39, 31, 34, 36, 30, 38, 33)
PATTERN = BASE_PATTERN
PERIOD = sum(PATTERN)
PREFIX = tuple(sum(PATTERN[:i]) for i in range(len(PATTERN) + 1))
WIDTH_SCALES = {'narrow': 0.8, 'normal': 1.0, 'wide': 1.3, 'xwide': 1.6}


def set_spine_width(name):
    """Wider or narrower spines: the whole pattern is scaled, so positions
    are still found with simple arithmetic."""
    global PATTERN, PERIOD, PREFIX
    k = WIDTH_SCALES.get(name, 1.0)
    PATTERN = tuple(int(round(w * k)) for w in BASE_PATTERN)
    PERIOD = sum(PATTERN)
    PREFIX = tuple(sum(PATTERN[:i]) for i in range(len(PATTERN) + 1))


def row_x(row):
    q, r = divmod(row, len(PATTERN))
    return q * PERIOD + PREFIX[r]


def row_w(row):
    return PATTERN[row % len(PATTERN)]


def row_at_content(cx):
    """Row whose spine covers content position cx (>= 0)."""
    import bisect
    q, rem = divmod(int(cx), PERIOD)
    i = bisect.bisect_right(PREFIX, rem) - 1
    return q * len(PATTERN) + max(0, min(len(PATTERN) - 1, i))
TOP_ROOM = 16      # room above the spines for the raised one
LINE_TARGET = 240  # with several shelves: height of each shelf, about
LINE_MIN = 180     # below twice this height there is a single shelf
VBAR_W = 10        # vertical scroll bar with several shelves
SHELF_H = 16       # wooden board under the spines
CACHE_MAX = 700

# spines for books without a cover
_PLAIN = ('#7a4a3a', '#3f5d7a', '#556b3f', '#7a6a3a', '#5a3f6b', '#3f6b66',
          '#6b3f4f', '#4a4a5a', '#8a5a2a', '#2f4f5f')


def _hash(n):
    return zlib.crc32(str(n).encode('ascii')) & 0xffffffff


# status dot: words in a value (Spanish and English) -> colour
_STATUS_WORDS = (
    (('leído', 'leido', 'read', 'terminado', 'finished'), '#3fbf5a'),
    (('leyendo', 'reading', 'en curso'), '#3c8fe0'),
    (('quiero', 'pendiente', 'to read', 'want', 'me apetece'), '#e0a526'),
    (('pausa', 'paused', 'on hold'), '#9b7fd1'),
    (('abandon', 'dnf', 'dejado'), '#e05a4f'),
)
_STATUS_OTHER = ('#2fa5a5', '#d0679a', '#8aa63f', '#c98a3a', '#6b7fd6')


def status_color(val):
    """Colour of the status dot for a column value, or None for no dot."""
    if val is None or val == '' or val is False:
        return None
    if val is True:
        return '#3fbf5a'
    if isinstance(val, (list, tuple, set)):
        val = ', '.join(str(x) for x in val)
        if not val:
            return None
    text = str(val).strip().lower()
    for words, color in _STATUS_WORDS:
        if any(w in text for w in words):
            return color
    return _STATUS_OTHER[_hash(text) % len(_STATUS_OTHER)]


def spine_width(book_id):
    """Width of a spine: varies a little from book to book, always the same
    for the same book."""
    return MIN_W + _hash(book_id) % (MAX_W - MIN_W + 1)


def _make_class():
    from qt.core import (QColor, QEvent, QFont, QImage, QLinearGradient,
                         QModelIndex, QPainter, QPen, QPixmap, QPointF, QRect,
                         QRectF, Qt, QTimer, QWidget)

    class SpineShelf(QWidget):

        def __init__(self, cover_flow, gui):
            QWidget.__init__(self, cover_flow)
            self.cf, self.gui = cover_flow, gui
            self.setMouseTracking(True)
            self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
            self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
            self.tokens = None
            self.titles = True
            self.opts = dict(heights=True, round=False, bg='dark', status='auto',
                             hover='cover', click='select', fill='cover', lines='one')
            self.hover_t = 0.0
            self.open_t = {}      # row -> 0..1, how far each book is opened
            self._open_anims = {}  # row -> (start, goal, start time)
            self.lift = {}        # row -> 0..1, how far each spine is lifted
            self._hover_anim = QTimer(self)
            self._hover_anim.setInterval(16)
            self._hover_anim.timeout.connect(self._hover_step)
            # wait a moment before opening a book, so sweeping the mouse
            # across the shelf does not open every spine on the way
            self._hover_delay = QTimer(self)
            self._hover_delay.setSingleShot(True)
            self._hover_delay.setInterval(120)
            self._hover_delay.timeout.connect(self._start_opening)
            self._opening = False
            self._status_col = None
            self.offset = 0.0
            self.target = 0.0
            self.rows = 0
            self.current_row = -1
            self.hover_row = -1
            self.cache = OrderedDict()      # (id, w, h, titles) -> QPixmap
            self.pending = []               # rows whose cover is to be loaded
            self._drag_bar = False
            self._model = self._sm = None
            self._anim = QTimer(self)
            self._anim.setInterval(16)
            self._anim.timeout.connect(self._step)
            self._loader = QTimer(self)
            self._loader.setInterval(0)
            self._loader.timeout.connect(self._load_some)
            self._rebuild_timer = QTimer(self)
            self._rebuild_timer.setSingleShot(True)
            self._rebuild_timer.setInterval(30)
            self._rebuild_timer.timeout.connect(self.rebuild)
            cover_flow.installEventFilter(self)
            self.connect_model()
            self.sync_geometry()
            self.rebuild()
            self.show()
            self.raise_()

        # ------------------------------------------------------- set up
        def configure(self, tokens, titles, opts=None):
            opts = dict(self.opts, **(opts or {}))
            set_spine_width(opts.get('width', 'normal'))
            if tokens != self.tokens or titles != self.titles or opts != self.opts:
                self.tokens, self.titles, self.opts = tokens, titles, opts
                self.cache.clear()
                self._status_col = None
                self.open_t.clear()
                self._open_anims.clear()
                self.lift.clear()
                self._clamp()
                self.update()

        def connect_model(self):
            """(Re)connect to the book list: rows, order and current book."""
            view = getattr(self.gui, 'library_view', None)
            if view is None:
                return
            m, sm = view.model(), view.selectionModel()
            if m is not self._model:
                self._disconnect_model()
                self._model = m
                for sig in ('modelReset', 'layoutChanged', 'rowsInserted', 'rowsRemoved'):
                    try:
                        getattr(m, sig).connect(self._schedule_rebuild)
                    except Exception:
                        pass
                try:
                    m.dataChanged.connect(self._data_changed)
                except Exception:
                    pass
            if sm is not self._sm:
                if self._sm is not None:
                    try:
                        self._sm.currentChanged.disconnect(self._current_changed)
                    except Exception:
                        pass
                self._sm = sm
                if sm is not None:
                    sm.currentChanged.connect(self._current_changed)

        def _disconnect_model(self):
            m = self._model
            if m is None:
                return
            for sig in ('modelReset', 'layoutChanged', 'rowsInserted', 'rowsRemoved'):
                try:
                    getattr(m, sig).disconnect(self._schedule_rebuild)
                except Exception:
                    pass
            try:
                m.dataChanged.disconnect(self._data_changed)
            except Exception:
                pass

        def detach(self):
            self._anim.stop()
            self._hover_anim.stop()
            self._hover_delay.stop()
            self._loader.stop()
            self._disconnect_model()
            if self._sm is not None:
                try:
                    self._sm.currentChanged.disconnect(self._current_changed)
                except Exception:
                    pass
            try:
                self.cf.removeEventFilter(self)
            except Exception:
                pass

        def sync_geometry(self):
            self.setGeometry(self.cf.rect())
            self.raise_()

        def eventFilter(self, obj, ev):
            if obj is self.cf and ev.type() in (QEvent.Type.Resize, QEvent.Type.Show):
                self.sync_geometry()
                self._clamp()
            return False

        # ------------------------------------------------------- data
        def _schedule_rebuild(self, *args):
            self._rebuild_timer.start()

        def _data_changed(self, *args):
            # a cover or a title may have changed: forget what is on screen
            self.cache.clear()
            self.update()

        def rebuild(self):
            self.connect_model()
            m = self._model
            try:
                self.rows = m.rowCount(QModelIndex()) if m is not None else 0
            except Exception:
                self.rows = 0
            view = self.gui.library_view
            idx = view.currentIndex()
            self.current_row = idx.row() if idx.isValid() else -1
            self._clamp()
            if self.current_row >= 0:
                self.scroll_to(self.current_row, animate=False)
            self.update()

        def book_id(self, row):
            try:
                return self._model.id(row)
            except Exception:
                return None

        def _db(self):
            return self.gui.current_db.new_api

        def _current_changed(self, cur, prev):
            row = cur.row() if cur is not None and cur.isValid() else -1
            if row != self.current_row:
                self.current_row = row
                if row >= 0:
                    self.scroll_to(row)
                self.update()

        # ------------------------------------------------------- scrolling
        # --- layout: one long shelf, or several shelves one above the other ---
        def _layout(self):
            """(several, books per shelf, shelf height)."""
            H, W = self.height(), self.width()
            if self.opts.get('lines') == 'auto' and H >= 2 * LINE_MIN:
                n = max(2, int(H // LINE_TARGET))
                line_h = H / float(n)
                avail = W - 2 * MARGIN - VBAR_W
                per = 1
                while row_x(per + 1) <= avail:
                    per += 1
                return True, per, line_h
            return False, 0, float(H)

        def _place(self, row):
            """(shelf, position on it, x of its resting place, bottom of its shelf)."""
            multi, per, line_h = self._layout()
            if multi:
                line, local = divmod(row, per)
                x = MARGIN + row_x(local)
                bottom = line * line_h + line_h - SHELF_H - self.offset
                return line, local, x, bottom
            return 0, row, MARGIN + row_x(row) - self.offset, self.height() - SHELF_H

        def _max_offset(self):
            multi, per, line_h = self._layout()
            if multi:
                lines = (self.rows + per - 1) // per
                return max(0.0, lines * line_h - self.height())
            return max(0.0, row_x(self.rows) + 2 * MARGIN - self.width())

        def _clamp(self):
            mx = self._max_offset()
            self.offset = min(max(0.0, self.offset), mx)
            self.target = min(max(0.0, self.target), mx)

        def scroll_to(self, row, animate=True):
            multi, per, line_h = self._layout()
            if multi:
                line = row // per
                self.target = line * line_h - (self.height() - line_h) / 2.0
            else:
                x = MARGIN + row_x(row) + row_w(row) / 2.0
                self.target = x - self.width() / 2.0
            self._clamp()
            span = self.height() if multi else self.width()
            if not animate or abs(self.target - self.offset) > span * 3:
                self.offset = self.target
                self.update()
            else:
                self._anim.start()

        def _step(self):
            d = self.target - self.offset
            if abs(d) < 0.5:
                self.offset = self.target
                self._anim.stop()
            else:
                self.offset += d * 0.25
            self.update()

        def wheelEvent(self, ev):
            delta = ev.angleDelta()
            step = delta.y() if abs(delta.y()) >= abs(delta.x()) else delta.x()
            self.target -= step * 1.2
            self._clamp()
            self._anim.start()
            ev.accept()

        # ------------------------------------------------------- geometry
        def _front_w(self, h):
            # width of a cover seen from the front at height h
            return int(h * 0.66)

        def _height(self, row, bid):
            multi, per, line_h = self._layout()
            h = (line_h if multi else self.height()) - SHELF_H - TOP_ROOM
            if self.opts.get('heights', True):
                # a little shorter or taller, always the same for the same book
                key = bid if bid is not None else row
                h = int(h * (0.84 + ((_hash(key) >> 8) % 17) / 100.0))
            return h

        def _open_height(self, row, bid, h):
            """Height of the fully opened cover. With several shelves it can be
            larger than its shelf, so it can be read better: it grows over the
            shelf above (or below, on the top shelf)."""
            multi, per, line_h = self._layout()
            if not multi or self.opts.get('zoom') != 'large':
                return h
            return max(h, min(self.height() - 12, line_h * 1.75 - SHELF_H))

        # --- opening books -------------------------------------------------
        # Every opening or closing lasts the same short time and slows down
        # at the end (ease-out). An opened book takes a quarter of its extra
        # room from the left and the rest from the right, so the neighbours
        # on both sides step aside. Which book is under the mouse is always
        # worked out from the spines' resting places, so the moving books
        # never make the mouse skip a book or the row drift.

        OPEN_SECONDS = 0.16

        def _open_value(self, row):
            return self.open_t.get(row, 0.0)

        def _pushes(self, row):
            """(room taken on the left, room taken on the right) by an open book."""
            v = self._open_value(row)
            if v <= 0:
                return 0.0, 0.0
            bid = self.book_id(row)
            line, local, base_left, bottom = self._place(row)
            w = row_w(local)
            h = self._height(row, bid)
            extra = max(0.0, (self._front_w(self._open_height(row, bid, h)) - w) * v)
            left = extra * 0.25
            right_limit = self.width() - 4 - (VBAR_W if self._layout()[0] else 0)
            # keep the opened book inside the shelf
            if base_left - left < 4:
                left = max(0.0, base_left - 4)
            right_edge = base_left - left + w + extra
            if right_edge > right_limit:
                left = min(extra, left + right_edge - right_limit)
            return left, extra - left

        def _spine_rect(self, row, raised=0, expand=True):
            bid = self.book_id(row)
            line, local, x, bottom = self._place(row)
            w = row_w(local)
            if expand and self.open_t:
                for k in self.open_t:
                    if self._place(k)[0] != line:
                        continue          # only books on the same shelf step aside
                    pl, pr = self._pushes(k)
                    if row <= k:
                        x -= pl
                    else:
                        x += pr
                    if row == k:
                        w += pl + pr
            raised += 7 * self.lift.get(row, 0.0)
            h = self._height(row, bid)
            v = self.open_t.get(row, 0.0) if expand else 0.0
            if v > 0:
                big = self._open_height(row, bid, h)
                if big > h:
                    h = h + (big - h) * v
                    top = bottom - h - raised
                    if top < 6:
                        top = 6       # top shelf: grow downwards instead
                    return QRectF(x, top, w, h), bid
            return QRectF(x, bottom - h - raised, w, h), bid

        def _content_row(self, cx):
            return row_at_content(max(0.0, cx))

        def _row_at(self, x, y=None):
            # resting places only: the animation never changes the answer
            multi, per, line_h = self._layout()
            if multi:
                if y is None:
                    return -1
                yy = y + self.offset
                line = int(yy // line_h)
                if yy - line * line_h > line_h - SHELF_H:
                    return -1             # on the board
                cx = x - MARGIN
                if cx < 0:
                    return -1
                local = row_at_content(cx)
                if local >= per:
                    return -1
                row = line * per + local
            else:
                if y is not None and y >= self.height() - SHELF_H:
                    return -1
                cx = x + self.offset - MARGIN
                if cx < 0:
                    return -1
                row = row_at_content(cx)
            return row if 0 <= row < self.rows else -1

        def _set_targets(self):
            import time
            now = time.monotonic()
            want = self.hover_row if (self._opening and self.opts.get('hover') == 'cover') else -1
            for r in set(self.open_t) | ({want} if want >= 0 else set()):
                goal = 1.0 if r == want else 0.0
                cur = self.open_t.get(r, 0.0)
                anim = self._open_anims.get(r)
                if anim is None or anim[1] != goal:
                    if cur != goal:
                        self._open_anims[r] = (cur, goal, now)
                        self.open_t[r] = cur
            self._hover_anim.start()

        def _hover_step(self):
            import time
            now = time.monotonic()
            busy = False
            for r, (start, goal, t0) in list(self._open_anims.items()):
                u = min(1.0, max(0.0, (now - t0) / self.OPEN_SECONDS))
                eased = 1.0 - (1.0 - u) ** 3
                v = start + (goal - start) * eased
                if u >= 1.0:
                    v = goal
                    del self._open_anims[r]
                    if goal <= 0:
                        self.open_t.pop(r, None)
                        continue
                else:
                    busy = True
                self.open_t[r] = v
            # the lift follows the mouse smoothly
            target = self.hover_row if self.opts.get('hover') in ('cover', 'lift') else -1
            for r in set(self.lift) | ({target} if target >= 0 else set()):
                cur = self.lift.get(r, 0.0)
                goal = 1.0 if r == target else 0.0
                if abs(goal - cur) < 0.03:
                    if goal == 0.0:
                        self.lift.pop(r, None)
                    else:
                        self.lift[r] = 1.0
                else:
                    self.lift[r] = cur + (goal - cur) * 0.45
                    busy = True
            if not busy:
                self._hover_anim.stop()
            self.update()

        def _start_opening(self):
            self._opening = True
            self._set_targets()

        def _front_pixmap(self, bid, w, h):
            key = ('front', bid, int(w), int(h))
            pm = self.cache.get(key)
            if pm is not None:
                return pm
            dpr = self.devicePixelRatioF()
            pw, ph = max(1, int(w * dpr)), max(1, int(h * dpr))
            pm = QPixmap(pw, ph)
            pm.fill(QColor(_PLAIN[_hash(bid) % len(_PLAIN)]))
            try:
                db = self._db()
                img = db.cover(bid, as_image=True) if db.field_for('cover', bid) else None
            except Exception:
                img = None
            p = QPainter(pm)
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
            if img is not None and not img.isNull():
                p.drawImage(QRect(0, 0, pw, ph), img)
            else:
                try:
                    title = self._db().field_for('title', bid) or ''
                except Exception:
                    title = ''
                f = QFont(self.font())
                f.setBold(True)
                f.setPixelSize(int(14 * dpr))
                p.setFont(f)
                p.setPen(QColor(255, 255, 255, 230))
                p.drawText(QRect(int(8 * dpr), 0, pw - int(16 * dpr), ph),
                           int(Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap), title)
            p.end()
            pm.setDevicePixelRatio(dpr)
            self.cache[key] = pm
            return pm

        def _bar_rect(self):
            h = self.height()
            if self._layout()[0]:
                return QRectF(self.width() - VBAR_W + 2, 6, 6, max(10, h - 12))
            return QRectF(MARGIN, h - SHELF_H + 5, max(10, self.width() - 2 * MARGIN), 6)

        def _on_bar(self, pos):
            if self._layout()[0]:
                return pos.x() >= self.width() - VBAR_W - 2
            return pos.y() >= self.height() - SHELF_H

        def mousePressEvent(self, ev):
            pos = ev.position() if hasattr(ev, 'position') else QPointF(ev.pos())
            if ev.button() != Qt.MouseButton.LeftButton:
                return
            if self._on_bar(pos):
                self._drag_bar = True
                self._bar_to(pos)
                return
            row = self._row_at(pos.x(), pos.y())
            if row >= 0:
                self._select(row)
                if self.opts.get('click') == 'open':
                    ac = self.gui.iactions.get('View')
                    if ac is not None:
                        ac.qaction.trigger()

        def mouseMoveEvent(self, ev):
            pos = ev.position() if hasattr(ev, 'position') else QPointF(ev.pos())
            if self._drag_bar:
                self._bar_to(pos)
                return
            row = -1 if self._on_bar(pos) else self._row_at(pos.x(), pos.y())
            if row != self.hover_row:
                prev = self.hover_row
                was_open = prev >= 0 and self.open_t.get(prev, 0.0) > 0.3
                self.hover_row = row
                self._hover_delay.stop()
                if row >= 0 and was_open:
                    # already browsing: the next book opens right away
                    self._opening = True
                    self._set_targets()
                else:
                    self._opening = False
                    self._set_targets()          # close what was open, lift
                    if row >= 0 and self.opts.get('hover') == 'cover':
                        self._hover_delay.start()
                self.setToolTip(self._tip(row))
                self.update()

        def mouseReleaseEvent(self, ev):
            self._drag_bar = False

        def leaveEvent(self, ev):
            if self.hover_row != -1:
                self.hover_row = -1
                self._opening = False
                self._hover_delay.stop()
                self._set_targets()
                self.update()

        def mouseDoubleClickEvent(self, ev):
            pos = ev.position() if hasattr(ev, 'position') else QPointF(ev.pos())
            row = self._row_at(pos.x(), pos.y())
            if row >= 0:
                self._select(row)
                ac = self.gui.iactions.get('View')
                if ac is not None:
                    ac.qaction.trigger()

        def keyPressEvent(self, ev):
            k = ev.key()
            multi, per, line_h = self._layout()
            steps = {Qt.Key.Key_Left: -1, Qt.Key.Key_Right: 1}
            if multi:
                steps.update({Qt.Key.Key_Up: -per, Qt.Key.Key_Down: per})
            if k in steps and self.rows:
                row = max(0, self.current_row) + steps[k]
                self._select(max(0, min(self.rows - 1, row)))
                ev.accept()
                return
            QWidget.keyPressEvent(self, ev)

        def _bar_to(self, pos):
            r = self._bar_rect()
            if self._layout()[0]:
                frac = (pos.y() - r.y()) / max(1.0, r.height())
            else:
                frac = (pos.x() - r.x()) / max(1.0, r.width())
            frac = min(1.0, max(0.0, frac))
            self.target = self.offset = frac * self._max_offset()
            self.update()

        def _select(self, row):
            view = self.gui.library_view
            try:
                idx = view.model().index(row, max(0, view.currentIndex().column()))
                view.setCurrentIndex(idx)
                view.scrollTo(idx)
            except Exception:
                bid = self.book_id(row)
                if bid is not None:
                    view.select_rows([bid])

        def _tip(self, row):
            if row < 0:
                return ''
            bid = self.book_id(row)
            if bid is None:
                return ''
            try:
                db = self._db()
                title = db.field_for('title', bid) or ''
                authors = ' & '.join(db.field_for('authors', bid) or ())
                tip = '%s\n%s' % (title, authors) if authors else title
                col = self._status_column()
                if col:
                    v = db.field_for(col, bid)
                    if v not in (None, ''):
                        name = db.field_metadata[col].get('name') or col
                        if isinstance(v, bool):
                            v = _('Yes') if v else _('No')
                        tip += '\n%s: %s' % (name, v)
                return tip
            except Exception:
                return ''

        # ------------------------------------------------------- spines
        def _spine_pixmap(self, row, w, h):
            bid = self.book_id(row)
            if bid is None:
                return None
            key = (bid, int(w), int(h), self.titles)
            pm = self.cache.get(key)
            if pm is not None:
                self.cache.move_to_end(key)
                return pm
            if row not in self.pending:
                self.pending.append(row)
                self._loader.start()
            return None

        def _load_some(self):
            """Draw a few missing spines per turn, so scrolling stays smooth."""
            done = 0
            first, last = self._visible_rows()
            while self.pending and done < 4:
                row = self.pending.pop(0)
                if row < first - 4 or row > last + 4:
                    continue
                r, bid = self._spine_rect(row, expand=False)
                if bid is None:
                    continue
                key = (bid, int(r.width()), int(r.height()), self.titles)
                if key not in self.cache:
                    self.cache[key] = self._make_spine(bid, int(r.width()), int(r.height()))
                    while len(self.cache) > CACHE_MAX:
                        self.cache.popitem(last=False)
                done += 1
            if not self.pending:
                self._loader.stop()
            self.update()

        def _make_spine(self, bid, w, h):
            dpr = self.devicePixelRatioF()
            pw, ph = max(1, int(w * dpr)), max(1, int(h * dpr))
            pm = QPixmap(pw, ph)
            pm.fill(QColor(_PLAIN[_hash(bid) % len(_PLAIN)]))
            img = None
            try:
                db = self._db()
                if self.opts.get('fill', 'cover') != 'plain' and db.field_for('cover', bid):
                    img = db.cover(bid, as_image=True)
            except Exception:
                img = None
            p = QPainter(pm)
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
            p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            fill = self.opts.get('fill', 'cover')
            if img is not None and not img.isNull() and fill == 'cover':
                # the cover scaled to the spine height; a slice from its middle
                sc = img.scaledToHeight(ph, Qt.TransformationMode.SmoothTransformation)
                x0 = max(0, (sc.width() - pw) // 2)
                p.drawImage(QRect(0, 0, pw, ph), sc, QRect(x0, 0, pw, ph))
            elif img is not None and not img.isNull() and fill == 'cover_color':
                # the average colour of the cover, a little deeper for the text
                avg = img.scaled(1, 1, Qt.AspectRatioMode.IgnoreAspectRatio,
                                 Qt.TransformationMode.SmoothTransformation).pixelColor(0, 0)
                avg = avg.darker(118)
                p.fillRect(QRect(0, 0, pw, ph), avg)
                self._paint_bands(p, pw, ph)
            elif fill != 'cover':
                self._paint_bands(p, pw, ph)
            # rounded volume: light on the left edge, shade on the right
            g = QLinearGradient(0, 0, pw, 0)
            # a round spine: dark edges, a soft highlight a quarter in
            g.setColorAt(0.0, QColor(0, 0, 0, 170))
            g.setColorAt(0.07, QColor(0, 0, 0, 70))
            g.setColorAt(0.2, QColor(255, 255, 255, 60))
            g.setColorAt(0.3, QColor(255, 255, 255, 24))
            g.setColorAt(0.55, QColor(0, 0, 0, 0))
            g.setColorAt(0.82, QColor(0, 0, 0, 55))
            g.setColorAt(1.0, QColor(0, 0, 0, 175))
            p.fillRect(QRect(0, 0, pw, ph), g)
            if self.titles:
                try:
                    title = self._db().field_for('title', bid) or ''
                except Exception:
                    title = ''
                if title:
                    band = QLinearGradient(0, 0, pw, 0)
                    band.setColorAt(0.0, QColor(0, 0, 0, 0))
                    band.setColorAt(0.5, QColor(0, 0, 0, 95))
                    band.setColorAt(1.0, QColor(0, 0, 0, 0))
                    p.fillRect(QRect(0, 0, pw, ph), band)
                    f = QFont(self.font())
                    f.setBold(True)
                    f.setPixelSize(max(9, min(int(pw * 0.36), int(15 * dpr))))
                    p.setFont(f)
                    fm = p.fontMetrics()
                    text = fm.elidedText(title, Qt.TextElideMode.ElideRight, int(ph - 16 * dpr))
                    p.save()
                    p.translate(pw / 2.0 + fm.ascent() / 2.0 - fm.descent() / 2.0, ph - 8 * dpr)
                    p.rotate(-90)
                    p.setPen(QColor(0, 0, 0, 160))
                    p.drawText(QPointF(1, 1), text)
                    p.setPen(QColor(255, 255, 255, 235))
                    p.drawText(QPointF(0, 0), text)
                    p.restore()
            p.end()
            pm.setDevicePixelRatio(dpr)
            return pm

        def _spine_path(self, r):
            from qt.core import QPainterPath
            path = QPainterPath()
            if not self.opts.get('round', True):
                path.addRect(r)
                return path
            # the head of the book: rounded top corners, a slight curve on top
            rt = min(r.width() * 0.32, 9.0)
            rb = 2.0
            x0, y0, x1, y1 = r.left(), r.top(), r.right(), r.bottom()
            path.moveTo(x0, y1 - rb)
            path.lineTo(x0, y0 + rt)
            path.quadTo(x0, y0, x0 + rt, y0)
            path.lineTo(x1 - rt, y0)
            path.quadTo(x1, y0, x1, y0 + rt)
            path.lineTo(x1, y1 - rb)
            path.quadTo(x1, y1, x1 - rb, y1)
            path.lineTo(x0 + rb, y1)
            path.quadTo(x0, y1, x0, y1 - rb)
            path.closeSubpath()
            return path

        def _status_column(self):
            """Column used for the status dot: the one chosen in the skin, or
            for 'auto' a yes/no column called Read / Leído."""
            if self._status_col is not None:
                return self._status_col or None
            want = self.opts.get('status', 'auto') or ''
            col = ''
            try:
                fm = self.gui.current_db.new_api.field_metadata
                if want == 'auto':
                    from calibre_plugins.calibre_skins.pages import READ_LABELS, _find_col
                    col = _find_col(self.gui.current_db.new_api, READ_LABELS, ('bool',),
                                    ('leído', 'leido', 'read')) or ''
                elif want and want in fm.custom_field_keys():
                    col = want
            except Exception:
                col = ''
            self._status_col = col
            return col or None

        def _paint_status(self, p, r, bid):
            col = self._status_column()
            if not col:
                return
            try:
                val = self._db().field_for(col, bid)
            except Exception:
                return
            color = status_color(val)
            if color is None:
                return
            cx, cy = r.center().x(), r.bottom() - 7
            p.setPen(QPen(QColor(255, 255, 255, 200), 1.2))
            p.setBrush(QColor(color))
            p.drawEllipse(QPointF(cx, cy), 3.4, 3.4)

        def _paint_front(self, p, row, c):
            """The hovered book opened towards you: its cover seen from the front."""
            from qt.core import QPainterPath
            raised = 10 if row == self.current_row else 0
            r, bid = self._spine_rect(row, raised)
            if bid is None:
                return
            t = self.open_t.get(row, 0.0)
            fw = self._front_w(r.height())
            pm = self._front_pixmap(bid, fw, r.height())
            # soft shadow behind
            p.setPen(Qt.PenStyle.NoPen)
            for i, a in ((6, 30), (3, 45)):
                p.setBrush(QColor(0, 0, 0, a))
                p.drawRoundedRect(r.adjusted(-i / 2.0, i / 2.0, i, i), 5, 5)
            path = QPainterPath()
            path.addRoundedRect(r, 4, 4)
            p.save()
            p.setClipPath(path)
            p.drawPixmap(r, pm, QRectF(0, 0, pm.width(), pm.height()))
            # light from the left as the book turns
            g = QLinearGradient(r.left(), 0, r.right(), 0)
            g.setColorAt(0.0, QColor(255, 255, 255, int(40 * (1 - t))))
            g.setColorAt(1.0, QColor(0, 0, 0, int(90 * (1 - t))))
            p.fillRect(r, g)
            p.restore()
            if row == self.current_row:
                p.setPen(QPen(QColor(c['accent']), 2))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawRoundedRect(r.adjusted(1, 1, -1, -1), 4, 4)
            self._paint_status(p, r, bid)

        def _paint_bands(self, p, pw, ph):
            """Two thin bands near the head and the foot, like a bound spine."""
            dpr = self.devicePixelRatioF()
            col = QColor(255, 255, 255, 55)
            for y in (int(ph * 0.08), int(ph * 0.11), int(ph * 0.89), int(ph * 0.92)):
                p.fillRect(QRect(0, y, pw, max(1, int(1.5 * dpr))), col)

        def _visible_rows(self):
            multi, per, line_h = self._layout()
            if multi:
                first_line = max(0, int(self.offset // line_h))
                last_line = int((self.offset + self.height()) // line_h)
                return first_line * per, min(self.rows - 1, (last_line + 1) * per - 1)
            first = max(0, row_at_content(max(0.0, self.offset - MARGIN)) - 1)
            last = min(self.rows - 1, row_at_content(max(0.0, self.offset + self.width() - MARGIN)) + 1)
            return first, last

        def _colors(self):
            from calibre_plugins.calibre_skins.skins import mix
            t = self.tokens or {}
            window = t.get('window', '#f0ece0')
            text = t.get('text', '#333333')
            dark = t.get('mode') == 'dark'
            bg = self.opts.get('bg', 'dark')
            if bg == 'dark':
                back, back2, wood = '#2a221c', '#15110d', '#4a3526'
            elif bg == 'wood':
                back, back2, wood = '#e9dcc4', '#d6c2a0', '#a57a52'
            else:
                wood = '#6a4a30' if dark else '#a57a52'
                back = mix(window, '#000000', 0.10 if dark else 0.04)
                back2 = mix(window, text, 0.10)
            return dict(back=back, back2=back2,
                        wood=wood, wood2=mix(wood, '#000000', 0.35),
                        accent=t.get('accent', '#3c64d8'),
                        muted='#bbbbbb' if bg == 'dark' else t.get('muted', '#888888'))

        def paintEvent(self, ev):
            c = self._colors()
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            w, h = self.width(), self.height()
            bg = QLinearGradient(0, 0, 0, h)
            bg.setColorAt(0.0, QColor(c['back']))
            bg.setColorAt(1.0, QColor(c['back2']))
            p.fillRect(self.rect(), bg)
            if self.rows == 0:
                p.setPen(QColor(c['muted']))
                p.drawText(self.rect(), int(Qt.AlignmentFlag.AlignCenter), _('No books to show'))
                p.end()
                return
            first, last = self._visible_rows()
            opened = []
            for row in range(first, last + 1):
                raised = 10 if row == self.current_row else 0
                if self.open_t.get(row, 0.0) > 0:
                    opened.append(row)
                    continue
                r, bid = self._spine_rect(row, raised)
                if bid is None:
                    continue
                pm = self._spine_pixmap(row, r.width(), r.height())
                path = self._spine_path(r)
                p.save()
                p.setClipPath(path)
                if pm is None:
                    p.fillRect(r, QColor(_PLAIN[_hash(bid) % len(_PLAIN)]))
                else:
                    p.drawPixmap(r.topLeft(), pm)
                p.restore()
                if row == self.current_row:
                    p.setPen(QPen(QColor(c['accent']), 2))
                    p.setBrush(Qt.BrushStyle.NoBrush)
                    p.drawPath(self._spine_path(r.adjusted(1, 1, -1, -1)))
                self._paint_status(p, r, bid)
            # the boards
            multi, per, line_h = self._layout()
            if multi:
                lines = []
                l0 = int(self.offset // line_h)
                l1 = int((self.offset + h) // line_h)
                for line in range(l0, l1 + 1):
                    top = line * line_h + line_h - SHELF_H - self.offset
                    lines.append(top)
            else:
                lines = [h - SHELF_H]
            for top in lines:
                board = QRectF(0, top, w, SHELF_H)
                g = QLinearGradient(0, board.top(), 0, board.bottom())
                g.setColorAt(0.0, QColor(c['wood']))
                g.setColorAt(1.0, QColor(c['wood2']))
                p.fillRect(board, g)
                p.fillRect(QRectF(0, board.top(), w, 1), QColor(255, 255, 255, 60))
            # opened covers on top of everything, so a larger one can reach
            # over the neighbouring shelf
            for row in opened:
                self._paint_front(p, row, c)
            # scroll position
            mx = self._max_offset()
            if mx > 0:
                br = self._bar_rect()
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(255, 255, 255, 40))
                p.drawRoundedRect(br, 3, 3)
                p.setBrush(QColor(255, 255, 255, 150))
                if multi:
                    th = max(30.0, br.height() * h / (mx + h))
                    y = br.y() + (br.height() - th) * (self.offset / mx)
                    p.drawRoundedRect(QRectF(br.x(), y, br.width(), th), 3, 3)
                else:
                    tw = max(30.0, br.width() * w / (mx + w))
                    x = br.x() + (br.width() - tw) * (self.offset / mx)
                    p.drawRoundedRect(QRectF(x, br.y(), tw, br.height()), 3, 3)
            if self.opts.get('rounded'):
                from qt.core import QPainterPath
                rad = float(self.opts.get('radius', 10))
                outer = QPainterPath()
                outer.addRect(QRectF(self.rect()))
                inner = QPainterPath()
                inner.addRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), rad, rad)
                p.fillPath(outer.subtracted(inner), QColor(self.opts.get('outer') or c['back']))
            p.end()

    return SpineShelf


_CLS = None


def shelf_class():
    global _CLS
    if _CLS is None:
        _CLS = _make_class()
    return _CLS
