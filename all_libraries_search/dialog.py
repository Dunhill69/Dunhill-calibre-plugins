import csv
import os
import traceback
from datetime import datetime
from html import escape

from calibre.gui2 import (choose_dir, choose_save_file, error_dialog, gprefs, info_dialog,
                          open_local_file, open_url)
from calibre.ebooks.metadata.sources.identify import urls_from_identifiers
from calibre.library.comments import comments_to_html
from calibre.utils.filenames import sanitize_file_name
from calibre.utils.html2text import html2text
from qt.core import (QAbstractItemView, QAbstractTableModel, QApplication, QComboBox, QDialog, QHBoxLayout,
                     QHeaderView, QIcon, QKeySequence, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMenu,
                     QPixmap, QPushButton, QShortcut, QSplitter, Qt, QTableView, QTextBrowser,
                     QThread, QTimer, QVBoxLayout, QWidget, pyqtSignal)

from calibre_plugins.all_libraries_search import copy_metadata, search
from calibre_plugins.all_libraries_search.config import identifier_types, prefs

load_translations()
search.YES, search.NO = _('Yes'), _('No')

PATH_ROLE = Qt.ItemDataRole.UserRole


def canonical(path):
    return os.path.normcase(os.path.abspath(path))


def library_name(path):
    return os.path.basename(path.rstrip('/\\')) or path


class Worker(QThread):
    found = pyqtSignal(object)
    progress = pyqtSignal(str)
    failed = pyqtSignal(str, str)

    def __init__(self, parent, cache, libraries, field, query):
        super().__init__(parent)
        self.cache, self.libraries, self.field = cache, libraries, field
        self.wanted, self.excluded = search.parse_query(query)
        self.cancelled = False

    def run(self):
        for i, library in enumerate(self.libraries, 1):
            if self.cancelled:
                return
            self.progress.emit(_('Searching {0} ({1} of {2})…').format(
                library_name(library), i, len(self.libraries)))
            try:
                hits = [b for b in self.cache.get(library)
                        if search.matches(b, self.field, self.wanted, self.excluded)]
            except Exception as e:  # one broken library must not stop the others
                traceback.print_exc()  # full details in calibre's debug log
                self.failed.emit(library, '%s: %s' % (type(e).__name__, e))
                continue
            if hits and not self.cancelled:
                self.found.emit(hits)


def all_columns(books):
    """Every column the books have: the standard ones, one per identifier type and the custom ones.

    Also gives each book its value for the identifier columns.
    """
    # The ID is only unique inside its library, so both go first
    columns = [('library_name', _('Library')), ('id', _('ID')), ('title', _('Title')),
               ('authors', _('Authors')), ('series', _('Series')), ('tags', _('Tags')),
               ('publisher', _('Publisher')), ('pubdate', _('Published')),
               ('timestamp', _('Date added')), ('languages', _('Languages')), ('rating', _('Rating')),
               ('identifiers', _('Identifiers'))]
    types, custom = set(), {}
    for b in books:
        for key, value in b['idmap'].items():
            b['id:' + key] = value
            types.add(key)
        for key in b['custom']:
            custom.setdefault(key, b['column_names'][key])
    columns += [('id:' + t, 'id:' + t) for t in sorted(types)]
    columns += [('formats', _('Formats')), ('comments', _('Comments'))]
    columns += sorted(custom.items(), key=lambda x: search.normalize(x[1]))
    return columns


def identifier_columns(books):
    """Only what is needed to compare identifiers between libraries."""
    keep = ('library_name', 'id', 'title', 'authors')
    return [c for c in all_columns(books) if c[0] in keep or c[0].startswith('id:')]


def load_comments(books):
    """Comments are only read when a column shows them."""
    comments = {}
    for b in books:
        if b['library'] not in comments:
            comments[b['library']] = search.all_comments(b['library'])
        b['comments'] = comments[b['library']].get(b['id'], '')


class DuplicatesWorker(Worker):
    """Reads every library and then compares them, so there is a single result at the end."""

    def __init__(self, parent, cache, libraries):
        super().__init__(parent, cache, libraries, 'title', '')
        self.by, self.where = prefs['duplicates_by'], prefs['duplicates_where']
        self.types = identifier_types(prefs['duplicates_ids'])

    def run(self):
        books = []
        for i, library in enumerate(self.libraries, 1):
            if self.cancelled:
                return
            self.progress.emit(_('Reading {0} ({1} of {2})…').format(
                library_name(library), i, len(self.libraries)))
            try:
                books += self.cache.get(library)
            except Exception as e:
                traceback.print_exc()
                self.failed.emit(library, '%s: %s' % (type(e).__name__, e))
        if self.cancelled:
            return
        self.progress.emit(_('Comparing {0} books…').format(len(books)))
        if self.by == 'identifier':
            groups = search.duplicates_by_identifier(books, self.types)
        else:
            groups = search.duplicates(
                books, search.similar_key if self.by == 'similar' else search.duplicate_key)
        groups = search.filter_groups(groups, self.where)
        if groups and not self.cancelled:
            self.found.emit(groups)


class Model(QAbstractTableModel):

    def __init__(self, parent):
        super().__init__(parent)
        self.books = []
        self.groups = {}  # (library, id): number of its group. Only when showing duplicates
        self.shaded = {}
        self.base_columns = [('library_name', _('Library')), ('title', _('Title')), ('authors', _('Authors')),
                        ('series', _('Series')), ('tags', _('Tags')), ('formats', _('Formats'))]
        self.columns = list(self.base_columns)

    def rowCount(self, parent=None):
        return 0 if parent is not None and parent.isValid() else len(self.books)

    def columnCount(self, parent=None):
        return 0 if parent is not None and parent.isValid() else len(self.columns)

    def group(self, book):
        return self.groups.get((book['library'], book['id']))

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.BackgroundRole and self.groups and index.isValid():
            # every other group is shaded, to see where each one ends
            if self.shaded.get(self.group(self.books[index.row()])):
                return QApplication.palette().alternateBase()
            return None
        if index.isValid() and role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.ToolTipRole):
            key = self.columns[index.column()][0]
            value = self.books[index.row()].get(key, '')
            if key == 'comments' and value:
                value = ' '.join(html2text(value).split())
                if role == Qt.ItemDataRole.ToolTipRole:
                    value = Qt.convertFromPlainText(value[:2000])
            return value

    def set_columns(self, columns):
        self.beginResetModel()
        self.columns = columns
        self.endResetModel()

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return self.columns[section][1]

    def clear(self):
        self.beginResetModel()
        self.books = []
        self.groups = {}
        self.shaded = {}
        self.endResetModel()

    def add_groups(self, groups):
        self.groups = {(b['library'], b['id']): i for i, group in enumerate(groups) for b in group}
        self.shaded = {i: i % 2 for i in range(len(groups))}
        self.add([b for group in groups for b in group])

    def add(self, books):
        for b in books:
            b['library_name'] = library_name(b['library'])
        self.beginInsertRows(self.index(-1, -1), len(self.books), len(self.books) + len(books) - 1)
        self.books.extend(books)
        self.endInsertRows()

    def sort(self, column, order=Qt.SortOrder.AscendingOrder):
        if column < 0:
            return
        key = self.columns[column][0]
        if key == 'series':
            def func(b):
                return search.normalize(b['series_name']), b['series_index']
        elif key in ('id', 'rating'):
            def func(b):
                return float(b.get(key) or 0)
        else:
            def func(b):
                return search.normalize(b.get(key, ''))
        self.layoutAboutToBeChanged.emit()
        self.books.sort(key=func, reverse=order == Qt.SortOrder.DescendingOrder)
        if self.groups:  # sort the groups, but keep each one together
            rank = {}
            for b in self.books:
                rank.setdefault(self.group(b), len(rank))
            self.books.sort(key=lambda b: rank[self.group(b)])
            self.shaded = {g: i % 2 for g, i in rank.items()}
        self.layoutChanged.emit()


class SearchDialog(QDialog):

    def __init__(self, gui, icon, search_selected, customize):
        super().__init__(gui)
        self.gui, self.icon = gui, icon
        self.search_selected = search_selected
        self.cache = search.Cache()
        self.worker = None
        self.duplicates_shown = False
        self.searched = ''  # text of the search whose results are shown
        self.errors = []
        self.setWindowTitle(_('All Libraries Search'))
        self.setWindowIcon(icon)
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
        self.resize(1150, 650)

        top = QHBoxLayout()
        self.query = QLineEdit(self)
        self.query.setPlaceholderText(_('Words to search. "exact phrase", -exclude'))
        self.query.setClearButtonEnabled(True)
        self.query.returnPressed.connect(self.start_search)
        self.field = QComboBox(self)
        for key, label in (('all', _('All fields')), ('title', _('Title')), ('authors', _('Authors')),
                           ('series', _('Series')), ('tags', _('Tags')), ('publisher', _('Publisher')),
                           ('identifiers', _('Identifiers (ISBN…)'))):
            self.field.addItem(label, key)
        self.base_fields = self.field.count()
        self.search_button = self.button(_('Search'), self.start_search, 'search.png')
        top.addWidget(self.query, 1)
        top.addWidget(self.field)
        top.addWidget(self.search_button)
        selected = self.button(_('Selected book'), self.use_selected_book, 'book.png')
        selected.setToolTip(_('Search for the title of the book selected in calibre'))
        top.addWidget(selected)
        repeated = self.button(_('Duplicates'), self.find_duplicates, 'merge_books.png')
        repeated.setToolTip(_('Show the repeated books in the checked libraries. The settings let you choose how to compare them'))
        top.addWidget(repeated)

        left = QWidget(self)
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.addWidget(QLabel(_('Libraries to search:')))
        self.libraries = QListWidget(left)
        self.libraries.itemChanged.connect(self.library_toggled)
        ll.addWidget(self.libraries, 1)
        row = QHBoxLayout()
        row.addWidget(self.button(_('Add folder…'), self.add_library, 'plus.png'))
        row.addWidget(self.button(_('Remove'), self.remove_library, 'minus.png'))
        ll.addLayout(row)

        self.model = Model(self)
        self.basic_columns = list(self.model.base_columns)
        self.table = QTableView(self)
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.context_menu)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setStretchLastSection(True)
        header.setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
        self.table.setSortingEnabled(True)
        self.widths = dict(prefs['widths'])  # column key: width chosen by the user
        self.setting_widths = False
        self.widths_timer = QTimer(self)  # dragging sends many changes, save them once
        self.widths_timer.setSingleShot(True)
        self.widths_timer.setInterval(500)
        self.widths_timer.timeout.connect(self.save_widths)
        header.sectionResized.connect(self.column_resized)
        self.show_columns(self.basic_columns)
        self.table.doubleClicked.connect(self.go_to_book)
        self.table.selectionModel().currentRowChanged.connect(self.show_details)
        # Enter on the results goes to the book
        for key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            s = QShortcut(QKeySequence(key), self.table)
            s.setContext(Qt.ShortcutContext.WidgetShortcut)
            s.activated.connect(self.go_to_book)

        right = QWidget(self)
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        self.cover = QLabel(right)
        self.cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cover.setFixedHeight(260)
        self.details = QTextBrowser(right)
        self.details.setOpenLinks(False)
        self.details.anchorClicked.connect(self.open_link)
        rl.addWidget(self.cover)
        rl.addWidget(self.details, 1)

        splitter = self.splitter = QSplitter(self)
        for w in (left, self.table, right):
            splitter.addWidget(w)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([200, 670, 280])

        info = QHBoxLayout()
        self.status = QLabel(self)
        info.addWidget(self.status, 1)
        info.addWidget(QLabel(_('Columns:'), self))
        self.view_box = QComboBox(self)
        self.view_box.setToolTip(_('Columns to show in the results'))
        for key, label in (('basic', _('Basic columns')), ('identifiers', _('Identifiers')),
                           ('all', _('All columns'))):
            self.view_box.addItem(label, key)
        saved = prefs['columns'] or ('all' if prefs['all_columns'] else 'basic')
        self.view_box.setCurrentIndex(max(0, self.view_box.findData(saved)))
        self.view_box.currentIndexChanged.connect(self.view_changed)
        info.addWidget(self.view_box)

        bottom = QHBoxLayout()
        self.go_button = self.button(_('Go to book'), self.go_to_book, 'library.png')
        self.read_button = self.button(_('Read'), self.read_book, 'view.png')
        self.copy_button = self.button(_('Copy metadata…'), self.copy_metadata, 'edit-copy.png')
        self.copy_button.setToolTip(_('Copy fields of this result to the book selected in calibre'))
        self.export_button = self.button(_('Export CSV…'), self.export_csv, 'save.png')
        for b in (self.go_button, self.read_button, self.copy_button):
            bottom.addWidget(b)
        bottom.addStretch(1)
        for b in (self.export_button, self.button(_('Settings…'), customize, 'config.png'),
                  self.button(_('Close'), self.close, 'window-close.png')):
            bottom.addWidget(b)

        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(splitter, 1)
        layout.addLayout(info)
        layout.addLayout(bottom)
        for restore, key in ((self.restoreGeometry, 'geometry'), (splitter.restoreState, 'splitter')):
            if prefs[key]:
                restore(prefs[key])
        self.update_buttons()
        self.query.setFocus()

    def button(self, text, slot, icon=None):
        b = QPushButton(text, self)
        if icon:
            b.setIcon(QIcon.ic(icon))
        b.setAutoDefault(False)  # Enter in the search box must only search
        b.clicked.connect(lambda *args: slot())
        return b

    # libraries {{{
    def known_libraries(self):
        current = self.gui.current_db.library_path
        paths = [current] + list(gprefs.get('library_usage_stats', {})) + prefs['extra_libraries']
        ans = {}
        for p in paths:
            if p and os.path.exists(search.db_path(p)):
                ans.setdefault(canonical(p), os.path.abspath(p))
        return sorted(ans.values(), key=lambda p: search.normalize(library_name(p)))

    def refresh_libraries(self):
        unchecked = set(prefs['unchecked'])
        self.libraries.blockSignals(True)
        self.libraries.clear()
        for path in self.known_libraries():
            item = QListWidgetItem(library_name(path), self.libraries)
            item.setToolTip(path)
            item.setData(PATH_ROLE, path)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked if canonical(path) in unchecked
                               else Qt.CheckState.Checked)
        self.libraries.blockSignals(False)
        self.refresh_fields()

    def items(self):
        return [self.libraries.item(i) for i in range(self.libraries.count())]

    def save_checked(self, *args):
        prefs['unchecked'] = [canonical(i.data(PATH_ROLE)) for i in self.items()
                              if i.checkState() != Qt.CheckState.Checked]

    def library_toggled(self, *args):
        self.save_checked()
        self.refresh_fields()

    def refresh_fields(self):
        """Offer the custom columns of the checked libraries in the field list."""
        columns = {}
        for item in self.items():
            if item.checkState() == Qt.CheckState.Checked:
                try:
                    found = search.custom_columns(item.data(PATH_ROLE))
                except Exception:
                    continue  # the search itself will report this library
                for key, name in found:
                    columns.setdefault(key, name)
        selected = self.field.currentData()
        while self.field.count() > self.base_fields:
            self.field.removeItem(self.base_fields)
        if columns:
            self.field.insertSeparator(self.base_fields)
        for key, name in sorted(columns.items(), key=lambda x: search.normalize(x[1])):
            self.field.addItem('%s (%s)' % (name, key), key)
        self.field.setCurrentIndex(max(0, self.field.findData(selected)))

    def add_library(self):
        path = choose_dir(self, 'all-libraries-search-add', _('Choose a calibre library folder'))
        if not path:
            return
        if not os.path.exists(search.db_path(path)):
            return error_dialog(self, _('Not a library'), _('There is no metadata.db in that folder.'), show=True)
        prefs['extra_libraries'] = prefs['extra_libraries'] + [path]
        self.refresh_libraries()

    def remove_library(self):
        item = self.libraries.currentItem()
        if item is None:
            return
        path = canonical(item.data(PATH_ROLE))
        keep = [p for p in prefs['extra_libraries'] if canonical(p) != path]
        if len(keep) == len(prefs['extra_libraries']):
            return error_dialog(self, _('Cannot remove'), _(
                'calibre already knows this library. Uncheck it to leave it out of the search.'), show=True)
        prefs['extra_libraries'] = keep
        self.refresh_libraries()
    # }}}

    # searching {{{
    def stop_search(self):
        if self.worker is not None:
            self.worker.cancelled = True
            for signal in (self.worker.found, self.worker.progress, self.worker.failed, self.worker.finished):
                signal.disconnect()
            self.worker.wait()
            self.worker = None

    def use_selected_book(self):
        if not self.search_selected():
            self.status.setText(_('Select a single book in calibre.'))

    def search_title(self, title):
        # quotes cannot be escaped in a query, so they split the title into phrases
        phrases = [p.strip().lstrip('-').strip() for p in title.split('"')]
        self.query.setText(' '.join('"%s"' % p for p in phrases if p))
        self.field.setCurrentIndex(self.field.findData('title'))
        self.query.selectAll()
        self.start_search()

    def checked_libraries(self):
        return [i.data(PATH_ROLE) for i in self.items() if i.checkState() == Qt.CheckState.Checked]

    def reset_results(self, columns):
        self.stop_search()
        self.basic_columns = columns
        self.model.clear()
        self.show_columns(columns)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
        self.clear_details()
        self.errors = []
        self.status.setToolTip('')

    def run_worker(self, worker, found):
        self.worker = worker
        worker.progress.connect(self.status.setText)
        worker.found.connect(found)
        worker.failed.connect(self.library_failed)
        worker.finished.connect(self.search_finished)
        self.update_buttons()
        worker.start()

    def start_search(self):
        query = self.query.text().strip()
        libraries = self.checked_libraries()
        field = self.field.currentData()
        columns = list(self.model.base_columns)
        if field.startswith('#'):  # show the column being searched next to the title
            columns.insert(2, (field, self.field.currentText()))
        self.reset_results(columns)
        self.duplicates_shown = False
        if not query or not libraries:
            self.status.setText(_('Type something and check at least one library.'))
            return self.update_buttons()
        self.searched = query
        self.run_worker(Worker(self, self.cache, libraries, field, query), self.add_results)

    def find_duplicates(self):
        libraries = self.checked_libraries()
        self.reset_results(list(self.model.base_columns))
        self.duplicates_shown = True
        if not libraries:
            self.status.setText(_('Check at least one library.'))
            return self.update_buttons()
        self.searched = _('Duplicates')
        self.run_worker(DuplicatesWorker(self, self.cache, libraries), self.add_duplicates)

    def add_duplicates(self, groups):
        self.table.setAlternatingRowColors(False)  # the colors show the groups
        self.model.add_groups(groups)
        self.table.selectRow(0)
        self.update_buttons()

    def add_results(self, books):
        self.model.add(books)
        if not self.table.currentIndex().isValid():
            self.table.selectRow(0)
        self.update_buttons()

    def library_failed(self, library, error):
        self.errors.append('%s: %s' % (library_name(library), error))

    def search_finished(self):
        libraries = len({b['library'] for b in self.model.books})
        if self.duplicates_shown:
            text = _('{0} groups of duplicates ({1} books) in {2} libraries.').format(
                len(set(self.model.groups.values())), len(self.model.books), libraries)
        else:
            text = _('{0} books found in {1} libraries.').format(len(self.model.books), libraries)
        if self.errors:
            text += ' ' + _('Could not read {0} (hover to see why).').format(len(self.errors))
            self.status.setToolTip('\n'.join(self.errors))
        self.status.setText(text)
        if self.view_box.currentData() != 'basic':
            self.apply_view()
    # }}}

    # columns {{{
    def show_columns(self, columns):
        widths = {'library_name': 110, 'id': 60, 'title': 230, 'authors': 170}
        widths.update(self.widths)
        self.setting_widths = True
        try:
            self.model.set_columns(columns)
            for i, (key, _label) in enumerate(columns):
                self.table.setColumnWidth(i, widths.get(key, 180 if key.startswith('#') else 130))
        finally:
            self.setting_widths = False

    def column_resized(self, section, old, new):
        # the last column is stretched by Qt to fill the table, its width is not the user's
        if not self.setting_widths and new > 0 and section < len(self.model.columns) - 1:
            self.widths[self.model.columns[section][0]] = new
            self.widths_timer.start()

    def save_widths(self):
        self.widths_timer.stop()
        if prefs['widths'] != self.widths:
            prefs['widths'] = dict(self.widths)

    def save_state(self):
        self.save_widths()
        prefs['geometry'] = bytearray(self.saveGeometry())
        prefs['splitter'] = bytearray(self.splitter.saveState())

    def settings_changed(self):
        self.widths_timer.stop()
        self.widths = dict(prefs['widths'])  # they may have been restored
        self.show_columns(self.model.columns)

    def apply_view(self):
        books, view = self.model.books, self.view_box.currentData()
        if view == 'all':
            try:
                load_comments(books)
            except Exception:
                traceback.print_exc()  # the column stays empty for the library that failed
            columns = all_columns(books)
        elif view == 'identifiers':
            columns = identifier_columns(books)
        else:
            columns = self.basic_columns
        current = self.current_book()
        self.table.horizontalHeader().setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
        self.show_columns(columns)
        if current is not None:
            self.table.selectRow(next(i for i, b in enumerate(books) if b is current))

    def view_changed(self, *args):
        prefs['columns'] = self.view_box.currentData()
        self.apply_view()
    # }}}

    # copying {{{
    def copy_metadata(self):
        book = self.current_book()
        if book is None:
            return

        def stop(message):
            error_dialog(self, _('Copy metadata'), message, show=True)

        if self.gui.current_view() is not self.gui.library_view:
            return stop(_('Show the library (not the device) in calibre.'))
        ids = self.gui.library_view.get_selected_ids()
        if len(ids) != 1:
            return stop(_('Select in calibre the one book that must receive the metadata.'))
        dest_id = ids[0]
        current = self.gui.current_db.library_path
        if dest_id == book['id'] and canonical(current) == canonical(book['library']):
            return stop(_('The result and the selected book are the same book.'))
        db = self.gui.current_db.new_api
        try:
            source = search.read_raw(book['library'], book['id'])
            rows, missing = copy_metadata.differences(source, db, dest_id)
        except Exception as e:
            traceback.print_exc()
            return stop('%s: %s' % (type(e).__name__, e))
        if not rows:
            text = _('The selected book has nothing to receive from this result.')
            if missing:
                text += ' ' + _('Not offered, the current library has no matching column: {0}').format(
                    ', '.join(missing))
            return info_dialog(self, _('Copy metadata'), text, show=True)

        def describe(title, authors, library):
            return '%s - %s (%s)' % (title, authors, library)

        d = copy_metadata.CopyDialog(
            self, describe(book['title'], book['authors'], book['library_name']),
            describe(db.field_for('title', dest_id), ' & '.join(db.field_for('authors', dest_id)),
                     library_name(current)), rows, missing)
        if d.exec() != QDialog.DialogCode.Accepted:
            return
        if canonical(self.gui.current_db.library_path) != canonical(current) or not db.has_id(dest_id):
            return stop(_('The library changed. Nothing was copied.'))
        chosen = d.chosen()
        errors = copy_metadata.apply(db, dest_id, chosen)
        view = self.gui.library_view
        view.model().refresh_ids([dest_id], current_row=view.currentIndex().row())
        self.gui.tags_view.recount()
        if errors:
            return stop(_('Some fields could not be written:') + '\n' + '\n'.join(errors))
        self.status.setText(_('{0} fields copied.').format(len(chosen)))
    # }}}

    # results {{{
    def current_book(self):
        index = self.table.currentIndex()
        return self.model.books[index.row()] if index.isValid() else None

    def update_buttons(self):
        book = self.current_book()
        self.go_button.setEnabled(book is not None)
        self.read_button.setEnabled(book is not None and bool(book['files']))
        self.copy_button.setEnabled(book is not None)
        self.export_button.setEnabled(bool(self.model.books))

    def clear_details(self):
        self.cover.clear()
        self.details.clear()

    def show_details(self, *args):
        self.clear_details()
        self.update_buttons()
        book = self.current_book()
        if book is None:
            return
        pixmap = QPixmap(os.path.join(book['library'], book['path'], 'cover.jpg'))
        if pixmap.isNull():
            self.cover.setText(_('No cover'))
        else:
            self.cover.setPixmap(pixmap.scaled(max(200, self.cover.width()), 260, Qt.AspectRatioMode.KeepAspectRatio,
                                               Qt.TransformationMode.SmoothTransformation))
        self.details.setHtml(self.details_html(book))

    def details_html(self, book):
        rows = []

        def add(label, value):  # value is already HTML
            rows.append('<tr><td style="padding-right:8px"><b>%s</b></td><td>%s</td></tr>' % (escape(label), value))

        for label, key in ((_('Library'), 'library_name'), (_('Series'), 'series'), (_('Tags'), 'tags'),
                           (_('Publisher'), 'publisher'), (_('Published'), 'pubdate'),
                           (_('Languages'), 'languages'), (_('Rating'), 'rating'), (_('Formats'), 'formats')):
            if book[key]:
                add(label, escape(str(book[key])))
        if book['idmap']:
            links = {}
            try:
                links = {kind.lower(): url for _name, kind, _value, url in urls_from_identifiers(book['idmap'])}
            except Exception:
                traceback.print_exc()  # shown without links
            add(_('Identifiers'), '<br>'.join(
                '<a href="%s">%s</a>' % (escape(links[k.lower()], True), escape('%s:%s' % (k, v)))
                if k.lower() in links else escape('%s:%s' % (k, v)) for k, v in sorted(book['idmap'].items())))
        for key, value in book['custom'].items():
            add(book['column_names'][key], escape(value))
        try:
            comments = comments_to_html(search.read_comments(book['library'], book['id']) or '')
        except Exception:
            traceback.print_exc()
            comments = ''
        return '<h3 style="margin-bottom:0">%s</h3><p style="margin-top:2px"><i>%s</i></p><table>%s</table>%s' % (
            escape(book['title']), escape(book['authors']), ''.join(rows), comments)

    def open_link(self, url):
        if url.scheme() in ('http', 'https'):
            open_url(url)

    def context_menu(self, pos):
        index = self.table.indexAt(pos)
        if index.isValid():
            self.table.setCurrentIndex(index)
            self.result_menu(index).exec(self.table.viewport().mapToGlobal(pos))

    def result_menu(self, index):
        book = self.model.books[index.row()]
        m = QMenu(self)

        def add(menu, text, slot, icon=None, enabled=True):
            a = menu.addAction(QIcon.ic(icon) if icon else QIcon(), text.replace('&', '&&'))
            a.triggered.connect(lambda *args: slot())
            a.setEnabled(enabled)

        def copy(text):
            return lambda: QApplication.clipboard().setText(text)

        add(m, _('Go to book'), self.go_to_book, 'library.png')
        add(m, _('Read'), self.read_book, 'view.png', bool(book['files']))
        add(m, _('Open folder'), self.open_folder, 'document_open.png')
        m.addSeparator()
        add(m, _('Copy metadata…'), self.copy_metadata, 'edit-copy.png')
        ids = m.addMenu(QIcon.ic('identifiers.png'), _('Copy identifier'))
        ids.setEnabled(bool(book['idmap']))
        for kind, value in sorted(book['idmap'].items()):
            add(ids, '%s:%s' % (kind, value), copy(value))
        cell = str(self.model.data(index) or '')
        add(m, _('Copy the text of this cell'), copy(cell), None, bool(cell))
        return m

    def go_to_book(self):
        book = self.current_book()
        if book is None:
            return
        if canonical(self.gui.current_db.library_path) != canonical(book['library']):
            self.gui.iactions['Choose Library'].switch_requested(book['library'].replace(os.sep, '/'))
            if canonical(self.gui.current_db.library_path) != canonical(book['library']):
                return  # calibre refused to switch and has already said why
        # make sure nothing hides the book
        self.gui.apply_virtual_library('')
        self.gui.search.clear()
        if not self.gui.library_view.select_rows([book['id']]):
            return error_dialog(self, _('Book not found'), _(
                'The book is not visible in this library. Check whether a library restriction is active.'), show=True)
        self.gui.raise_()
        self.gui.activateWindow()

    def read_book(self):
        book = self.current_book()
        if book is None or not book['files']:
            return
        files = dict(book['files'])
        order = [f.upper() for f in gprefs.get('input_format_order', [])] + ['EPUB', 'AZW3', 'MOBI', 'PDF']
        fmt = next((f for f in order if f in files), book['files'][0][0])
        path = os.path.join(book['library'], book['path'], files[fmt] + '.' + fmt.lower())
        if not os.path.exists(path):
            return error_dialog(self, _('File not found'), path, show=True)
        self.gui.iactions['View']._view_file(path)

    def open_folder(self):
        book = self.current_book()
        if book is not None:
            open_local_file(os.path.join(book['library'], book['path']))

    def export_name(self):
        """The searched text plus date and time, so that old exports are not overwritten."""
        text = ' '.join(self.searched.replace('"', ' ').split())[:80].strip(' .')
        name = sanitize_file_name(text) if text else 'search'
        return '%s %s.csv' % (name, datetime.now().strftime('%Y-%m-%d %H%M%S'))

    def export_csv(self):
        path = choose_save_file(self, 'all-libraries-search-csv', _('Export CSV…'),
                                filters=[('CSV', ['csv'])], all_files=False, initial_filename=self.export_name())
        if not path:
            return
        try:
            load_comments(self.model.books)
        except Exception as e:  # do not write a file with silently missing data
            traceback.print_exc()
            error_dialog(self, _('Could not save'), '%s: %s' % (type(e).__name__, e), show=True)
            return
        columns = all_columns(self.model.books)
        try:
            with open(path, 'w', newline='', encoding='utf-8-sig') as f:  # BOM: Excel reads accents right
                writer = csv.writer(f)
                writer.writerow([label for _k, label in columns])
                writer.writerows([b.get(k, '') for k, _label in columns] for b in self.model.books)
        except OSError as e:
            error_dialog(self, _('Could not save'), str(e), show=True)
    # }}}

    def done(self, result):
        self.save_state()
        self.stop_search()
        super().done(result)
