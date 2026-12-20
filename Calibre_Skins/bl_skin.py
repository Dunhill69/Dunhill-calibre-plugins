#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Make-up for calibre's book list.

* soft selection: an accent tint with normal text instead of a solid block;
* clean header: muted, semibold titles, no vertical separators, accent sort
  arrows, quiet row numbers;
* a transparent overlay (it ignores the mouse) paints a band over the whole
  hovered row -- Qt only knows how to highlight the hovered cell -- and an
  accent bar on the left of the selected rows.

The overlay is a child of the view, not of its viewport, so scrolling does not
move it. It is applied to the main list and to the pinned-columns view.
Everything is reversible; calibre's preferences are not touched.
Written against calibre 9.x (gui2/library/views.py).
"""

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

try:
    load_translations()
except NameError:
    pass

BL_MARK_BEGIN = '/* >>> Calibre Skins BL >>> */'
BL_MARK_END = '/* <<< Calibre Skins BL <<< */'


def _strip(qss):
    qss = qss or ''
    while BL_MARK_BEGIN in qss:
        a = qss.index(BL_MARK_BEGIN)
        b = qss.find(BL_MARK_END, a)
        b = len(qss) if b < 0 else b + len(BL_MARK_END)
        qss = qss[:a] + qss[b:]
    return qss.strip()


def two_lines(text):
    """'Archivos Extra' -> 'Archivos\nExtra'; the break goes where the two
    halves are most even. Single words are left alone."""
    if not isinstance(text, str):
        return text
    words = text.split()
    if len(words) < 2 or '\n' in text:
        return text
    best, best_i = None, 1
    for i in range(1, len(words)):
        a, b = ' '.join(words[:i]), ' '.join(words[i:])
        score = max(len(a), len(b))
        if best is None or score < best:
            best, best_i = score, i
    return ' '.join(words[:best_i]) + '\n' + ' '.join(words[best_i:])


# Column title pills: vertical/horizontal margin, vertical padding, left
# padding and corner radius.
PILL_SIZES = {
    'small': dict(mv=6, mh=4, pv=1, pl=9, r=9),
    'normal': dict(mv=4, mh=2, pv=3, pl=12, r=11),
    'large': dict(mv=2, mh=1, pv=7, pl=14, r=14),
}


def list_sheet(t, o):
    from calibre_plugins.calibre_skins.skins import glyph, mix
    v = dict(t)
    v.setdefault('select_rgb', t.get('accent_rgb', '0,0,0'))
    v['soft_border'] = mix(t['base'], t['text'], 0.08)
    parts = [BL_MARK_BEGIN, '''
QTableView { gridline-color: %(soft_border)s; outline: 0; }
''' % v]
    if o.get('round_rows'):
        # calibre's square selection is made invisible: the overlay draws
        # rounded bands instead. A small inner margin keeps the rows off the
        # rounded border of the box.
        parts.append('''
QTableView {
    selection-background-color: transparent;
    selection-color: %(text)s;
    padding: 0px 4px 4px 4px;
}
QTableView::item:selected { background: transparent; color: %(text)s; }
''' % v)
    elif o['soft_selection']:
        parts.append('''
QTableView {
    selection-background-color: rgba(%(select_rgb)s, 70);
    selection-color: %(text)s;
}
QTableView::item:selected { background: rgba(%(select_rgb)s, 70); color: %(text)s; }
''' % v)
    header = o.get('header', 'pills')
    if header in ('clean', 'pills'):
        up = glyph('up', t['accent'], 10)
        down = glyph('down', t['accent'], 10)
        # Arrows sit inside the pill, centred in its height, away from the
        # rounded edge; the section reserves room for them on the right.
        v['arrow_right'] = 12 if header == 'pills' else 6
        v['arrows'] = ('''
QHeaderView::up-arrow, QHeaderView::down-arrow {
    width: 9px; height: 9px;
    subcontrol-origin: padding; subcontrol-position: center right;
    right: %%(arrow_right)dpx;
}
QHeaderView::up-arrow { image: url("%s"); }
QHeaderView::down-arrow { image: url("%s"); }
''' % (up, down)) % v if up and down else ''
        v['pill'] = mix(t['base'], t['text'], 0.06)
        ps = PILL_SIZES.get(o.get('pill_size', 'normal'), PILL_SIZES['normal'])
        v['pill_r'] = ps['r']
        v['pill_m'] = '%dpx %dpx' % (ps['mv'], ps['mh'])
        v['pill_p'] = '%dpx 24px %dpx %dpx' % (ps['pv'], ps['pv'], ps['pl'])
        if header == 'clean':
            parts.append('''
QHeaderView::section:horizontal {
    background: %(base)s; color: %(muted)s; font-weight: 600;
    border: none; border-bottom: 1px solid %(border)s;
    padding: 5px 18px 5px 8px;
}
QHeaderView::section:horizontal:hover { background: %(hover)s; color: %(text)s; }
''' % v)
        else:
            parts.append('''
QHeaderView:horizontal { background: %(base)s; border: none;
    border-bottom: 1px solid %(border)s; }
QHeaderView::section:horizontal {
    background: %(pill)s; color: %(muted)s; font-weight: 600;
    border: none; border-radius: %(pill_r)dpx;
    margin: %(pill_m)s; padding: %(pill_p)s;
}
QHeaderView::section:horizontal:hover { background: %(hover)s; color: %(text)s; }
''' % v)
        parts.append('''
QHeaderView::section:vertical {
    background: transparent; color: %(faint)s;
    border: none; border-right: 1px solid %(soft_border)s;
    padding: 0 6px;
}
QTableCornerButton::section { background: %(base)s; border: none;
    border-bottom: 1px solid %(border)s; }
%(arrows)s''' % v)
    parts.append(BL_MARK_END)
    return '\n'.join(parts)


def paint_round_rows(p, view, model, w, h, tk, hover, bar, glass=False):
    """Selected rows as rounded bands in the palette's selection colour, the
    hovered row as a softer one, and the accent bar inside the band."""
    from qt.core import QColor, QLinearGradient, QModelIndex, QPainter, QPen, QRadialGradient, QRectF, Qt
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setPen(Qt.PenStyle.NoPen)
    sm = view.selectionModel()
    first = view.rowAt(0)
    last = view.rowAt(h - 1)
    if first < 0:
        first = 0
    if last < 0:
        last = model.rowCount(QModelIndex()) - 1
    if last - first > 2000:
        return
    root = view.rootIndex()
    sel_rgb = tk.get('select_rgb') or tk.get('accent_rgb', '0,0,0')
    sel = QColor(*[int(x) for x in sel_rgb.split(',')])
    sel.setAlpha(85)
    hov = QColor(tk['accent'])
    hov.setAlpha(26)
    acc = QColor(tk['accent'])
    for row in range(first, last + 1):
        selected = sm is not None and sm.isRowSelected(row, root)
        if not selected and row != hover:
            continue
        y = view.rowViewportPosition(row)
        rh = view.rowHeight(row)
        r = QRectF(2, y + 1, w - 4, rh - 2)
        rad = min(10.0, r.height() / 2.0)
        if glass and selected:
            _glass_band(p, r, rad, sel, tk)
        else:
            p.setBrush(sel if selected else hov)
            p.drawRoundedRect(r, rad, rad)
        if selected and bar:
            # a short, soft mark: a full-height bar read like a text cursor
            acc.setAlpha(140)
            p.setBrush(acc)
            bh = max(4.0, r.height() * 0.45)
            p.drawRoundedRect(QRectF(r.x() + 4, r.center().y() - bh / 2.0, 2.5, bh), 1.25, 1.25)


def _wants_glass(skin, key):
    mode = skin.get(key, 'auto')
    if mode == 'glass':
        return True
    if mode == 'flat':
        return False
    return skin.get('button_style') == 'glass'


def _glass_band(p, r, rad, sel, tk):
    """A selected row as a strip of glass: the palette's selection colour,
    lit from the top, a bright rim fading downwards and a glow at the foot."""
    from qt.core import QColor, QLinearGradient, QPen, QRadialGradient, Qt
    light = tk.get('mode') == 'light'
    top, bottom = QColor(sel), QColor(sel)
    top.setAlpha(70)
    bottom.setAlpha(105)
    g = QLinearGradient(r.topLeft(), r.bottomLeft())
    g.setColorAt(0, top)
    g.setColorAt(1, bottom)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(g)
    p.drawRoundedRect(r, rad, rad)
    # sheen on the upper half
    sheen = QLinearGradient(r.topLeft(), r.bottomLeft())
    sheen.setColorAt(0, QColor(255, 255, 255, 120 if light else 60))
    sheen.setColorAt(0.5, QColor(255, 255, 255, 0))
    p.setBrush(sheen)
    p.drawRoundedRect(r, rad, rad)
    # glow at the foot
    c = r.center()
    glow = QRadialGradient(c.x(), r.bottom() + 2, r.width() * 0.28)
    glow.setColorAt(0, QColor(255, 255, 255, 150 if light else 80))
    glow.setColorAt(1, QColor(255, 255, 255, 0))
    p.save()
    p.setClipRect(r)
    p.setBrush(glow)
    p.drawRoundedRect(r, rad, rad)
    p.restore()
    # rim
    rim = QLinearGradient(r.topLeft(), r.bottomLeft())
    rim.setColorAt(0, QColor(255, 255, 255, 230 if light else 130))
    rim.setColorAt(1, QColor(255, 255, 255, 50 if light else 25))
    pen = QPen(rim, 1.2)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRoundedRect(r.adjusted(0.6, 0.6, -0.6, -0.6), rad, rad)
    p.setPen(Qt.PenStyle.NoPen)


def _make_overlay_class():
    from qt.core import QColor, QEvent, QModelIndex, QPainter, QRectF, Qt, QWidget

    class RowOverlay(QWidget):

        def __init__(self, view, skin):
            QWidget.__init__(self, view)
            self.view, self.skin = view, skin
            self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
            self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
            self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self.draw_bar = True
            vp = view.viewport()
            vp.installEventFilter(self)
            view.installEventFilter(self)
            self._had_tracking = vp.hasMouseTracking()
            vp.setMouseTracking(True)
            view.verticalScrollBar().valueChanged.connect(self.update)
            view.horizontalScrollBar().valueChanged.connect(self.update)
            self._connect_selection()
            self.sync_geometry()
            self.show()

        def _connect_selection(self):
            sm = self.view.selectionModel()
            if sm is not None and getattr(self, '_sm', None) is not sm:
                self._sm = sm
                sm.selectionChanged.connect(self.update)
                sm.currentChanged.connect(self.update)

        def sync_geometry(self):
            self.setGeometry(self.view.viewport().geometry())
            self.raise_()

        def detach(self):
            try:
                vp = self.view.viewport()
                vp.removeEventFilter(self)
                self.view.removeEventFilter(self)
                vp.setMouseTracking(self._had_tracking)
                self.view.verticalScrollBar().valueChanged.disconnect(self.update)
                self.view.horizontalScrollBar().valueChanged.disconnect(self.update)
            except Exception:
                pass

        def eventFilter(self, obj, ev):
            t = ev.type()
            if obj is self.view:
                if t in (QEvent.Type.Resize, QEvent.Type.Show, QEvent.Type.LayoutRequest):
                    self.sync_geometry()
            else:   # viewport
                if t == QEvent.Type.MouseMove:
                    row = self.view.rowAt(int(ev.position().y()))
                    self.skin.set_hover(row)
                elif t in (QEvent.Type.Leave, QEvent.Type.HoverLeave):
                    self.skin.set_hover(-1)
                elif t == QEvent.Type.Resize:
                    self.sync_geometry()
            return False

        def paintEvent(self, ev):
            o, tk = self.skin.opts, self.skin.tokens
            if not o or not tk:
                return
            view = self.view
            model = view.model()
            if model is None or model.rowCount(QModelIndex()) == 0:
                return
            self._connect_selection()
            p = QPainter(self)
            w = self.width()
            hover = self.skin.hover_row
            if o.get('round_rows'):
                paint_round_rows(p, view, model, w, self.height(), tk, hover if o['hover'] else -1,
                                 o['accent_bar'] and self.draw_bar, glass=o.get('glass', False))
                p.end()
                return
            if o['hover'] and hover >= 0:
                y = view.rowViewportPosition(hover)
                h = view.rowHeight(hover)
                if y + h >= 0 and y <= self.height():
                    c = QColor(tk['accent'])
                    c.setAlpha(26)
                    p.fillRect(QRectF(0, y, w, h), c)
            if o['accent_bar'] and self.draw_bar:
                sm = view.selectionModel()
                first = view.rowAt(0)
                last = view.rowAt(self.height() - 1)
                if first < 0:
                    first = 0
                if last < 0:
                    last = model.rowCount(QModelIndex()) - 1
                if sm is not None and last - first < 2000:
                    c = QColor(tk['accent'])
                    for row in range(first, last + 1):
                        if sm.isRowSelected(row, view.rootIndex()):
                            y = view.rowViewportPosition(row)
                            p.fillRect(QRectF(0, y, 3, view.rowHeight(row)), c)
            p.end()

    return RowOverlay


def _make_header_overlay_class():
    from qt.core import QColor, QEvent, QPainter, QRectF, Qt, QWidget

    class SortedPillOverlay(QWidget):
        """Tints the pill of the column the list is sorted by."""

        def __init__(self, header, skin):
            QWidget.__init__(self, header)
            self.header, self.skin = header, skin
            self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
            self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
            self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            header.installEventFilter(self)
            for sig in (header.sectionResized, header.sectionMoved,
                        header.sortIndicatorChanged, header.geometriesChanged):
                try:
                    sig.connect(self._refresh)
                except Exception:
                    pass
            view = header.parent()
            try:
                view.horizontalScrollBar().valueChanged.connect(self._refresh)
            except Exception:
                pass
            self.sync_geometry()
            self.show()

        def _refresh(self, *args):
            self.sync_geometry()
            self.update()

        def sync_geometry(self):
            self.setGeometry(self.header.rect())
            self.raise_()

        def detach(self):
            try:
                self.header.removeEventFilter(self)
            except Exception:
                pass

        def eventFilter(self, obj, ev):
            if ev.type() in (QEvent.Type.Resize, QEvent.Type.Show):
                self.sync_geometry()
            return False

        def paintEvent(self, ev):
            o, tk = self.skin.opts, self.skin.tokens
            h = self.header
            if not o or not tk or o.get('header') != 'pills' or not h.isSortIndicatorShown():
                return
            sec = h.sortIndicatorSection()
            if sec < 0 or h.isSectionHidden(sec):
                return
            x = h.sectionViewportPosition(sec)
            w = h.sectionSize(sec)
            if x + w < 0 or x > self.width():
                return
            # same box as the stylesheet's margins
            ps = PILL_SIZES.get(o.get('pill_size', 'normal'), PILL_SIZES['normal'])
            mv, mh, rad = ps['mv'], ps['mh'], ps['r']
            r = QRectF(x + mh, mv, max(0, w - 2 * mh), max(0, self.height() - 2 * mv))
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            fill = QColor(tk['accent'])
            fill.setAlpha(55)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(fill)
            p.drawRoundedRect(r, rad, rad)
            edge = QColor(tk['accent'])
            edge.setAlpha(160)
            p.setPen(edge)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), rad, rad)
            p.end()

    return SortedPillOverlay


_ALIGNED = {}


def _aligned_header_class(base):
    """Subclass of calibre's HeaderView that draws the column titles with the
    alignment chosen in the skin. calibre always centres them; this paints
    the section the same way, only with another text alignment. Used by
    switching the header's class, and switched back on removal."""
    if base in _ALIGNED:
        return _ALIGNED[base]
    from qt.core import QStyle, QStyleOptionHeader, Qt

    class CSAlignedHeader(base):
        def paintSection(self, painter, rect, logicalIndex):
            align = getattr(self, '_cskins_align', None)
            if align is None or self.orientation() != Qt.Orientation.Horizontal:
                return base.paintSection(self, painter, rect, logicalIndex)
            opt = QStyleOptionHeader()
            self.initStyleOption(opt)
            opt.rect = rect
            opt.section = logicalIndex
            opt.orientation = self.orientation()
            opt.textAlignment = align | Qt.AlignmentFlag.AlignVCenter
            fm = getattr(self, 'fm', None) or self.fontMetrics()
            opt.fontMetrics = fm
            model = self.parent().model()
            style = self.style()
            margin = 2 * style.pixelMetric(QStyle.PixelMetric.PM_HeaderMargin, None, self)
            if self.isSortIndicatorShown() and self.sortIndicatorSection() == logicalIndex:
                opt.sortIndicator = (
                    QStyleOptionHeader.SortIndicator.SortDown
                    if self.sortIndicatorOrder() == Qt.SortOrder.AscendingOrder
                    else QStyleOptionHeader.SortIndicator.SortUp)
                margin += style.pixelMetric(QStyle.PixelMetric.PM_HeaderMarkSize, None, self)
            opt.text = str(model.headerData(logicalIndex, opt.orientation,
                                            Qt.ItemDataRole.DisplayRole) or '')
            # shorten every line with "..." when the column is too narrow, also
            # for titles on two lines (calibre does not shorten those)
            room = max(8, rect.width() - margin - getattr(self, '_cskins_pad', 30))
            opt.text = '\n'.join(fm.elidedText(line, Qt.TextElideMode.ElideRight, room)
                                  for line in opt.text.split('\n'))
            if self.isEnabled():
                opt.state |= QStyle.StateFlag.State_Enabled
                win = self.window()
                if win is not None and win.isActiveWindow():
                    opt.state |= QStyle.StateFlag.State_Active
                    if getattr(self, 'hover', -1) == logicalIndex:
                        opt.state |= QStyle.StateFlag.State_MouseOver
            painter.save()
            sm = self.selectionModel()
            font = getattr(self, 'current_font', None)
            if font is not None and sm is not None and sm.currentIndex().column() == logicalIndex:
                painter.setFont(font)
            style.drawControl(QStyle.ControlElement.CE_Header, opt, painter, self)
            painter.restore()

    _ALIGNED[base] = CSAlignedHeader
    return CSAlignedHeader


def _make_corner_class():
    from qt.core import QColor, QEvent, QPainter, QPainterPath, QPen, QRectF, Qt, QWidget

    class CornerOverlay(QWidget):
        """Rounded corners for the book list box: a transparent layer on top
        of calibre's book list (not of a splitter) that paints the corners in the colour
        around it and a thin rounded border. Clicks go through."""

        def __init__(self, target):
            QWidget.__init__(self, target)
            self.target = target
            self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
            self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
            self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self.outer = QColor('#ffffff')
            self.border = QColor('#cccccc')
            self.radius = 10
            target.installEventFilter(self)
            self.sync_geometry()
            self.show()

        def configure(self, outer, border, radius):
            self.outer, self.border, self.radius = QColor(outer), QColor(border), radius
            self.update()

        def sync_geometry(self):
            self.setGeometry(self.target.rect())
            self.raise_()

        def detach(self):
            try:
                self.target.removeEventFilter(self)
            except Exception:
                pass

        def eventFilter(self, obj, ev):
            if obj is self.target and ev.type() in (QEvent.Type.Resize, QEvent.Type.Show,
                                                    QEvent.Type.ChildAdded, QEvent.Type.LayoutRequest):
                self.sync_geometry()
            return False

        def paintEvent(self, ev):
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            r = QRectF(self.rect())
            inner = QPainterPath()
            inner.addRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), self.radius, self.radius)
            outer = QPainterPath()
            outer.addRect(r)
            p.fillPath(outer.subtracted(inner), self.outer)
            pen = QPen(self.border, 1)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(inner)
            p.end()

    return CornerOverlay


class BookListSkin(object):

    def __init__(self):
        self.gui = None
        self.tokens = None
        self.opts = None
        self.applied = False
        self.hover_row = -1
        self.overlays = []
        self.header_overlays = []
        self._cls = None
        self._hcls = None
        self._ccls = None
        self.corner = None

    def _views(self):
        lv = getattr(self.gui, 'library_view', None)
        if lv is None:
            return []
        out = [lv]
        pv = getattr(lv, 'pin_view', None)
        if pv is not None:
            out.append(pv)
        return out

    def apply(self, gui, tokens, skin):
        self.gui, self.tokens = gui, tokens
        self.opts = dict(style=skin.get('bl_style', 'card'),
                         soft_selection=skin.get('bl_soft_selection', True),
                         hover=skin.get('bl_hover', True),
                         accent_bar=skin.get('bl_accent_bar', True),
                         header=skin.get('bl_header', 'pills'),
                         two_line=skin.get('bl_two_line', True),
                         rounded=skin.get('bl_rounded', True),
                         round_rows=skin.get('bl_round_rows', True),
                         glass=_wants_glass(skin, 'bl_selection'),
                         pill_size=skin.get('bl_pill_size', 'normal'),
                         align=skin.get('bl_header_align', 'center'),
                         radius=min(int(skin.get('radius', 8)), 14) + 4,
                         grey=skin.get('window_bg') == 'grey')
        views = self._views()
        if not views:
            return
        if self.opts['style'] == 'calibre':
            self.remove()
            return
        sheet = list_sheet(tokens, self.opts)
        for v in views:
            try:
                v.setStyleSheet(_strip(v.styleSheet()) + '\n' + sheet)
            except Exception:
                import traceback
                traceback.print_exc()
        self.applied = True
        try:
            self._apply_overlays(views)
        except Exception:
            import traceback
            traceback.print_exc()
        try:
            self._apply_header_overlays(views)
        except Exception:
            import traceback
            traceback.print_exc()
        try:
            self._apply_two_line(views)
        except Exception:
            import traceback
            traceback.print_exc()
        try:
            self._apply_corners(views)
        except Exception:
            import traceback
            traceback.print_exc()
        try:
            self._apply_align(views)
        except Exception:
            import traceback
            traceback.print_exc()

    # -- title alignment

    def _apply_align(self, views):
        from qt.core import Qt
        flag = {'left': Qt.AlignmentFlag.AlignLeft,
                'right': Qt.AlignmentFlag.AlignRight}.get(self.opts.get('align'),
                                                          Qt.AlignmentFlag.AlignHCenter)
        if self.opts.get('header') == 'calibre':
            self._remove_align()
            return
        for v in views:
            h = v.horizontalHeader()
            if h is None:
                continue
            cls = type(h)
            if not getattr(cls, '_cskins_aligned', False):
                try:
                    sub = _aligned_header_class(cls)
                    sub._cskins_aligned = True
                    sub._cskins_base = cls
                    h.__class__ = sub
                except Exception:
                    import traceback
                    traceback.print_exc()
                    continue
            h._cskins_align = flag
            # room taken by the pill's or the clean header's padding
            if self.opts.get('header') == 'pills':
                ps = PILL_SIZES.get(self.opts.get('pill_size', 'normal'), PILL_SIZES['normal'])
                h._cskins_pad = ps['pl'] + 24 + 2 * ps['mh']
            else:
                h._cskins_pad = 26
            h.viewport().update()

    def _remove_align(self):
        for v in self._views():
            h = v.horizontalHeader()
            if h is None:
                continue
            cls = type(h)
            if getattr(cls, '_cskins_aligned', False):
                try:
                    h._cskins_align = None
                    h.__class__ = cls._cskins_base
                except Exception:
                    pass
                h.viewport().update()

    # -- rounded box

    def _apply_corners(self, views):
        if not self.opts['rounded']:
            self._remove_corners()
            return
        # On the book list itself: its container is a QSplitter, which would
        # take any child as one more pane (and give it room beside the list).
        target = views[0]
        if self._ccls is None:
            self._ccls = _make_corner_class()
        if self.corner is None or self.corner.target is not target:
            self._remove_corners()
            self.corner = self._ccls(target)
        t = self.tokens
        outer = t['window']
        if self.opts['grey']:
            from calibre_plugins.calibre_skins.skins import backdrop_color
            outer = backdrop_color(t)
        self.corner.configure(outer, t['border'], self.opts['radius'])
        self.corner.sync_geometry()

    def _remove_corners(self):
        c, self.corner = self.corner, None
        if c is not None:
            try:
                c.detach()
                c.hide()
                c.deleteLater()
            except Exception:
                pass

    # -- titles on two lines
    # calibre's HeaderView (Python) asks the model for the title both to size
    # the header and to paint each section, so a title with a line break is
    # measured and drawn on two lines. Eliding is switched off meanwhile,
    # otherwise calibre would squash the break into one elided line.

    def _apply_two_line(self, views):
        if not self.opts['two_line'] or self.opts['header'] == 'calibre':
            self._remove_two_line()
            return
        from qt.core import Qt
        model = views[0].model()
        if model is None:
            return
        if 'headerData' not in model.__dict__:
            orig = model.headerData

            def headerData(section, orientation, role=Qt.ItemDataRole.DisplayRole):
                val = orig(section, orientation, role)
                if (role == Qt.ItemDataRole.DisplayRole
                        and orientation == Qt.Orientation.Horizontal):
                    return two_lines(val)
                return val
            model.headerData = headerData
            self._two_line_model = model
        if not hasattr(self, '_saved_elide'):
            self._saved_elide = {}
        for v in views:
            h = v.horizontalHeader()
            if h is None:
                continue
            if id(h) not in self._saved_elide:
                self._saved_elide[id(h)] = (h, h.textElideMode())
            h.setTextElideMode(Qt.TextElideMode.ElideNone)
        self._header_changed(model)

    def _header_changed(self, model):
        from qt.core import QModelIndex, Qt
        try:
            n = model.columnCount(QModelIndex())
            if n > 0:
                model.headerDataChanged.emit(Qt.Orientation.Horizontal, 0, n - 1)
        except Exception:
            pass

    def _remove_two_line(self):
        model = getattr(self, '_two_line_model', None)
        if model is not None:
            try:
                if 'headerData' in model.__dict__:
                    del model.headerData
            except Exception:
                pass
            self._two_line_model = None
        for key, (h, mode) in list(getattr(self, '_saved_elide', {}).items()):
            try:
                h.setTextElideMode(mode)
            except Exception:
                pass
        self._saved_elide = {}
        if model is not None:
            self._header_changed(model)

    def _apply_header_overlays(self, views):
        if self.opts['header'] != 'pills':
            self._remove_header_overlays()
            return
        if self._hcls is None:
            self._hcls = _make_header_overlay_class()
        headers = [v.horizontalHeader() for v in views if v.horizontalHeader() is not None]
        have = {id(o.header) for o in self.header_overlays}
        if have != {id(h) for h in headers}:
            self._remove_header_overlays()
            self.header_overlays = [self._hcls(h, self) for h in headers]
        for o in self.header_overlays:
            o.sync_geometry()
            o.update()

    def _remove_header_overlays(self):
        for o in self.header_overlays:
            try:
                o.detach()
                o.hide()
                o.deleteLater()
            except Exception:
                pass
        self.header_overlays = []

    def _apply_overlays(self, views):
        want = self.opts['hover'] or self.opts['accent_bar'] or self.opts.get('round_rows')
        if not want:
            self._remove_overlays()
            return
        if self._cls is None:
            self._cls = _make_overlay_class()
        have = {id(o.view): o for o in self.overlays}
        if len(have) != len(views) or any(id(v) not in have for v in views):
            self._remove_overlays()
            self.overlays = [self._cls(v, self) for v in views]
        # the accent bar belongs to the leftmost visible view
        lv = views[0]
        pv = views[1] if len(views) > 1 else None
        for o in self.overlays:
            if pv is not None and pv.isVisible():
                o.draw_bar = o.view is pv
            else:
                o.draw_bar = o.view is lv
            o.sync_geometry()
            o.update()

    def set_hover(self, row):
        if row != self.hover_row:
            self.hover_row = row
            for o in self.overlays:
                o.update()

    def _remove_overlays(self):
        for o in self.overlays:
            try:
                o.detach()
                o.hide()
                o.deleteLater()
            except Exception:
                pass
        self.overlays = []
        self.hover_row = -1

    def remove(self):
        self._remove_overlays()
        self._remove_header_overlays()
        self._remove_corners()
        self._remove_align()
        self._remove_two_line()
        for v in self._views():
            try:
                v.setStyleSheet(_strip(v.styleSheet()))
            except Exception:
                pass
        self.applied = False


bl_skin = BookListSkin()
