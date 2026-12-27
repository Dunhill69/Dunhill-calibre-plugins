from calibre.gui2.actions import InterfaceAction

load_translations()


class SearchAction(InterfaceAction):
    name = 'All Libraries Search'
    action_spec = ('All Libraries Search', None,
                   'Search every calibre library at once', ())
    action_shortcut_name = _('All Libraries Search')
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
            self.dialog = SearchDialog(self.gui, self.qaction.icon(), self.search_selected_book)
        opening = not self.dialog.isVisible()
        self.dialog.refresh_libraries()
        self.dialog.show()
        if opening:
            self.search_selected_book()
        self.dialog.raise_()
        self.dialog.activateWindow()

    def search_selected_book(self):
        """With exactly one book selected, search for its title. Return whether it did."""
        ids = self.gui.library_view.get_selected_ids()
        if len(ids) == 1:
            title = self.gui.current_db.new_api.field_for('title', ids[0])
            if title:
                self.dialog.search_title(title)
                return True
        return False

    def shutting_down(self):
        if self.dialog is not None:
            self.dialog.stop_search()
        return True
