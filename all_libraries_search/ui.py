from calibre.gui2.actions import InterfaceAction
from qt.core import QToolButton

load_translations()


class SearchAction(InterfaceAction):
    name = 'All Libraries Search'
    action_spec = ('All Libraries Search', None,
                   'Search every calibre library at once', ())
    action_shortcut_name = _('All Libraries Search')
    action_type = 'current'
    action_add_menu = True
    popup_type = QToolButton.ToolButtonPopupMode.MenuButtonPopup

    def genesis(self):
        self.dialog = None
        self.qaction.setText(_('All Libraries Search'))
        self.qaction.setToolTip(_('Search every calibre library at once'))
        self.qaction.setIcon(get_icons('images/icon.png', 'All Libraries Search'))
        self.qaction.triggered.connect(self.show_dialog)
        menu = self.qaction.menu()
        for name, text, icon, slot in (
                ('search', _('Search all libraries'), 'search.png', self.show_dialog),
                ('selected', _('Search for the selected book'), 'book.png', self.show_selected),
                ('duplicates', _('Find duplicates'), 'merge_books.png', self.show_duplicates),
                (None, None, None, None),
                ('customize', _('Settings…'), 'config.png', self.customize),
                ('about', _('About…'), 'help.png', self.about)):
            if name is None:
                menu.addSeparator()
            else:  # no default keys, but they can be set in Preferences->Shortcuts
                self.create_menu_action(menu, 'all_libraries_search_' + name, text, icon=icon, triggered=slot)

    def open_dialog(self):
        """Show the window. Return whether it was closed."""
        from calibre_plugins.all_libraries_search.dialog import SearchDialog
        if self.dialog is None:
            self.dialog = SearchDialog(self.gui, self.qaction.icon(), self.search_selected_book, self.customize)
        opening = not self.dialog.isVisible()
        self.dialog.refresh_libraries()
        self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()
        return opening

    def show_dialog(self, *args):
        from calibre_plugins.all_libraries_search.config import prefs
        if self.open_dialog() and prefs['search_on_open']:
            self.search_selected_book()

    def show_selected(self, *args):
        self.open_dialog()
        self.dialog.use_selected_book()

    def show_duplicates(self, *args):
        self.open_dialog()
        self.dialog.find_duplicates()

    def customize(self, *args):
        visible = self.dialog is not None and self.dialog.isVisible()
        self.interface_action_base_plugin.do_user_config(self.dialog if visible else self.gui)

    def settings_changed(self):
        if self.dialog is not None:
            self.dialog.settings_changed()

    def about(self, *args):
        from calibre_plugins.all_libraries_search.about import AboutDialog
        AboutDialog(self.gui, self.qaction.icon()).exec()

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
            self.dialog.save_state()
        return True
