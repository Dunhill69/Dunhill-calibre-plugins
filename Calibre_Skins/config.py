#!/usr/bin/env python
# -*- coding: utf-8 -*-

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

import copy

from qt.core import (QCheckBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout,
                     QWidget)

from calibre.utils.config import JSONConfig

try:
    load_translations()
except NameError:
    pass

PLUGIN_VERSION = (1, 1, 31)

# The "current" skin is a plain dict so it can be saved, exported and
# shared as JSON. See skins.DEFAULT_SKIN for every key.
prefs = JSONConfig('plugins/calibre_skins')
prefs.defaults['enabled'] = True
prefs.defaults['current'] = None          # filled from skins.DEFAULT_SKIN
prefs.defaults['saved_skins'] = {}        # name -> skin dict
prefs.defaults['follow_palette'] = True   # re-apply when the palette changes
prefs.defaults['last_palette_sig'] = ''   # last palette calibre showed
prefs.defaults['pages_follow'] = True     # book page follows the selection
prefs.defaults['pages_geometry'] = ''     # size of the pages window
prefs.defaults['statusbar_button'] = True # button next to Layout
prefs.defaults['css_library'] = {}        # name -> CSS for Book details
prefs.defaults['page_layout_active'] = False  # 'Page' layout moved Book details below
prefs.defaults['page_layout_was_wide'] = False # calibre layout before that
prefs.defaults['editor_splitter'] = None   # widths of the three editor columns
prefs.defaults['editor_size'] = None       # editor window size
prefs.defaults['imported_palettes'] = {}  # name -> colour tokens from .calibre-palette files
prefs.defaults['splash_mode'] = 'calibre'   # startup splash: calibre, classic, card or custom
prefs.defaults['splash_custom_file'] = ''   # the user's image, copied into calibre's settings folder
prefs.defaults['splash_text_color'] = 'black'   # black or white
prefs.defaults['splash_text_position'] = 'top_left'   # top_left (as calibre 1.46) or bottom_center
prefs.defaults['splash_show_version'] = True   # calibre's version in the top right corner


def current_skin():
    from calibre_plugins.calibre_skins.skins import DEFAULT_SKIN, normalize
    cur = prefs['current']
    if not cur:
        return copy.deepcopy(DEFAULT_SKIN)
    return normalize(cur)


def set_current_skin(skin):
    prefs['current'] = copy.deepcopy(skin)


class ConfigWidget(QWidget):
    """Preferences > Plugins > Customize: a short page that leads to the editor."""

    def __init__(self):
        QWidget.__init__(self)
        lay = QVBoxLayout(self)
        info = QLabel(_(
            'Calibre Skins changes how calibre looks: colours, buttons, menus, '
            'tabs and scrollbars. Use the editor to pick a skin and adjust it '
            'live.\n\nTip: hold Shift while calibre starts to open it without '
            'the skin, in case something looks wrong.'))
        info.setWordWrap(True)
        lay.addWidget(info)

        self.enabled = QCheckBox(_('&Apply the skin to calibre'))
        self.enabled.setChecked(prefs['enabled'])
        lay.addWidget(self.enabled)

        self.follow = QCheckBox(_(
            'Re-apply automatically when calibre\'s palette changes '
            '(dark/light mode, Palette Switcher)'))
        self.follow.setChecked(prefs['follow_palette'])
        lay.addWidget(self.follow)

        row = QHBoxLayout()
        b = QPushButton(_('Open the skin &editor...'))
        b.clicked.connect(self.open_editor)
        row.addWidget(b)
        b = QPushButton(_('&Splash screen...'))
        b.clicked.connect(self.open_splash)
        row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)
        lay.addStretch(1)

    def open_editor(self):
        from calibre.gui2.ui import get_gui
        gui = get_gui()
        ac = gui.iactions.get('Calibre Skins') if gui is not None else None
        if ac is not None:
            ac.show_editor()

    def open_splash(self):
        from calibre_plugins.calibre_skins.splash_dialog import SplashDialog
        SplashDialog(self).exec()

    def save_settings(self):
        prefs['enabled'] = self.enabled.isChecked()
        prefs['follow_palette'] = self.follow.isChecked()
