#!/usr/bin/env python
# -*- coding: utf-8 -*-

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

from calibre.customize import InterfaceActionBase


class CalibreSkinsPlugin(InterfaceActionBase):
    name = 'Calibre Skins'
    description = ('Gives the whole calibre interface a cosmetic skin: colour '
                   'rooms, rounded buttons, slim scrollbars, floating menus '
                   'and more, with a live editor.')
    supported_platforms = ['windows', 'osx', 'linux']
    author = 'Dunhill'
    version = (1, 1, 20)
    minimum_calibre_version = (6, 0, 0)

    actual_plugin = 'calibre_plugins.calibre_skins.action:CalibreSkinsAction'

    def is_customizable(self):
        return True

    def config_widget(self):
        from calibre_plugins.calibre_skins.config import ConfigWidget
        return ConfigWidget()

    def save_settings(self, config_widget):
        config_widget.save_settings()
        ac = self.actual_plugin_
        if ac is not None:
            ac.reapply()


def _install_splash():
    """Put the splash screen the user chose in place of calibre's. It has to
    happen now, as calibre loads its plugins, because calibre shows its splash
    before the main window (and the rest of the plugin) starts. See splash.py."""
    import sys
    if 'calibre.gui2.main' not in sys.modules:
        return   # not the main window: the viewer, the editor, the command line...
    try:
        from .splash import install
        install()
    except Exception:
        import traceback
        traceback.print_exc()


_install_splash()
