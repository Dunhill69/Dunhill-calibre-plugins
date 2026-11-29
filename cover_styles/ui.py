#!/usr/bin/env python
# -*- coding: utf-8 -*-

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

try:
    load_translations()
except NameError:
    pass

from calibre.gui2 import error_dialog
from calibre.gui2.actions import InterfaceAction


class CoverStylesAction(InterfaceAction):
    name = 'Cover Styles'
    action_spec = (_('Cover Styles'), None,
                   _('Generate a new cover for the selected books in one of many styles'), None)
    action_type = 'current'
    dont_add_to = frozenset(['context-menu-device'])

    def genesis(self):
        self.qaction.setIcon(get_icons('images/icon.png', 'Cover Styles'))  # noqa: F821
        self.qaction.triggered.connect(self.show_dialog)

    def show_dialog(self):
        rows = self.gui.library_view.selectionModel().selectedRows()
        if not rows:
            return error_dialog(self.gui, _('Cover Styles'), _('Select one or more books first.'),
                                show=True)
        ids = list(map(self.gui.library_view.model().id, rows))
        from calibre_plugins.cover_styles.dialog import CoverDialog
        d = CoverDialog(self.gui, ids, self.qaction.icon())
        d.exec()
