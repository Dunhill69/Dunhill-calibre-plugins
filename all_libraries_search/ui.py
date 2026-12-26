from calibre.gui2.actions import InterfaceAction

load_translations()


class SearchAction(InterfaceAction):
    name = 'All Libraries Search'
    action_spec = ('All Libraries Search', None,
                   'Search every calibre library at once', 'Ctrl+Alt+B')
    action_type = 'current'

    def genesis(self):
        self.dialog = None
        self.qaction.setText(_('All Libraries Search'))
        self.qaction.setToolTip(_('Search every calibre library at once'))
        self.qaction.setIcon(get_icons('images/icon.png', 'All Libraries Search'))
        self.qaction.triggered.connect(self.show_dialog)

    def show_dialog(self):
        from calibre_plugins.all_libraries_search.dialog import SearchDialog
        if self.dialog is None:
            self.dialog = SearchDialog(self.gui, self.qaction.icon())
        self.dialog.refresh_libraries()
        self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()

    def shutting_down(self):
        if self.dialog is not None:
            self.dialog.stop_search()
        return True
