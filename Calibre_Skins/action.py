#!/usr/bin/env python
# -*- coding: utf-8 -*-

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

from functools import partial

from qt.core import QActionGroup, QApplication, QIcon, QMenu, Qt, QTimer

from calibre.gui2.actions import InterfaceAction

from calibre_plugins.calibre_skins.config import (current_skin, prefs,
                                                  set_current_skin)
from calibre_plugins.calibre_skins import skins as S

try:
    load_translations()
except NameError:
    pass


def swatch_icon(skin):
    try:
        from calibre_plugins.calibre_skins.editor import swatch
        return swatch(skin['colors'])
    except Exception:
        from qt.core import QIcon
        return QIcon()


class CalibreSkinsAction(InterfaceAction):

    name = 'Calibre Skins'
    action_spec = ('Calibre Skins', None,
                   'Change the look of calibre', None)
    dont_add_to = frozenset(['context-menu-device'])

    def genesis(self):
        icon = get_icons('images/icon.png', 'Calibre Skins')
        self.qaction.setIcon(icon)
        self.qaction.setText(_('Calibre Skins'))
        self.qaction.setToolTip(_('Change the look of calibre'))
        self.qaction.triggered.connect(self.show_editor)
        self.menu = QMenu(self.gui)
        self.menu.aboutToShow.connect(self.rebuild_menu)
        self.qaction.setMenu(self.menu)

        # Safe start: holding Shift while calibre opens skips the skin.
        mods = QApplication.queryKeyboardModifiers()
        self.safe_start = bool(mods & Qt.KeyboardModifier.ShiftModifier)
        if prefs['enabled'] and not self.safe_start:
            self.apply_current()

    def initialization_complete(self):
        # The main window exists now: watch it for palette/style changes so
        # the skin is put back if calibre replaces the stylesheet.
        S.engine.watch(self.gui)
        try:
            QApplication.instance().palette_changed.connect(
                self.calibre_palette_changed, type=Qt.ConnectionType.QueuedConnection)
        except Exception:
            pass
        if prefs['enabled'] and not self.safe_start:
            QTimer.singleShot(0, self.apply_current)
        QTimer.singleShot(0, self.calibre_palette_changed)
        self.pages_window = None
        self.details_only_saved = None
        QTimer.singleShot(0, self.add_statusbar_button)

    def calibre_palette_changed(self):
        """Colours can be chosen in three places: Palette Switcher, calibre's
        Look & feel and Calibre Skins. The last choice wins: when another
        palette is applied in calibre and "Follow calibre's palette changes"
        is on, a skin using a colour room goes back to calibre's palette.
        Shape and views stay as the user set them."""
        from calibre_plugins.calibre_skins import palette_info as P
        sig = P.signature()
        if not sig:
            return
        old = prefs['last_palette_sig']
        if old == sig:
            return
        prefs['last_palette_sig'] = sig
        if not old or self.safe_start:
            return
        if not (prefs['enabled'] and prefs['follow_palette']):
            return
        cur = current_skin()
        if cur.get('colors') == 'calibre':
            return
        cur = dict(cur)
        cur['colors'] = 'calibre'
        cur['accent'] = ''
        for sk in S.PRESET_SKINS:
            if (sk['colors'] == 'calibre' and sk['shape'] == cur.get('shape')
                    and sk.get('window_bg', 'room') == cur.get('window_bg', 'room')):
                cur['name'] = sk['name']
                break
        set_current_skin(S.normalize(cur))
        self.apply_current()

    def shutting_down(self):
        # calibre calls this before it writes its own settings: hand back the
        # state of anything it saves (the Tag browser find box).
        try:
            from calibre_plugins.calibre_skins.tb_skin import tb_skin
            tb_skin.restore_find_box()
        except Exception:
            pass
        return True

    def library_changed(self, db):
        w = getattr(self, 'pages_window', None)
        if w is not None:
            QTimer.singleShot(0, w.library_changed)
        # Another library may have other custom columns that need icons.
        if prefs['enabled'] and S.engine.active:
            from qt.core import QTimer
            from calibre_plugins.calibre_skins.tb_skin import tb_skin
            QTimer.singleShot(0, tb_skin.library_changed)

    # ---------------------------------------------------------------- apply

    def apply_current(self):
        if not prefs['enabled']:
            return
        try:
            S.engine.apply(current_skin(), prefs['follow_palette'])
        except Exception:
            import traceback
            traceback.print_exc()
        self.refresh_pages()

    def refresh_pages(self):
        w = getattr(self, 'pages_window', None)
        if w is not None and w.isVisible():
            QTimer.singleShot(0, w.refresh)

    def reapply(self):
        if prefs['enabled']:
            self.apply_current()
        else:
            S.engine.remove()

    def use_skin(self, skin):
        set_current_skin(S.normalize(skin))
        prefs['enabled'] = True
        self.apply_current()

    def disable_skin(self):
        prefs['enabled'] = False
        S.engine.remove()

    # ---------------------------------------------------------------- views

    def add_statusbar_button(self):
        """'Views' entry with the plugin icon: an item in calibre's Layout
        panel (next to Tag browser, Cover browser...). When calibre shows the
        layout buttons straight on the status bar instead, a button there."""
        if not prefs['statusbar_button']:
            return
        try:
            from calibre.gui2 import gprefs
            expanded = bool(gprefs['show_layout_buttons'])
        except Exception:
            expanded = False
        if not expanded and self.add_layout_item():
            return
        if getattr(self, 'sb_button', None):
            return
        from qt.core import QToolButton
        gui = self.gui
        sb = getattr(gui, 'status_bar', None)
        if sb is None:
            return
        b = QToolButton(gui)
        b.setAutoRaise(True)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.setIcon(self.qaction.icon())
        b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        b.setText(_('Views'))
        b.setToolTip(_('Calibre Skins: book page, author page and skins'))
        b.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        m = QMenu(b)
        m.aboutToShow.connect(partial(self.build_views_menu, m))
        b.setMenu(m)
        placed = False
        lb = getattr(gui, 'layout_button', None)
        if lb is not None:
            try:
                # place_layout_buttons() inserts calibre's buttons at index 2,
                # so the Layout button sits right after them.
                idx = 3 + len(getattr(gui, 'layout_buttons', None) or ())
                sb.insertPermanentWidget(idx, b)
                placed = True
            except Exception:
                placed = False
        if not placed:
            sb.addPermanentWidget(b)
        self.sb_button = b

    def add_layout_item(self):
        """Add 'Views' to calibre's Layout panel. Returns False if this
        calibre has no such panel."""
        lm = getattr(self.gui, 'layout_button_menu', None)
        inner = getattr(lm, 'inner', None)
        if inner is None or not hasattr(inner, 'delayed_init'):
            return False
        try:
            from calibre.gui2.layout_menu import LayoutItem  # noqa
            from calibre_plugins.calibre_skins.layout_item import make_views_item
        except Exception:
            return False
        if getattr(inner, '_cskins_wrapped', False):
            return True
        orig = inner.delayed_init
        action = self

        def delayed_init():
            orig()
            if getattr(inner, '_cskins_item', None) is None:
                try:
                    item = make_views_item(inner, action.qaction.icon(), _('Views'),
                                           _('Open'), _('Calibre Skins: book page, author page and skins'),
                                           action.popup_views_menu)
                    inner.items.append(item)
                    inner.layout().addWidget(item, alignment=Qt.AlignmentFlag.AlignBottom)
                    inner._cskins_item = item
                    inner.resize(inner.sizeHint())
                except Exception:
                    import traceback
                    traceback.print_exc()
        inner.delayed_init = delayed_init
        inner._cskins_wrapped = True
        return True

    def popup_views_menu(self):
        from qt.core import QCursor
        m = QMenu(self.gui)
        self.build_views_menu(m)
        m.exec(QCursor.pos())

    def build_views_menu(self, m):
        m.clear()
        m.addAction(QIcon.ic('book.png'), _('&Book page'),
                    partial(self.open_pages, 'book'))
        m.addAction(QIcon.ic('user_profile.png'), _('&Author page'),
                    partial(self.open_pages, 'author'))
        m.addSeparator()
        if self._can_toggle_panels():
            ac = m.addAction(_('&Details only (hide Tag browser and covers)'))
            ac.setCheckable(True)
            ac.setChecked(self.details_only_saved is not None)
            ac.triggered.connect(self.toggle_details_only)
            m.addSeparator()
        lib = prefs['css_library'] or {}
        cm = m.addMenu(_('Book details &CSS'))
        cur_name = current_skin().get('bd_css_name') or ''
        g = QActionGroup(cm)
        g.setExclusive(True)
        for name in [''] + sorted(lib, key=lambda x: x.lower()):
            a = cm.addAction(name or _('(No custom CSS)'))
            a.setCheckable(True)
            a.setChecked(name == cur_name)
            g.addAction(a)
            a.triggered.connect(partial(self.use_css, name))
        cm.addSeparator()
        cm.addAction(_('Edit the styles...'), self.show_editor)
        m.addSeparator()
        sk = m.addMenu(self.qaction.icon(), _('&Skins'))
        sk.aboutToShow.connect(partial(self._fill_skins_submenu, sk))
        m.addAction(_('&Customize skin...'), self.show_editor)
        m.addAction(_('&Help'), self.show_help)

    def _fill_skins_submenu(self, sk):
        # Same entries as the toolbar menu.
        self.rebuild_menu()
        sk.clear()
        for ac in self.menu.actions():
            sk.addAction(ac)

    def use_css(self, name):
        """Switch the Book details CSS of the current skin to a saved style."""
        cur = dict(current_skin())
        lib = prefs['css_library'] or {}
        cur['bd_css_name'] = name if name in lib else ''
        cur['bd_custom_css'] = lib.get(name, '') if name else ''
        set_current_skin(S.normalize(cur))
        prefs['enabled'] = True
        self.apply_current()

    def open_pages(self, kind):
        if self.pages_window is None:
            from calibre_plugins.calibre_skins.pages import PagesWindow
            self.pages_window = PagesWindow(self.gui)
        w = self.pages_window
        w.show()
        w.raise_()
        w.activateWindow()
        if kind == 'author':
            w.show_current_author(push=w.current is not None)
        else:
            w.show_current_book(push=w.current is not None)

    # calibre's panels hidden by "Details only"
    _PANELS = ('tag_browser', 'cover_browser', 'quick_view')

    def _can_toggle_panels(self):
        lc = getattr(self.gui, 'layout_container', None)
        return lc is not None and hasattr(self.gui, 'hide_panel') and hasattr(lc, 'button_for')

    def toggle_details_only(self):
        """Hide the Tag browser and the cover browser, leaving the book list
        and Book details; a second click puts them back as they were. Uses the
        same switches as calibre's Layout button."""
        gui = self.gui
        lc = gui.layout_container
        if self.details_only_saved is None:
            saved = {}
            for name in self._PANELS + ('book_details',):
                try:
                    saved[name] = lc.button_for(name).isChecked()
                except Exception:
                    pass
            self.details_only_saved = saved
            for name in self._PANELS:
                if saved.get(name):
                    gui.hide_panel(name)
            if not saved.get('book_details', True):
                gui.show_panel('book_details')
        else:
            saved, self.details_only_saved = self.details_only_saved, None
            for name, visible in saved.items():
                try:
                    if visible:
                        gui.show_panel(name)
                    else:
                        gui.hide_panel(name)
                except Exception:
                    pass

    # ---------------------------------------------------------------- menu

    def rebuild_menu(self):
        m = self.menu
        m.clear()
        cur = current_skin()
        enabled = prefs['enabled'] and S.engine.active
        group = QActionGroup(m)
        group.setExclusive(True)

        self.add_palette_items(m)

        m.addSection(_('With calibre\'s palette'))
        os_menu = None
        rooms_started = False
        for skin in S.PRESET_SKINS:
            if skin.get('group', 'base') == 'base' and not rooms_started:
                m.addSection(_('Colour rooms'))
                rooms_started = True
            if skin.get('group') == 'os':
                if os_menu is None:
                    os_menu = m.addMenu(_('Inspired by operating systems'))
                ac = os_menu.addAction(swatch_icon(skin), S.room_label(skin['colors']))
            else:
                ac = m.addAction(S.preset_label(skin))
            ac.setCheckable(True)
            ac.setChecked(enabled and cur['colors'] == skin['colors']
                          and cur['shape'] == skin['shape']
                          and cur['name'] == skin['name'])
            group.addAction(ac)
            ac.triggered.connect(partial(self.use_skin, skin))

        saved = prefs['saved_skins']
        if saved:
            m.addSection(_('My skins'))
            for name in sorted(saved, key=lambda x: x.lower()):
                ac = m.addAction(name)
                ac.setCheckable(True)
                ac.setChecked(enabled and cur.get('name') == name)
                group.addAction(ac)
                ac.triggered.connect(partial(self.use_skin, saved[name]))

        m.addSeparator()
        off = m.addAction(_('No skin (calibre\'s normal look)'))
        off.setCheckable(True)
        off.setChecked(not enabled)
        group.addAction(off)
        off.triggered.connect(self.disable_skin)

        m.addSeparator()
        m.addAction(get_icons('images/icon.png', 'Calibre Skins'),
                    _('&Customize skin...'), self.show_editor)
        m.addAction(_('&Splash screen...'), self.show_splash_dialog)
        m.addAction(_('&Help'), self.show_help)
        m.addAction(_('&About Calibre Skins'), self.show_about)

    def add_palette_items(self, m):
        """Show which palette and mode calibre has applied, so the work of
        whoever made the palette stays visible. Information only."""
        from calibre_plugins.calibre_skins import palette_info as P
        try:
            text = P.describe()
        except Exception:
            return
        m.addSection(_('Palette applied in calibre'))
        ac = m.addAction(text)
        ac.setEnabled(False)

    # ---------------------------------------------------------------- dialogs

    def show_editor(self):
        from calibre_plugins.calibre_skins.editor import SkinEditor
        d = SkinEditor(self.gui, self)
        d.exec()

    def show_splash_dialog(self):
        from calibre_plugins.calibre_skins.splash_dialog import SplashDialog
        SplashDialog(self.gui).exec()

    def show_help(self, parent=None):
        from calibre_plugins.calibre_skins.help import show_help
        show_help(parent or self.gui)

    def show_about(self):
        from calibre_plugins.calibre_skins.about import AboutDialog
        AboutDialog(self.gui, get_icons('images/icon.png', 'Calibre Skins')).exec()
