import csv
import os
import traceback
from datetime import datetime

from calibre.gui2 import choose_dir, choose_save_file, error_dialog, gprefs, open_local_file
from calibre.utils.config import JSONConfig
from calibre.utils.filenames import sanitize_file_name
from calibre.utils.html2text import html2text
from qt.core import (QAbstractItemView, QAbstractTableModel, QComboBox, QDialog, QHBoxLayout,
                     QHeaderView, QKeySequence, QLabel, QLineEdit, QListWidget, QListWidgetItem,
                     QPixmap, QPlainTextEdit, QPushButton, QShortcut, QSplitter, Qt, QTableView,
                     QThread, QVBoxLayout, QWidget, pyqtSignal)

from calibre_plugins.all_libraries_search import search

load_translations()
search.YES, search.NO = _('Yes'), _('No')

prefs = JSONConfig('plugins/all_libraries_search')
prefs.defaults['extra_libraries'] = []
prefs.defaults['unchecked'] = []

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


class Model(QAbstractTableModel):

    def __init__(self, parent):
        super().__init__(parent)
        self.books = []
        self.base_columns = [('library_name', _('Library')), ('title', _('Title')), ('authors', _('Authors')),
                        ('series', _('Series')), ('tags', _('Tags')), ('formats', _('Formats'))]
        self.columns = list(self.base_columns)

    def rowCount(self, parent=None):
        return 0 if parent is not None and parent.isValid() else len(self.books)

    def columnCount(self, parent=None):
        return 0 if parent is not None and parent.isValid() else len(self.columns)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if index.isValid() and role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.ToolTipRole):
            return self.books[index.row()].get(self.columns[index.column()][0], '')

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return self.columns[section][1]

    def clear(self):
        self.beginResetModel()
        self.books = []
        self.endResetModel()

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
        else:
            def func(b):
                return search.normalize(b.get(key, ''))
        self.layoutAboutToBeChanged.emit()
        self.books.sort(key=func, reverse=order == Qt.SortOrder.DescendingOrder)
        self.layoutChanged.emit()


class SearchDialog(QDialog):

    def __init__(self, gui, icon, search_selected):
        super().__init__(gui)
        self.gui, self.icon = gui, icon
        self.search_selected = search_selected
        self.cache = search.Cache()
        self.worker = None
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
        self.search_button = self.button(_('Search'), self.start_search)
        top.addWidget(self.query, 1)
        top.addWidget(self.field)
        top.addWidget(self.search_button)
        selected = self.button(_('Selected book'), self.use_selected_book)
        selected.setToolTip(_('Search for the title of the book selected in calibre'))
        top.addWidget(selected)

        left = QWidget(self)
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.addWidget(QLabel(_('Libraries to search:')))
        self.libraries = QListWidget(left)
        self.libraries.itemChanged.connect(self.library_toggled)
        ll.addWidget(self.libraries, 1)
        row = QHBoxLayout()
        row.addWidget(self.button(_('Add folder…'), self.add_library))
        row.addWidget(self.button(_('Remove'), self.remove_library))
        ll.addLayout(row)

        self.model = Model(self)
        self.table = QTableView(self)
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setStretchLastSection(True)
        header.setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
        self.table.setSortingEnabled(True)
        for i, width in enumerate((110, 230, 170, 130, 130)):
            self.table.setColumnWidth(i, width)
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
        self.details = QPlainTextEdit(right)
        self.details.setReadOnly(True)
        rl.addWidget(self.cover)
        rl.addWidget(self.details, 1)

        splitter = QSplitter(self)
        for w in (left, self.table, right):
            splitter.addWidget(w)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([200, 700, 250])

        bottom = QHBoxLayout()
        self.status = QLabel(self)
        bottom.addWidget(self.status, 1)
        self.go_button = self.button(_('Go to book'), self.go_to_book)
        self.read_button = self.button(_('Read'), self.read_book)
        self.folder_button = self.button(_('Open folder'), self.open_folder)
        self.export_button = self.button(_('Export CSV…'), self.export_csv)
        for b in (self.go_button, self.read_button, self.folder_button, self.export_button,
                  self.button(_('About'), self.about)):
            bottom.addWidget(b)

        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(splitter, 1)
        layout.addLayout(bottom)
        self.update_buttons()
        self.query.setFocus()

    def button(self, text, slot):
        b = QPushButton(text, self)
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

    def start_search(self):
        query = self.query.text().strip()
        libraries = [i.data(PATH_ROLE) for i in self.items() if i.checkState() == Qt.CheckState.Checked]
        self.stop_search()
        field = self.field.currentData()
        self.model.columns = list(self.model.base_columns)
        if field.startswith('#'):  # show the column being searched next to the title
            self.model.columns.insert(2, (field, self.field.currentText()))
        self.model.clear()
        if field.startswith('#'):
            self.table.setColumnWidth(2, 180)
        self.table.horizontalHeader().setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
        self.clear_details()
        self.errors = []
        self.status.setToolTip('')
        if not query or not libraries:
            self.status.setText(_('Type something and check at least one library.'))
            return self.update_buttons()
        self.searched = query
        self.worker = Worker(self, self.cache, libraries, field, query)
        self.worker.progress.connect(self.status.setText)
        self.worker.found.connect(self.add_results)
        self.worker.failed.connect(self.library_failed)
        self.worker.finished.connect(self.search_finished)
        self.update_buttons()
        self.worker.start()

    def add_results(self, books):
        self.model.add(books)
        if not self.table.currentIndex().isValid():
            self.table.selectRow(0)
        self.update_buttons()

    def library_failed(self, library, error):
        self.errors.append('%s: %s' % (library_name(library), error))

    def search_finished(self):
        libraries = len({b['library'] for b in self.model.books})
        text = _('{0} books found in {1} libraries.').format(len(self.model.books), libraries)
        if self.errors:
            text += ' ' + _('Could not read {0} (hover to see why).').format(len(self.errors))
            self.status.setToolTip('\n'.join(self.errors))
        self.status.setText(text)
    # }}}

    # results {{{
    def current_book(self):
        index = self.table.currentIndex()
        return self.model.books[index.row()] if index.isValid() else None

    def update_buttons(self):
        book = self.current_book()
        self.go_button.setEnabled(book is not None)
        self.folder_button.setEnabled(book is not None)
        self.read_button.setEnabled(book is not None and bool(book['files']))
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
            self.cover.setPixmap(pixmap.scaled(230, 260, Qt.AspectRatioMode.KeepAspectRatio,
                                               Qt.TransformationMode.SmoothTransformation))
        lines = [book['title'], book['authors']]
        for label, key in ((_('Series'), 'series'), (_('Publisher'), 'publisher'),
                           (_('Languages'), 'languages'), (_('Identifiers (ISBN…)'), 'identifiers')):
            if book[key]:
                lines.append('%s: %s' % (label, book[key]))
        for key, value in book['custom'].items():
            lines.append('%s: %s' % (book['column_names'][key], value))
        try:
            comments = search.read_comments(book['library'], book['id'])
        except Exception:
            comments = ''
        if comments:
            lines += ['', html2text(comments).strip()]
        self.details.setPlainText('\n'.join(lines))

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
        # The ID is only unique inside its library, so both go first
        columns = [('library_name', _('Library')), ('id', _('ID')), ('title', _('Title')),
                   ('authors', _('Authors')), ('series', _('Series')), ('tags', _('Tags')),
                   ('publisher', _('Publisher')), ('pubdate', _('Published')),
                   ('timestamp', _('Date added')), ('languages', _('Languages')), ('rating', _('Rating')),
                   ('identifiers', _('Identifiers')), ('formats', _('Formats')), ('comments', _('Comments'))]
        custom = {}
        for b in self.model.books:
            for key in b['custom']:
                custom.setdefault(key, b['column_names'][key])
        columns += sorted(custom.items(), key=lambda x: search.normalize(x[1]))
        comments = {}
        for library in {b['library'] for b in self.model.books}:
            try:
                comments[library] = search.all_comments(library)
            except Exception as e:  # do not write a file with silently missing data
                traceback.print_exc()
                error_dialog(self, _('Could not save'), '%s: %s' % (type(e).__name__, e), show=True)
                return
        rows = [dict(b, comments=comments[b['library']].get(b['id'], '')) for b in self.model.books]
        try:
            with open(path, 'w', newline='', encoding='utf-8-sig') as f:  # BOM: Excel reads accents right
                writer = csv.writer(f)
                writer.writerow([label for _k, label in columns])
                writer.writerows([b.get(k, '') for k, _label in columns] for b in rows)
        except OSError as e:
            error_dialog(self, _('Could not save'), str(e), show=True)
    # }}}

    def about(self):
        from calibre_plugins.all_libraries_search.about import AboutDialog
        AboutDialog(self, self.icon).exec()

    def done(self, result):
        self.stop_search()
        super().done(result)
