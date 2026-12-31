"""Copy chosen fields from a search result to a book of the current library.

The source library is only read. The destination is written through calibre's own API.
"""
import traceback

from calibre.utils.config_base import tweaks
from calibre.utils.date import is_date_undefined
from calibre.utils.html2text import html2text
from qt.core import (QAbstractItemView, QDialog, QDialogButtonBox, QHeaderView, QLabel,
                     QPushButton, Qt, QTableWidget, QTableWidgetItem, QVBoxLayout)

load_translations()


def is_empty(value):
    if isinstance(value, bool):
        return False
    if hasattr(value, 'year'):
        return is_date_undefined(value)
    return value is None or value == '' or value == 0 or (hasattr(value, '__len__') and not len(value))


def display(kind, value):
    """Readable text of a raw value. It is also what decides whether two values differ."""
    if isinstance(value, tuple):  # series: (name, number)
        return '%s [%g]' % (value[0], value[1]) if value[0] else ''
    if is_empty(value):
        return ''
    if kind == 'bool':
        return _('Yes') if value else _('No')
    if kind == 'rating':
        return '%g' % (value / 2)
    if kind == 'datetime':
        return value.astimezone().strftime('%Y-%m-%d') if value.year > 1970 else value.strftime('%Y-%m-%d')
    if kind == 'comments':
        return html2text(value).strip()
    if kind == 'authors':
        return ' & '.join(value)
    if isinstance(value, (list, tuple)):
        return ', '.join(value)
    return str(value)


def differences(source, db, dest_id):
    """Compare the source fields with a book of the current library.

    Return (rows, missing): rows are the fields that have a value in the source and a different
    one here; missing are custom columns of the source that the current library cannot take.
    """
    rows, missing = [], []

    def add(label, kind, new, old, writes):
        new_text, old_text = display(kind, new), display(kind, old)
        if kind == 'tags':
            same = set(new) <= set(old) and set(old) <= set(new)
        else:
            same = new_text == old_text
        if new_text and not same:
            rows.append({'label': label, 'old': old_text, 'new': new_text, 'writes': writes})

    def series(name):
        return db.field_for(name, dest_id) or '', db.field_for(name + '_index', dest_id) or 1

    for name, label, kind in (('title', _('Title'), 'text'), ('authors', _('Authors'), 'authors'),
                              ('series', _('Series'), 'series'), ('tags', _('Tags'), 'tags'),
                              ('publisher', _('Publisher'), 'text'), ('pubdate', _('Published'), 'datetime'),
                              ('rating', _('Rating'), 'rating'), ('languages', _('Languages'), 'list'),
                              ('comments', _('Comments'), 'comments')):
        new = source['fields'].get(name)
        if new is None:
            continue
        if kind == 'series':
            add(label, kind, new, series(name), [(name, new[0]), (name + '_index', new[1])])
            continue
        old = db.field_for(name, dest_id)
        if kind in ('tags', 'authors', 'list'):
            old = list(old or ())
        add(label, kind, new, old, [(name, new)])

    # One row per identifier type, so that each one can be copied on its own
    here = db.field_for('identifiers', dest_id) or {}
    for key, value in sorted(source['fields'].get('identifiers', {}).items()):
        add(_('Identifier: {0}').format(key), 'text', value, here.get(key, ''), [('identifiers', (key, value))])

    for key, column in sorted(source['custom'].items(), key=lambda x: x[1]['name'].lower()):
        kind, new = column['datatype'], column['value']
        meta = db.field_metadata.all_metadata().get(key)
        label = '%s (%s)' % (column['name'], key)
        if (meta is None or meta['datatype'] != kind
                or bool(meta['is_multiple']) != column['is_multiple']):
            missing.append(label)
            continue
        if kind == 'enumeration' and new not in meta['display'].get('enum_values', ()):
            missing.append(label)
            continue
        if kind == 'series':
            add(label, kind, new, series(key), [(key, new[0]), (key + '_index', new[1])])
            continue
        old = db.field_for(key, dest_id)
        if column['is_multiple']:
            old = list(old or ())
        add(label, kind, new, old, [(key, new)])
    return rows, missing


def apply(db, dest_id, rows):
    """Write the chosen rows. Return the list of errors."""
    writes, identifiers = [], {}
    for row in rows:
        for name, value in row['writes']:
            if name == 'identifiers':
                identifiers[value[0]] = value[1]
            else:
                writes.append((name, value))
    if identifiers:  # keep the identifiers that were not chosen
        merged = dict(db.field_for('identifiers', dest_id) or {})
        merged.update(identifiers)
        writes.append(('identifiers', merged))
    errors = []
    for name, value in writes:  # a series always comes before its number
        try:
            db.set_field(name, {dest_id: value})
        except Exception as e:
            traceback.print_exc()
            errors.append('%s: %s: %s' % (name, type(e).__name__, e))
    return errors


class CopyDialog(QDialog):

    def __init__(self, parent, source_text, dest_text, rows, missing):
        super().__init__(parent)
        self.rows = rows
        # calibre's own Paste metadata skips these. Here they are marked, but can still be checked
        excluded = set(tweaks.get('exclude_fields_on_paste') or ())
        self.excluded = [row['writes'][0][0] in excluded for row in rows]
        self.setWindowTitle(_('Copy metadata'))
        self.resize(850, 500)
        layout = QVBoxLayout(self)
        header = QLabel(_('From: {0}\nTo: {1}').format(source_text, dest_text), self)
        header.setTextFormat(Qt.TextFormat.PlainText)
        header.setWordWrap(True)
        layout.addWidget(header)

        t = self.table = QTableWidget(len(rows), 3, self)
        t.setHorizontalHeaderLabels([_('Field'), _('Current value'), _('New value')])
        t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        t.verticalHeader().setVisible(False)
        t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        t.horizontalHeader().setStretchLastSection(True)
        for i, row in enumerate(rows):
            label = row['label']
            if self.excluded[i]:
                label = _('{0} (excluded in calibre)').format(label)
            for j, text in enumerate((label, row['old'], row['new'])):
                item = QTableWidgetItem(' '.join(text.split()))
                item.setToolTip(Qt.convertFromPlainText(text) if text else '')
                if j == 0:
                    item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                    item.setCheckState(Qt.CheckState.Unchecked)
                t.setItem(i, j, item)
        for i, width in enumerate((330, 230)):
            t.setColumnWidth(i, width)
        layout.addWidget(t, 1)

        if any(self.excluded):
            note = QLabel(_('Fields marked as excluded are in the calibre tweak "Exclude fields when '
                            'copy/pasting metadata". Check them only if you want to copy them anyway.'), self)
            note.setWordWrap(True)
            layout.addWidget(note)

        if missing:
            note = QLabel(_('Not offered, the current library has no matching column: {0}').format(
                ', '.join(missing)), self)
            note.setTextFormat(Qt.TextFormat.PlainText)
            note.setWordWrap(True)
            layout.addWidget(note)

        box = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel, self)
        empty = QPushButton(_('Check the empty ones'), self)
        empty.setAutoDefault(False)
        empty.clicked.connect(lambda *args: self.check_empty())
        box.addButton(empty, QDialogButtonBox.ButtonRole.ActionRole)
        self.ok = box.addButton(_('Copy'), QDialogButtonBox.ButtonRole.AcceptRole)
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)
        layout.addWidget(box)
        t.itemChanged.connect(lambda *args: self.update_ok())
        self.update_ok()

    def check_empty(self):
        for i, row in enumerate(self.rows):
            if not row['old'] and not self.excluded[i]:
                self.table.item(i, 0).setCheckState(Qt.CheckState.Checked)

    def chosen(self):
        return [row for i, row in enumerate(self.rows)
                if self.table.item(i, 0).checkState() == Qt.CheckState.Checked]

    def update_ok(self):
        self.ok.setEnabled(bool(self.chosen()))
