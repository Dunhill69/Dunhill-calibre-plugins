#!/usr/bin/env python
# -*- coding: utf-8 -*-

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

"""Rounded selection in the tables and trees of calibre's dialogs.

The rounded box of those lists comes from the skin's stylesheet. The
selection is drawn by a transparent layer over each table or tree, like in
the book list: the square selection Qt paints is made invisible on that view
only, and the layer paints rounded bands in the palette's selection colour.

No application-wide event filter is used: when the keyboard focus moves into
a new window (every dialog gives focus to something when it opens), its
tables and trees are looked up once. The main window is left to the book
list skin. Clicks go through the layer; nothing else changes in the dialogs.
"""

try:
    load_translations()
except NameError:
    pass

_MARK = '/* calibre_skins dialog selection */'


def _key(idx):
    par = idx.parent()
    return (idx.row(), par.row(), par.column(), int(par.internalId()) if par.isValid() else 0)


def _make_overlay_class():
    from qt.core import QEvent, QModelIndex, QPainter, Qt, QWidget

    class DialogRowOverlay(QWidget):

        def __init__(self, view, manager):
            QWidget.__init__(self, view)
            self.view, self.manager = view, manager
            self.hover = -1
            self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
            self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
            self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            vp = view.viewport()
            self._had_tracking = vp.hasMouseTracking()
            vp.setMouseTracking(True)
            vp.installEventFilter(self)
            view.installEventFilter(self)
            view.verticalScrollBar().valueChanged.connect(self.update)
            view.horizontalScrollBar().valueChanged.connect(self.update)
            self._sm = None
            self._connect_selection()
            # hide the square selection on this view only
            self._old_sheet = view.styleSheet()
            from qt.core import QTreeView
            name = 'QTreeView' if isinstance(view, QTreeView) else 'QTableView'
            view.setStyleSheet((self._old_sheet or '') + '\n' + _MARK + '\n' + (
                '%s { selection-background-color: transparent; selection-color: %s; outline: 0; }\n'
                '%s::item:selected, %s::item:focus { background: transparent; color: %s; border: none; }\n') % (
                    name, manager.tokens['text'], name, name, manager.tokens['text']))
            self.sync_geometry()
            self.show()

        def _connect_selection(self):
            sm = self.view.selectionModel()
            if sm is not None and sm is not self._sm:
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
                self.view.setStyleSheet(self._old_sheet or '')
            except Exception:
                pass

        def eventFilter(self, obj, ev):
            t = ev.type()
            if obj is self.view:
                if t in (QEvent.Type.Resize, QEvent.Type.Show, QEvent.Type.LayoutRequest):
                    self.sync_geometry()
            else:
                if t == QEvent.Type.MouseMove:
                    idx = self.view.indexAt(ev.position().toPoint())
                    row = idx.row() if idx.isValid() else -1
                    key = _key(idx) if idx.isValid() else None
                    if key != getattr(self, '_hover_key', None):
                        self._hover_key = key
                        self._hover_index = idx if idx.isValid() else None
                        self.update()
                elif t in (QEvent.Type.Leave, QEvent.Type.HoverLeave):
                    self._hover_key = None
                    self._hover_index = None
                    self.update()
                elif t == QEvent.Type.Resize:
                    self.sync_geometry()
            return False

        def paintEvent(self, ev):
            from qt.core import QColor, QRectF
            view = self.view
            model = view.model()
            tk = self.manager.tokens
            if model is None or not tk:
                return
            self._connect_selection()
            sm = view.selectionModel()
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            p.setPen(Qt.PenStyle.NoPen)
            sel_rgb = tk.get('select_rgb') or tk.get('accent_rgb', '0,0,0')
            sel = QColor(*[int(x) for x in sel_rgb.split(',')])
            sel.setAlpha(85)
            hov = QColor(tk['accent'])
            hov.setAlpha(26)
            w = self.width()
            rows = []
            if sm is not None:
                seen = set()
                for idx in sm.selectedIndexes():
                    key = _key(idx)
                    if key not in seen:
                        seen.add(key)
                        rows.append((idx, sel))
            hi = getattr(self, '_hover_index', None)
            if hi is not None and hi.isValid() and not (sm is not None and sm.isSelected(hi)):
                rows.insert(0, (hi, hov))
            done = 0
            for idx, color in rows:
                r = view.visualRect(idx)
                if not r.isValid() or r.bottom() < 0 or r.top() > self.height():
                    continue
                done += 1
                if done > 400:
                    break
                band = QRectF(2, r.top() + 1, w - 4, r.height() - 2)
                rad = min(9.0, band.height() / 2.0)
                p.setBrush(color)
                p.drawRoundedRect(band, rad, rad)
            p.end()

    return DialogRowOverlay


class DialogLists(object):
    """Keeps the rounded selection on the tables and trees of open dialogs."""

    def __init__(self):
        self.gui = None
        self.tokens = None
        self.active = False
        self.overlays = []
        self._cls = None
        self._connected = False

    def apply(self, gui, tokens, on):
        self.gui, self.tokens = gui, tokens
        if not on:
            self.remove()
            return
        self.active = True
        from qt.core import QApplication
        app = QApplication.instance()
        if not self._connected:
            app.focusChanged.connect(self._focus_changed)
            self._connected = True
        for ov in self._alive():
            ov.update()
        # dialogs open right now
        w = app.activeWindow()
        if w is not None:
            self._scan(w)

    def _alive(self):
        alive = []
        for ov in self.overlays:
            try:
                ov.isVisible()
                alive.append(ov)
            except RuntimeError:
                pass
        self.overlays = alive
        return alive

    def _focus_changed(self, old, now):
        if not self.active or now is None:
            return
        try:
            self._scan(now.window())
        except Exception:
            pass

    def _scan(self, win):
        from qt.core import QAbstractItemView, QDialog, QTableView, QTreeView
        if win is None or win is self.gui or not isinstance(win, QDialog):
            return
        if self._cls is None:
            self._cls = _make_overlay_class()
        have = {id(o.view) for o in self._alive()}
        for cls in (QTableView, QTreeView):
            for view in win.findChildren(cls):
                if id(view) in have:
                    continue
                if view.selectionMode() == QAbstractItemView.SelectionMode.NoSelection:
                    continue
                if view.objectName().startswith('qt_'):
                    continue
                try:
                    self.overlays.append(self._cls(view, self))
                except Exception:
                    import traceback
                    traceback.print_exc()

    def remove(self):
        self.active = False
        for ov in self._alive():
            try:
                ov.detach()
                ov.hide()
                ov.deleteLater()
            except Exception:
                pass
        self.overlays = []
        if self._connected:
            try:
                from qt.core import QApplication
                QApplication.instance().focusChanged.disconnect(self._focus_changed)
            except Exception:
                pass
            self._connected = False


dialog_lists = DialogLists()
