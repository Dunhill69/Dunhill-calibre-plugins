from calibre.utils.config import JSONConfig
from qt.core import (QButtonGroup, QCheckBox, QComboBox, QFormLayout, QGroupBox, QLabel, QLineEdit,
                     QPushButton, QRadioButton, QVBoxLayout, QWidget)

load_translations()

DEFAULT_IDS = 'isbn, goodreads, amazon, asin, mobi-asin, google, epl'

prefs = JSONConfig('plugins/all_libraries_search')
prefs.defaults['extra_libraries'] = []
prefs.defaults['unchecked'] = []
prefs.defaults['all_columns'] = False  # 1.5.0, replaced by 'columns'
prefs.defaults['columns'] = ''
prefs.defaults['widths'] = {}
prefs.defaults['geometry'] = None
prefs.defaults['splitter'] = None
prefs.defaults['search_on_open'] = True
prefs.defaults['duplicates_by'] = 'title_author'
prefs.defaults['duplicates_where'] = 'all'
prefs.defaults['duplicates_ids'] = DEFAULT_IDS


def identifier_types(text):
    return [t.strip().lower() for t in text.split(',') if t.strip()]


class ConfigWidget(QWidget):

    def __init__(self):
        super().__init__()
        self.reset_widths = False
        layout = QVBoxLayout(self)

        box = QGroupBox(_('Window'), self)
        layout.addWidget(box)
        inner = QVBoxLayout(box)
        self.on_open = QCheckBox(_('Search for the book selected in calibre when opening'), box)
        self.on_open.setChecked(prefs['search_on_open'])
        inner.addWidget(self.on_open)
        self.reset_button = QPushButton(_('Restore the default column widths'), box)
        self.reset_button.setAutoDefault(False)
        self.reset_button.clicked.connect(self.reset_clicked)
        inner.addWidget(self.reset_button)

        box = QGroupBox(_('Two books are duplicates when they have:'), self)
        layout.addWidget(box)
        inner = QVBoxLayout(box)
        self.methods = {}
        group = QButtonGroup(self)
        for key, label, tip in (
                ('title_author', _('The same title and the same authors'),
                 _('Upper case, accents and the order of the names do not matter')),
                ('similar', _('A similar title and the same authors'),
                 _('Articles, punctuation and subtitles are also ignored. Volume numbers are not')),
                ('identifier', _('An identifier in common, even if the title is different'), '')):
            b = self.methods[key] = QRadioButton(label, box)
            b.setToolTip(tip)
            group.addButton(b)
            inner.addWidget(b)
        form = QFormLayout()
        self.ids = QLineEdit(prefs['duplicates_ids'], box)
        self.ids.setMinimumWidth(380)
        form.addRow(_('Identifiers to compare:'), self.ids)
        inner.addLayout(form)
        note = QLabel(_('Separate them with commas. Use only identifiers that are unique for each book.'), box)
        note.setWordWrap(True)
        inner.addWidget(note)
        self.methods['identifier'].toggled.connect(self.ids.setEnabled)
        self.ids.setEnabled(False)
        self.methods.get(prefs['duplicates_by'], self.methods['title_author']).setChecked(True)

        form = QFormLayout()
        self.where = QComboBox(box)
        for key, label in (('all', _('In all the checked libraries')),
                           ('between', _('Only between different libraries')),
                           ('within', _('Only inside each library'))):
            self.where.addItem(label, key)
        self.where.setCurrentIndex(max(0, self.where.findData(prefs['duplicates_where'])))
        form.addRow(_('Look for them:'), self.where)
        inner.addLayout(form)
        layout.addStretch(1)

    def reset_clicked(self, *args):
        self.reset_widths = True
        self.reset_button.setEnabled(False)
        self.reset_button.setText(_('The widths will be restored when you accept'))

    def save_settings(self):
        prefs['search_on_open'] = self.on_open.isChecked()
        prefs['duplicates_by'] = next(k for k, b in self.methods.items() if b.isChecked())
        prefs['duplicates_where'] = self.where.currentData()
        # an empty list would never find anything
        prefs['duplicates_ids'] = ', '.join(identifier_types(self.ids.text())) or DEFAULT_IDS
        if self.reset_widths:
            prefs['widths'] = {}
