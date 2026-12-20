#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Re-styles calibre's Tag browser: card look, title, find box on top, line
icons and counts next to the names.

Everything here is done on the live widgets and is fully reversible:

* calibre's own preferences (custom category icons, counts, padding) are
  never written; icons go into the model's in-memory icon dict only;
* the TagsView keeps calibre's widget stylesheet, our block is appended after
  it (and re-appended when calibre rebuilds it on palette changes);
* the delegate is wrapped through an instance attribute, so removing the
  attribute restores calibre's own method.

Written against calibre 9.x (gui2/tag_browser/view.py and ui.py).
"""

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

try:
    load_translations()
except NameError:
    pass

TB_MARK_BEGIN = '/* >>> Calibre Skins TB >>> */'
TB_MARK_END = '/* <<< Calibre Skins TB <<< */'
CARD_NAME = 'calibre_skins_tb_card'


def _strip(qss):
    qss = qss or ''
    while TB_MARK_BEGIN in qss:
        a = qss.index(TB_MARK_BEGIN)
        b = qss.find(TB_MARK_END, a)
        b = len(qss) if b < 0 else b + len(TB_MARK_END)
        qss = qss[:a] + qss[b:]
    return qss.strip()


# ------------------------------------------------------------------ line icons
# Our own simple glyphs on a 24x24 grid, drawn with a round pen.

def _glyph_ops(name):
    """Return a list of drawing operations for a glyph."""
    if name == 'user':
        return [('circle', 12, 8, 4), ('arc', 4, 13, 16, 16, 0, 180)]
    if name == 'layers':
        return [('poly', [(12, 3), (21, 8), (12, 13), (3, 8)], True),
                ('poly', [(3, 12), (12, 17), (21, 12)], False),
                ('poly', [(3, 16), (12, 21), (21, 16)], False)]
    if name == 'book':
        return [('rrect', 5, 3, 14, 18, 2), ('line', 9, 3, 9, 21)]
    if name == 'newspaper':
        return [('rrect', 3, 5, 18, 14, 2), ('line', 7, 9, 17, 9),
                ('line', 7, 13, 13, 13), ('line', 7, 16, 15, 16)]
    if name == 'rss':
        return [('dot', 6, 18, 1.6), ('arc', -4, 8, 20, 20, 0, 90),
                ('arc', -12, 0, 36, 36, 0, 90)]
    if name == 'tag':
        return [('poly', [(3, 3), (12, 3), (21, 12), (12, 21), (3, 12)], True),
                ('dot', 7.5, 7.5, 1.4)]
    if name == 'star':
        import math
        pts = []
        for i in range(10):
            r = 9.5 if i % 2 == 0 else 4.2
            a = math.radians(-90 + i * 36)
            pts.append((12 + r * math.cos(a), 12.6 + r * math.sin(a)))
        return [('poly', pts, True)]
    if name == 'globe':
        return [('circle', 12, 12, 9), ('ellipse', 12, 12, 4, 9),
                ('line', 3, 12, 21, 12)]
    if name == 'barcode':
        return [('line', 4, 6, 4, 18), ('line', 7, 6, 7, 18), ('line', 11, 6, 11, 18),
                ('line', 14, 6, 14, 18), ('line', 17, 6, 17, 18), ('line', 20, 6, 20, 18)]
    if name == 'search':
        return [('circle', 10.5, 10.5, 6.5), ('line', 15.5, 15.5, 21, 21)]
    if name == 'folder':
        return [('poly', [(3, 6), (9, 6), (11, 8), (21, 8), (21, 19), (3, 19)], True)]
    if name == 'text':
        return [('line', 4, 7, 20, 7), ('line', 4, 12, 16, 12), ('line', 4, 17, 12, 17)]
    if name == 'hash':
        return [('line', 10, 4, 8, 20), ('line', 16, 4, 14, 20),
                ('line', 4, 9, 20, 9), ('line', 4, 15, 20, 15)]
    if name == 'calendar':
        return [('rrect', 3, 5, 18, 16, 2), ('line', 3, 10, 21, 10),
                ('line', 8, 3, 8, 7), ('line', 16, 3, 16, 7)]
    if name == 'check':
        return [('rrect', 3, 3, 18, 18, 3), ('poly', [(8, 12), (11, 15), (16, 9)], False)]
    if name == 'comment':
        return [('rrect', 3, 4, 18, 13, 3), ('poly', [(8, 17), (8, 21), (12, 17)], False)]
    if name == 'list':
        return [('dot', 5, 7, 1.3), ('dot', 5, 12, 1.3), ('dot', 5, 17, 1.3),
                ('line', 9, 7, 20, 7), ('line', 9, 12, 20, 12), ('line', 9, 17, 20, 17)]
    if name == 'sigma':
        return [('poly', [(18, 5), (6, 5), (12, 12), (6, 19), (18, 19)], False)]
    # generic column
    return [('rrect', 3, 4, 18, 16, 2), ('line', 9, 4, 9, 20), ('line', 15, 4, 15, 20)]


BUILTIN_GLYPHS = {
    'authors': 'user', 'series': 'layers', 'formats': 'book',
    'publisher': 'newspaper', 'rating': 'star', 'news': 'rss', 'tags': 'tag',
    'languages': 'globe', 'identifiers': 'barcode', 'search': 'search',
    'search_folder': 'folder',
}

DATATYPE_GLYPHS = {
    'text': 'text', 'int': 'hash', 'float': 'hash', 'datetime': 'calendar',
    'bool': 'check', 'rating': 'star', 'series': 'layers', 'comments': 'comment',
    'enumeration': 'list', 'composite': 'sigma',
}


def glyph_for_key(key, field_metadata=None):
    if key in BUILTIN_GLYPHS:
        return BUILTIN_GLYPHS[key]
    if key.startswith('@'):
        return 'folder'
    if key.startswith('#') and field_metadata is not None:
        try:
            fm = field_metadata[key]
            if fm.get('is_multiple') and fm.get('datatype') == 'text':
                return 'tag'
            return DATATYPE_GLYPHS.get(fm.get('datatype'), 'column')
        except Exception:
            pass
    return 'column'


def _paint_glyph(pa, name, pen_color, fill=None, width=1.8):
    """Draw a glyph on a 24x24 grid. ``fill``: colour for the closed shapes
    (duotone), or None for outlines only."""
    from qt.core import (QColor, QPainterPath, QPen, QPointF, QPolygonF,
                         QRectF, Qt)
    col = QColor(pen_color)
    pen = QPen(col, width)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    pa.setPen(pen)
    brush = QColor(fill) if fill is not None else None
    pa.setBrush(brush if brush is not None else Qt.BrushStyle.NoBrush)
    for op in _glyph_ops(name):
        kind = op[0]
        if kind == 'circle':
            pa.drawEllipse(QPointF(op[1], op[2]), op[3], op[3])
        elif kind == 'ellipse':
            pa.save()
            pa.setBrush(Qt.BrushStyle.NoBrush)   # inner detail: outline only
            pa.drawEllipse(QPointF(op[1], op[2]), op[3], op[4])
            pa.restore()
        elif kind == 'dot':
            pa.save()
            pa.setPen(Qt.PenStyle.NoPen)
            pa.setBrush(col)
            pa.drawEllipse(QPointF(op[1], op[2]), op[3], op[3])
            pa.restore()
        elif kind == 'line':
            pa.drawLine(QPointF(op[1], op[2]), QPointF(op[3], op[4]))
        elif kind == 'rrect':
            pa.drawRoundedRect(QRectF(op[1], op[2], op[3], op[4]), op[5], op[5])
        elif kind == 'arc':
            path = QPainterPath()
            r = QRectF(op[1], op[2], op[3], op[4])
            path.arcMoveTo(r, op[5])
            path.arcTo(r, op[5], op[6])
            pa.save()
            pa.setBrush(Qt.BrushStyle.NoBrush)
            pa.drawPath(path)
            pa.restore()
        elif kind == 'poly':
            poly = QPolygonF([QPointF(x, y) for x, y in op[1]])
            if op[2]:
                pa.drawPolygon(poly)
            else:
                pa.save()
                pa.setBrush(Qt.BrushStyle.NoBrush)
                pa.drawPolyline(poly)
                pa.restore()


def _make_icon(size, painter_fn):
    from qt.core import QIcon, QPainter, QPixmap, QRectF, Qt
    icon = QIcon()
    for dpr in (1, 2):
        px = int(size * dpr)
        pm = QPixmap(px, px)
        pm.fill(Qt.GlobalColor.transparent)
        pa = QPainter(pm)
        pa.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        pa.scale(px / 24.0, px / 24.0)
        pa.setClipRect(QRectF(0, 0, 24, 24))
        painter_fn(pa)
        pa.end()
        pm.setDevicePixelRatio(dpr)
        icon.addPixmap(pm)
    return icon


def line_icon(name, color, size=20):
    """Thin line glyph (the original set)."""
    return _make_icon(size, lambda pa: _paint_glyph(pa, name, color))


def duotone_icon(name, color, accent=None, size=20):
    """Two tones: the outline in the text colour, the shapes filled with
    the accent colour."""
    from qt.core import QColor
    fill = QColor(accent or color)
    fill.setAlphaF(0.45)
    return _make_icon(size, lambda pa: _paint_glyph(pa, name, color, fill.name(QColor.NameFormat.HexArgb), 2.0))


# Colour of each badge, by glyph: muted tones that sit well together.
BADGE_COLORS = {
    'user': '#d9705f', 'layers': '#8a6fd1', 'book': '#3f8fd2', 'newspaper': '#d29a2f',
    'rss': '#e07b39', 'tag': '#3aa676', 'star': '#d4a017', 'globe': '#2f9fb3',
    'barcode': '#6b7a8f', 'search': '#5a7fd6', 'folder': '#c28a3e', 'text': '#7a8a5c',
    'hash': '#9a6fb0', 'calendar': '#d65c7a', 'check': '#4caf50', 'comment': '#4b9ed6',
    'list': '#8d7b68', 'sigma': '#6d8bb5', 'column': '#7d8590',
}


def badge_icon(name, dark=False, size=20):
    """White glyph on a rounded colour square."""
    from qt.core import QColor, QRectF, Qt
    base = BADGE_COLORS.get(name, '#7d8590')
    if dark:
        from calibre_plugins.calibre_skins.skins import mix
        base = mix(base, '#000000', 0.12)

    def paint(pa):
        pa.setPen(Qt.PenStyle.NoPen)
        pa.setBrush(QColor(base))
        pa.drawRoundedRect(QRectF(1, 1, 22, 22), 6, 6)
        pa.save()
        pa.translate(12, 12)
        pa.scale(0.66, 0.66)
        pa.translate(-12, -12)
        _paint_glyph(pa, name, '#ffffff', None, 2.3)
        pa.restore()
    return _make_icon(size, paint)


def category_icon(name, color, icon_set='line', dark=False, size=20, accent=None):
    if icon_set == 'duotone':
        return duotone_icon(name, color, accent, size)
    if icon_set == 'badge':
        return badge_icon(name, dark, size)
    return line_icon(name, color, size)


# ------------------------------------------------------------------ inline counts


def _wants_glass(skin, key):
    """Glass selection: chosen in the Views tab, or following the base shape."""
    mode = skin.get(key, 'auto')
    if mode == 'glass':
        return True
    if mode == 'flat':
        return False
    return skin.get('button_style') == 'glass'

class _InlineCountIndex(object):
    """Stands in for a QModelIndex inside TagDelegate.draw_text, which only
    asks it for the display text and the count: the count moves into the
    text ("Authors (463)") and the right-hand count is left empty."""

    def __init__(self, index, show):
        self._index = index
        self._show = show

    def data(self, role):
        from qt.core import Qt
        from calibre.gui2.tag_browser.model import COUNT_ROLE
        if role == Qt.ItemDataRole.DisplayRole:
            text = self._index.data(role)
            if self._show:
                count = self._index.data(COUNT_ROLE)
                if count not in (None, ''):
                    return '%s (%s)' % (text, count)
            return text
        if role == COUNT_ROLE:
            return ''
        return self._index.data(role)

    def __getattr__(self, name):
        return getattr(self._index, name)


class _PillSpaceIndex(object):
    """Makes calibre reserve room on the right for the pill: the count is
    replaced by invisible em spaces, then the pill is painted over them."""

    def __init__(self, index, count):
        self._index = index
        self._spaces = '\u2003' * (len(count) + 2)

    def data(self, role):
        from calibre.gui2.tag_browser.model import COUNT_ROLE
        if role == COUNT_ROLE:
            return self._spaces
        return self._index.data(role)

    def __getattr__(self, name):
        return getattr(self._index, name)


DENSITY_PADDING = {'compact': 1, 'normal': 3, 'comfortable': 6}


# ------------------------------------------------------------------ the skin

class TagBrowserSkin(object):

    def __init__(self):
        self.gui = None
        self.opts = None
        self.tokens = None
        self.applied = False
        self._saved_icons = {}       # key -> original QIcon (or None)
        self._title = None
        self._saved_margins = None
        self._saved_placeholder = None
        self._bar_moved = False
        self._connected = False

    # -- helpers to reach calibre's widgets safely

    def _parts(self):
        gui = self.gui
        tbw = getattr(gui, 'tb_widget', None)
        tv = getattr(gui, 'tags_view', None)
        return tbw, tv

    # -- public

    def apply(self, gui, tokens, skin):
        self.gui = gui
        self.tokens = tokens
        self.opts = dict(style=skin.get('tb_style', 'card'),
                         icons=skin.get('tb_icons', True),
                         icon_set=skin.get('tb_icon_set', 'line'),
                         counts=skin.get('tb_counts', 'inline'),
                         density=skin.get('tb_density', 'normal'),
                         accent_bar=skin.get('tb_accent_bar', True),
                         arrows=skin.get('tb_arrows', True),
                         glass=_wants_glass(skin, 'tb_selection'),
                         find_top=skin.get('tb_find_top', True),
                         title=skin.get('tb_title', True),
                         radius=min(int(skin.get('radius', 8)), 14),
                         room=tokens)
        tbw, tv = self._parts()
        if tbw is None or tv is None:
            return
        if self.opts['style'] == 'calibre':
            self.remove()
            return
        self._connect_once(tv)
        for step in (self._apply_card, self._apply_layout, self._apply_delegate,
                     self._apply_icons, self._apply_text_color):
            try:
                step(tbw, tv)
            except Exception:
                import traceback
                traceback.print_exc()
        self.applied = True

    def remove(self):
        tbw, tv = self._parts()
        if tbw is None or tv is None:
            self.applied = False
            return
        for step in (self._remove_text_color, self._remove_icons, self._remove_delegate,
                     self._remove_layout, self._remove_card):
            try:
                step(tbw, tv)
            except Exception:
                import traceback
                traceback.print_exc()
        self.applied = False

    def library_changed(self):
        """New library: new custom columns may need icons."""
        if self.applied:
            tbw, tv = self._parts()
            if tv is not None:
                try:
                    self._apply_icons(tbw, tv)
                except Exception:
                    import traceback
                    traceback.print_exc()

    # -- card (stylesheets)

    def _tv_sheet(self):
        t = self.tokens
        o = self.opts
        r = o['radius']
        from qt.core import QApplication
        dark_app = bool(getattr(QApplication.instance(), 'is_dark_theme', False))
        # calibre paints hovered text black when the app is dark, so the hover
        # background must stay light in that case.
        from calibre_plugins.calibre_skins.skins import mix, glyph
        hover = mix(t['accent'], '#ffffff', 0.62) if dark_app else 'rgba(%s, 40)' % t['accent_rgb']
        pad = DENSITY_PADDING.get(o['density'], 3)
        ri = max(3, r - 3)
        parts = [TB_MARK_BEGIN, """
QTreeView {
    background: transparent; color: %(text)s; border: none;
    padding: 2px 0;
}
QTreeView::item {
    border: none; border-radius: %(ri)dpx;
    padding-top: %(pad)dpx; padding-bottom: %(pad)dpx;
}
QTreeView::item:hover { background: %(hover)s; border: none; }
QTreeView::item:selected { background: rgba(%(arg)s, 70); color: %(text)s; }
""" % dict(text=t['text'], ri=ri, pad=pad, hover=hover, arg=t['accent_rgb'])]
        if o.get('glass'):
            # the selection as a strip of glass, like in the book list, in the
            # palette's selection colour
            from calibre_plugins.calibre_skins.skins import glass_tokens, _rgb
            g = glass_tokens(t)
            sel = '%d,%d,%d' % _rgb(t.get('select') or t['accent'])
            light = t['mode'] == 'light'
            parts.append("""
QTreeView::item:selected {
    color: %(text)s;
    background: qlinearradial;
    border: 1px solid;
    border-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 %(rim_t)s, stop:1 %(rim_b)s);
}
""".replace('qlinearradial', (
                'qradialgradient(cx:0.5, cy:1.3, radius:1.1, fx:0.5, fy:1.05, '
                'stop:0 rgba(255,255,255,%(glow)d), stop:0.35 rgba(%(sel)s,115), '
                'stop:0.7 rgba(%(sel)s,80), stop:1 rgba(255,255,255,%(sheen)d))')) % dict(
                text=t['text'], sel=sel, glow=170 if light else 80, sheen=150 if light else 50,
                rim_t='rgba(255,255,255,%d)' % (235 if light else 130),
                rim_b='rgba(255,255,255,%d)' % (60 if light else 25)))
        if o.get('glass'):
            # the band under the mouse is what you see most in the Tag browser:
            # the same glass as the book list selection, a little softer. The
            # hovered text keeps its colour (see _apply_text_color)
            from calibre_plugins.calibre_skins.skins import _rgb as _rgb2
            sel2 = '%d,%d,%d' % _rgb2(t.get('select') or t['accent'])
            light2 = t['mode'] == 'light'
            parts.append("""
QTreeView::item:hover:!selected {
    color: %(text)s;
    background: qradialgradient(cx:0.5, cy:1.3, radius:1.1, fx:0.5, fy:1.05,
        stop:0 rgba(255,255,255,%(glow)d), stop:0.35 rgba(%(sel)s,95),
        stop:0.7 rgba(%(sel)s,65), stop:1 rgba(255,255,255,%(sheen)d));
    border: 1px solid;
    border-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgba(255,255,255,%(rim)d),
        stop:1 rgba(255,255,255,%(rimb)d));
}
""" % dict(text=t['text'], sel=sel2, glow=140 if light2 else 60, sheen=130 if light2 else 40,
               rim=220 if light2 else 110, rimb=50 if light2 else 20))
        if o['accent_bar']:
            parts.append("""
QTreeView::item:selected {
    border-left: 3px solid %(acc)s;
    border-top-left-radius: 0; border-bottom-left-radius: 0;
}
""" % dict(acc=t['accent']))
        if o['arrows']:
            closed = glyph('right', t['muted'], 10)
            opened = glyph('down', t['muted'], 10)
            if closed and opened:
                parts.append("""
QTreeView::branch { background: transparent; border-image: none; }
QTreeView::branch:has-children:closed { image: url("%s"); }
QTreeView::branch:has-children:open { image: url("%s"); }
""" % (closed, opened))
        parts.append(TB_MARK_END)
        return '\n'.join(parts)

    def _card_sheet(self):
        t = self.tokens
        r = self.opts['radius']
        return '''
%(b)s
QFrame#%(name)s {
    background: %(base)s; border: 1px solid %(border)s; border-radius: %(r)dpx;
}
QFrame#%(name)s QLabel#calibre_skins_tb_title {
    color: %(text)s; font-weight: 600; padding: 2px 2px 4px 2px; background: transparent;
}
%(e)s''' % dict(b=TB_MARK_BEGIN, e=TB_MARK_END, name=CARD_NAME, base=t['base'],
                border=t['border'], r=r, text=t['text'])

    def _apply_card(self, tbw, tv):
        if tbw.objectName() != CARD_NAME:
            self._saved_object_name = tbw.objectName()
            tbw.setObjectName(CARD_NAME)
        tbw.setStyleSheet(_strip(tbw.styleSheet()) + '\n' + self._card_sheet())
        self._refresh_tv_sheet()
        if self._saved_margins is None:
            m = tbw.layout().contentsMargins()
            self._saved_margins = (m.left(), m.top(), m.right(), m.bottom())
        tbw.layout().setContentsMargins(10, 8, 6, 8)

    def _refresh_tv_sheet(self):
        tbw, tv = self._parts()
        if tv is None or self.tokens is None:
            return
        tv.setStyleSheet(_strip(tv.styleSheet()) + '\n' + self._tv_sheet())

    def _on_palette_changed(self, *args):
        # calibre has just rebuilt the TagsView sheet: put ours back.
        if self.applied:
            self._refresh_tv_sheet()

    def _remove_card(self, tbw, tv):
        tv.setStyleSheet(_strip(tv.styleSheet()))
        tbw.setStyleSheet(_strip(tbw.styleSheet()))
        if tbw.objectName() == CARD_NAME:
            tbw.setObjectName(getattr(self, '_saved_object_name', '') or '')
        if self._saved_margins is not None:
            tbw.layout().setContentsMargins(*self._saved_margins)
            self._saved_margins = None

    def _connect_once(self, tv):
        """calibre rebuilds the TagsView stylesheet on every palette change and
        whenever its look-and-feel preferences change; put ours back after."""
        if self._connected:
            return
        from qt.core import QApplication, Qt
        app = QApplication.instance()
        sig = getattr(app, 'palette_changed', None)
        if sig is not None:
            sig.connect(self._on_palette_changed, type=Qt.ConnectionType.QueuedConnection)
        orig = tv.set_style_sheet
        skin = self

        def set_style_sheet():
            orig()
            if skin.applied:
                skin._refresh_tv_sheet()
        tv.set_style_sheet = set_style_sheet
        self._connected = True

    # -- title + find box on top

    def _apply_layout(self, tbw, tv):
        from qt.core import QLabel
        lay = tbw.layout()
        bar = getattr(tbw, 'tb_bar', None)
        if self.opts['title']:
            if self._title is None:
                self._title = QLabel(_('Tag browser'), tbw)
                self._title.setObjectName('calibre_skins_tb_title')
                f = self._title.font()
                f.setPointSizeF(f.pointSizeF() * 1.08)
                self._title.setFont(f)
                lay.insertWidget(0, self._title)
        elif self._title is not None:
            self._drop_title(lay)
        if bar is not None:
            if self.opts['find_top']:
                if not self._bar_moved:
                    lay.removeWidget(bar)
                    lay.insertWidget(1 if self._title is not None else 0, bar)
                    self._bar_moved = True
                tsb = getattr(tbw, 'toggle_search_button', None)
                if tsb is not None and not tsb.isChecked():
                    # remember the user's choice: calibre saves this state in
                    # its own preferences when it closes
                    self._find_was_hidden = True
                    tsb.setChecked(True)
                le = tbw.item_search.lineEdit()
                if self._saved_placeholder is None:
                    self._saved_placeholder = le.placeholderText()
                le.setPlaceholderText(_('Find in Tag browser...'))
            elif self._bar_moved:
                self._restore_bar(tbw, lay, bar)

    def _drop_title(self, lay):
        lay.removeWidget(self._title)
        self._title.hide()
        self._title.deleteLater()
        self._title = None

    def restore_find_box(self):
        """Put the find box back as the user had it, so calibre saves the
        user's own choice and not the skin's."""
        if getattr(self, '_find_was_hidden', False):
            tbw, tv = self._parts()
            tsb = getattr(tbw, 'toggle_search_button', None) if tbw is not None else None
            if tsb is not None and tsb.isChecked():
                tsb.setChecked(False)
            self._find_was_hidden = False

    def _restore_bar(self, tbw, lay, bar):
        lay.removeWidget(bar)
        lay.addWidget(bar)
        self._bar_moved = False
        if self._saved_placeholder is not None:
            tbw.item_search.lineEdit().setPlaceholderText(self._saved_placeholder)
            self._saved_placeholder = None

    def _remove_layout(self, tbw, tv):
        self.restore_find_box()
        lay = tbw.layout()
        if self._title is not None:
            self._drop_title(lay)
        bar = getattr(tbw, 'tb_bar', None)
        if bar is not None and self._bar_moved:
            self._restore_bar(tbw, lay, bar)

    # -- counts next to the name

    def _apply_delegate(self, tbw, tv):
        d = tv.itemDelegate()
        if d is None or not hasattr(d, 'draw_text'):
            return
        if self.opts['counts'] == 'right':
            self._remove_delegate(tbw, tv)
            return
        if 'draw_text' not in d.__dict__:
            orig = d.draw_text
            skin = self

            def draw_text(style, painter, option, widget, index, item):
                mode = skin.opts['counts'] if skin.applied else 'right'
                try:
                    if mode in ('inline', 'pill') and item is not None:
                        cat = getattr(getattr(item, 'tag', None), 'category', '')
                        if item.type == item.TAG and cat == 'search':
                            mode = 'right'
                        elif mode == 'inline' and item.type == item.TAG and cat == 'rating':
                            mode = 'right'   # stars use their own font
                    else:
                        mode = 'right'
                except Exception:
                    mode = 'right'
                if mode == 'right':
                    return orig(style, painter, option, widget, index, item)
                from calibre.gui2 import gprefs
                from qt.core import QStyle
                hover = bool(option.state & QStyle.StateFlag.State_MouseOver)
                show = bool(gprefs['tag_browser_show_counts']) or hover
                if mode == 'inline':
                    return orig(style, painter, option, widget,
                                _InlineCountIndex(index, gprefs['tag_browser_show_counts']), item)
                # pill
                if not show:
                    return orig(style, painter, option, widget, index, item)
                from calibre.gui2.tag_browser.model import COUNT_ROLE
                count = index.data(COUNT_ROLE)
                if count in (None, ''):
                    return orig(style, painter, option, widget, index, item)
                count = str(count)
                ans = orig(style, painter, option, widget, _PillSpaceIndex(index, count), item)
                try:
                    skin._paint_pill(style, painter, option, widget, count)
                except Exception:
                    pass
                return ans

            d.draw_text = draw_text
        tv.viewport().update()

    def _paint_pill(self, style, painter, option, widget, count):
        from qt.core import QColor, QPainter, QRectF, QStyle, Qt
        t = self.tokens
        tr = style.subElementRect(QStyle.SubElement.SE_ItemViewItemText, option, widget)
        painter.save()
        painter.setFont(option.font)
        fm = painter.fontMetrics()
        w = fm.horizontalAdvance(count) + 12
        h = min(fm.height() + 2, tr.height())
        rect = QRectF(tr.right() - w, tr.center().y() - h / 2.0 + 0.5, w, h)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(Qt.PenStyle.NoPen)
        if self.opts.get('glass'):
            self._glass_pill(painter, rect, h / 2.0)
        else:
            bg = QColor(t['accent'])
            bg.setAlpha(55)
            painter.setBrush(bg)
            painter.drawRoundedRect(rect, h / 2.0, h / 2.0)
        painter.setPen(QColor(t['text']))
        painter.drawText(rect, int(Qt.AlignmentFlag.AlignCenter), count)
        painter.restore()

    def _glass_pill(self, painter, rect, rad):
        """A small glass bead for the count: tinted body lit from the top,
        bright rim fading downwards, a glow at the foot."""
        from qt.core import QColor, QLinearGradient, QPen, QRadialGradient, Qt
        t = self.tokens
        light = t['mode'] == 'light'
        top, bottom = QColor(t['accent']), QColor(t['accent'])
        top.setAlpha(30 if light else 40)
        bottom.setAlpha(70 if light else 80)
        g = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        g.setColorAt(0, top)
        g.setColorAt(1, bottom)
        painter.setBrush(g)
        painter.drawRoundedRect(rect, rad, rad)
        sheen = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        sheen.setColorAt(0, QColor(255, 255, 255, 110 if light else 55))
        sheen.setColorAt(0.55, QColor(255, 255, 255, 0))
        painter.setBrush(sheen)
        painter.drawRoundedRect(rect, rad, rad)
        c = rect.center()
        glow = QRadialGradient(c.x(), rect.bottom() + 1, rect.width() * 0.45)
        glow.setColorAt(0, QColor(255, 255, 255, 140 if light else 70))
        glow.setColorAt(1, QColor(255, 255, 255, 0))
        painter.setBrush(glow)
        painter.drawRoundedRect(rect, rad, rad)
        rim = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        rim.setColorAt(0, QColor(255, 255, 255, 230 if light else 150))
        rim.setColorAt(1, QColor(255, 255, 255, 60 if light else 35))
        painter.setPen(QPen(rim, 1.0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), rad, rad)
        painter.setPen(Qt.PenStyle.NoPen)

    def _apply_text_color(self, tbw, tv):
        """With a glass hover band in the selection colour, the hovered text
        keeps the normal text colour. calibre turns it black in a dark theme
        (made for its own light hover band), which would not read on a dark
        glass band. Only this delegate instance is touched; removed with the
        skin."""
        d = tv.itemDelegate()
        if d is None or not hasattr(d, 'text_color'):
            return
        if not self.opts.get('glass'):
            self._remove_text_color(tbw, tv)
            return
        if 'text_color' not in d.__dict__:
            from qt.core import QPalette

            def text_color(hover, palette):
                return palette.color(QPalette.ColorRole.WindowText)
            d.text_color = text_color
            tv.viewport().update()

    def _remove_text_color(self, tbw, tv):
        d = tv.itemDelegate()
        if d is not None and 'text_color' in d.__dict__:
            del d.text_color
            tv.viewport().update()

    def _remove_delegate(self, tbw, tv):
        d = tv.itemDelegate()
        if d is not None and 'draw_text' in d.__dict__:
            del d.draw_text
            tv.viewport().update()

    # -- line icons

    def _apply_icons(self, tbw, tv):
        if not self.opts['icons']:
            self._remove_icons(tbw, tv)
            return
        model = getattr(tv, '_model', None)
        if model is None:
            return
        icons = model.category_custom_icons
        user_icons = {}
        try:
            user_icons = model.prefs['tags_browser_category_icons'] or {}
        except Exception:
            pass
        fm = None
        try:
            fm = self.gui.current_db.field_metadata
        except Exception:
            pass
        keys = set(icons)
        if fm is not None:
            try:
                keys |= {k for k in fm.keys() if fm[k].get('is_category')}
            except Exception:
                pass
        keys |= set(BUILTIN_GLYPHS)
        from calibre_plugins.calibre_skins.skins import mix
        t = self.tokens
        color = mix(t['text'], t['window'], 0.22)
        cache = {}
        for key in keys:
            if key in user_icons:
                continue  # the user chose an icon: respect it
            name = glyph_for_key(key, fm)
            if name not in cache:
                cache[name] = category_icon(name, color, self.opts.get('icon_set', 'line'),
                                            t.get('mode') == 'dark', accent=t['accent'])
            if key not in self._saved_icons:
                self._saved_icons[key] = icons.get(key)
            icons[key] = cache[name]
        self._recount(tv)

    def _remove_icons(self, tbw, tv):
        if not self._saved_icons:
            return
        model = getattr(tv, '_model', None)
        if model is None:
            self._saved_icons = {}
            return
        icons = model.category_custom_icons
        for key, ic in self._saved_icons.items():
            if ic is None:
                icons.pop(key, None)
            else:
                icons[key] = ic
        self._saved_icons = {}
        self._recount(tv)

    def _recount(self, tv):
        from qt.core import QTimer
        QTimer.singleShot(0, tv.recount)


tb_skin = TagBrowserSkin()
