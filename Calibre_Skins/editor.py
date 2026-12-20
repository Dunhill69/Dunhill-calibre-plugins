#!/usr/bin/env python
# -*- coding: utf-8 -*-

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

import copy
import json
import os

from qt.core import (QApplication, QCheckBox, QColor, QColorDialog, QComboBox,
                     QDateEdit, QDialog, QDialogButtonBox, QFormLayout,
                     QGridLayout, QGroupBox, QHBoxLayout, QIcon, QInputDialog,
                     QLabel, QLineEdit, QListWidget, QListWidgetItem, QMenu,
                     QPainter, QPixmap, QPlainTextEdit, QProgressBar,
                     QPushButton, QRadioButton, QSize, QSlider, QSpinBox, Qt,
                     QTabWidget, QTimer, QToolButton, QVBoxLayout, QWidget)

from calibre.gui2 import choose_files, choose_save_file, error_dialog, question_dialog

from calibre_plugins.calibre_skins import skins as S
from calibre_plugins.calibre_skins.config import (current_skin, prefs,
                                                  set_current_skin)

try:
    load_translations()
except NameError:
    pass

ROLE_SKIN = Qt.ItemDataRole.UserRole


def swatch_tokens(t, accent=''):
    return _swatch_icon([t['window'], t['base'], accent or t['accent']])


def swatch(colors_key, accent=''):
    """A small icon showing a room: window, base and accent stripes."""
    if isinstance(colors_key, dict):
        return swatch_tokens(colors_key, accent)
    if colors_key in S.ROOMS:
        r = S.ROOMS[colors_key]
        cols = [r['window'], r['base'], accent or r['accent']]
    else:
        pal = S.engine.original_palette or QApplication.instance().palette()
        t = S.tokens_from_palette(pal)
        cols = [t['window'], t['base'], accent or t['accent']]
    return _swatch_icon(cols)


def _swatch_icon(cols):
    pm = QPixmap(30, 18)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setPen(QColor('#80808080'))
    for i, c in enumerate(cols):
        p.setBrush(QColor(c))
        p.drawRoundedRect(1 + i * 9, 1, 11, 15, 3, 3)
    p.end()
    return QIcon(pm)


class LabeledSlider(QWidget):

    def __init__(self, lo, hi, suffix='px', parent=None):
        QWidget.__init__(self, parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.slider = QSlider(Qt.Orientation.Horizontal, self)
        self.slider.setRange(lo, hi)
        self.label = QLabel(self)
        self.label.setMinimumWidth(42)
        self.suffix = suffix
        lay.addWidget(self.slider, 1)
        lay.addWidget(self.label)
        self.slider.valueChanged.connect(self._show)
        self._show(self.slider.value())

    def _show(self, v):
        self.label.setText('%d %s' % (v, self.suffix))

    def value(self):
        return self.slider.value()

    def setValue(self, v):
        self.slider.setValue(int(v))


def _samples():
    """Sample data for the previews (public-domain classics), translated."""
    books = [
        (_('Dracula'), 'Bram Stoker', _('Gothic classics'), 4,
         [_('Classic'), _('Horror'), _('Gothic'), _('Novel')]),
        (_('Frankenstein'), 'Mary Shelley', _('Gothic classics'), 5,
         [_('Classic'), _('Science fiction')]),
        (_('The Time Machine'), 'H. G. Wells', '', 4, [_('Science fiction')]),
        (_('Pride and Prejudice'), 'Jane Austen', '', 3, [_('Romance')]),
        (_('Treasure Island'), 'R. L. Stevenson', '', 4, [_('Adventure')]),
    ]
    synopsis = _('Jonathan Harker travels to Transylvania to complete the sale '
                 'of a house in London to the mysterious Count Dracula...')
    cats = [
        ('authors', _('Authors'), 463, ['Bram Stoker', 'Mary Shelley']),
        ('series', _('Series'), 172, []),
        ('tags', _('Tags'), 239, []),
        ('publisher', _('Publisher'), 246, []),
        ('languages', _('Languages'), 1, []),
        ('rating', _('Rating'), 4, []),
    ]
    return books, synopsis, cats


class PreviewPanel(QGroupBox):
    """A handful of real widgets, so every change is visible right here."""

    def __init__(self, parent=None):
        QGroupBox.__init__(self, _('Preview'), parent)
        self.setObjectName('calibre_skins_preview')
        outer = QVBoxLayout(self)
        hint = QLabel(_('Sample controls only: they do nothing. Change something '
                        'in Colours, Shape or Views and watch it here.'), self)
        hint.setWordWrap(True)
        hint.setEnabled(False)
        outer.addWidget(hint)
        g = QGridLayout()
        outer.addLayout(g)
        g.setVerticalSpacing(8)

        b1 = QPushButton(_('Accept'))
        b1.setDefault(True)
        b1.setAutoDefault(False)
        b2 = QPushButton(_('Normal'))
        b2.setAutoDefault(False)
        b3 = QPushButton(_('Disabled'))
        b3.setEnabled(False)
        row = QHBoxLayout()
        row.setSpacing(8)
        for b in (b1, b2, b3):
            row.addWidget(b)
        g.addLayout(row, 0, 0, 1, 2)

        tb = QToolButton()
        tb.setText(_('Tool button'))
        tb.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)
        m = QMenu(tb)
        a = m.addAction(_('Checked option'))
        a.setCheckable(True)
        a.setChecked(True)
        m.addAction(_('Another option'))
        m.addSeparator()
        sub = m.addMenu(_('Submenu'))
        sub.addAction(_('Item'))
        tb.setMenu(m)
        g.addWidget(tb, 1, 0)
        le = QLineEdit()
        le.setPlaceholderText(_('Search the library...'))
        g.addWidget(le, 1, 1)

        c1 = QCheckBox(_('Checked'))
        c1.setChecked(True)
        c2 = QCheckBox(_('Mixed'))
        c2.setTristate(True)
        c2.setCheckState(Qt.CheckState.PartiallyChecked)
        r1 = QRadioButton(_('Option A'))
        r1.setChecked(True)
        r2 = QRadioButton(_('Option B'))
        row = QHBoxLayout()
        for w in (c1, c2, r1, r2):
            row.addWidget(w)
        row.addStretch(1)
        g.addLayout(row, 2, 0, 1, 2)

        cb = QComboBox()
        cb.addItems([_('Title'), _('Author'), _('Series'), _('Rating')])
        sp = QSpinBox()
        sp.setRange(0, 999)
        sp.setValue(42)
        de = QDateEdit()
        de.setCalendarPopup(True)
        row = QHBoxLayout()
        row.addWidget(cb, 2)
        row.addWidget(sp, 1)
        row.addWidget(de, 2)
        g.addLayout(row, 3, 0, 1, 2)

        sl = QSlider(Qt.Orientation.Horizontal)
        sl.setValue(60)
        pb = QProgressBar()
        pb.setValue(65)
        g.addWidget(sl, 4, 0)
        g.addWidget(pb, 4, 1)

        # Small previews of the views the skin changes (Views tab)
        from qt.core import QTableWidget, QTableWidgetItem, QTextBrowser, QTreeWidget, QTreeWidgetItem
        self.books, self.synopsis, cats = _samples()
        self.view_tabs = tabs = QTabWidget()
        self.details = QTextBrowser()
        self.details.setOpenLinks(False)
        self.details.setFrameShape(self.details.Shape.NoFrame)
        tabs.addTab(self.details, _('Details'))

        self.table = QTableWidget(len(self.books), 4)
        self.table.setSelectionBehavior(self.table.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setDefaultSectionSize(26)
        self.table.setEditTriggers(self.table.EditTrigger.NoEditTriggers)
        for r, (title, author, series, rating, _tags) in enumerate(self.books):
            for c, val in enumerate((title, author, series, '★' * rating)):
                self.table.setItem(r, c, QTableWidgetItem(val))
        self.table.setColumnWidth(0, 150)
        self.table.setColumnWidth(1, 120)
        self.table.setColumnWidth(2, 120)
        self.table.horizontalHeader().setSortIndicatorShown(True)
        self.table.horizontalHeader().setSortIndicator(0, Qt.SortOrder.AscendingOrder)
        self.table.selectRow(0)
        tabs.addTab(self.table, _('Book list'))

        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setRootIsDecorated(True)
        self.tree.setColumnCount(2)
        self.tree.setIconSize(QSize(20, 20))
        for key, label, count, children in cats:
            it = QTreeWidgetItem([label, ''])
            it.setData(0, Qt.ItemDataRole.UserRole, (key, label, count))
            for ch in children:
                QTreeWidgetItem(it, [ch, ''])
            self.tree.addTopLevelItem(it)
        self.tree.topLevelItem(0).setExpanded(True)
        self.tree.setCurrentItem(self.tree.topLevelItem(1))
        tabs.addTab(self.tree, _('Tag browser'))
        tabs.setMinimumHeight(260)
        g.addWidget(tabs, 5, 0, 1, 2)
        g.setRowStretch(5, 1)

    # ------------------------------------------------------------ live views

    def refresh(self, skin, t):
        for fn in (self._refresh_details, self._refresh_table, self._refresh_tree):
            try:
                fn(skin, t)
            except Exception:
                import traceback
                traceback.print_exc()

    def _refresh_details(self, skin, t):
        from calibre_plugins.calibre_skins import bd_skin as B
        on = skin['bd_style'] != 'calibre' and skin['bd_text']
        title, author, series, rating, tags = self.books[0]
        tag_links = ', '.join('<a href="search:%s">%s</a>' % (x, x) for x in tags)

        def row(rid, label, value, cls='value'):
            return ('<tr id="%s" class="datatype_text"><td class="title">%s</td>'
                    '<td class="%s">%s</td></tr>' % (rid, label, cls, value))
        html = ('<html><head></head><body class="vertical"><table class="fields">' +
                row('title', _('Title'), title) +
                row('authors', _('Authors'), '<a href="author:1">%s</a>' % author) +
                row('rating', _('Rating'), '★' * rating, 'rating value') +
                row('series', _('Series'), _('Book %(num)s of %(series)s') % dict(
                    num='I', series='<a href="search:s">%s</a>' % series)) +
                row('tags', _('Tags'), tag_links) +
                row('publisher', _('Publisher'), '<a href="search:p">Archibald Constable</a>') +
                row('pubdate', _('Published'), '1897') +
                row('languages', _('Languages'), _('English')) +
                row('formats', _('Formats'), '<a href="format:1:EPUB">EPUB</a>, <a href="format:1:MOBI">MOBI</a>') +
                '</table><div id="comments" class="comments"><h3 class="comments-heading">%s</h3>'
                '<p>%s</p></div></body></html>') % (_('Synopsis'), self.synopsis)
        base_css = ('table.fields td.title { font-style: italic; text-align: right; '
                    'padding-right: 6px; } td { vertical-align: top; }')
        if on:
            opts = dict(stars=skin['bd_stars'], comments_font=skin['bd_comments_font'],
                        series_num=skin.get('bd_series_num', 'link'),
                        align=skin.get('bd_align', 'auto'),
                        comments_size=skin['bd_comments_size'],
                        custom_css=skin.get('bd_custom_css', ''))
            font = self.details.font()
            html = B.transform_html(html, dict(
                unjustify=skin.get('bd_unjustify', True),
                header=skin['bd_header'], layout=skin['bd_layout'],
                tag_style=skin['bd_tag_style'],
                pill=lambda text, solid: B.draw_pill(text, solid, t, font),
                dropcap=lambda letter: B.draw_dropcap(letter, t, font)))
            css = base_css + '\n' + B.details_css(t, opts)
        else:
            css = base_css
        self.details.document().setDefaultStyleSheet(css)
        self.details.setHtml(html)

    def _refresh_table(self, skin, t):
        from calibre_plugins.calibre_skins import bl_skin as B
        on = skin['bl_style'] != 'calibre'
        heads = [_('Title'), _('Authors'), _('Series'), _('My rating')]
        two = on and skin['bl_two_line'] and skin['bl_header'] != 'calibre'
        self.table.setHorizontalHeaderLabels([B.two_lines(h) if two else h for h in heads])
        if on:
            self.table.setStyleSheet(B.list_sheet(t, dict(
                soft_selection=skin['bl_soft_selection'], header=skin['bl_header'],
                pill_size=skin.get('bl_pill_size', 'normal'))))
            align = {'left': Qt.AlignmentFlag.AlignLeft, 'right': Qt.AlignmentFlag.AlignRight}.get(
                skin.get('bl_header_align'), Qt.AlignmentFlag.AlignHCenter)
            self.table.horizontalHeader().setDefaultAlignment(align | Qt.AlignmentFlag.AlignVCenter)
        else:
            self.table.setStyleSheet('')
            self.table.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        self.table.horizontalHeader().setTextElideMode(
            Qt.TextElideMode.ElideNone if two else Qt.TextElideMode.ElideRight)

    def _refresh_tree(self, skin, t):
        from calibre_plugins.calibre_skins import tb_skin as T
        on = skin['tb_style'] != 'calibre'
        from calibre_plugins.calibre_skins.skins import mix
        color = mix(t['text'], t['window'], 0.22)
        counts = skin['tb_counts'] if on else 'right'
        for i in range(self.tree.topLevelItemCount()):
            it = self.tree.topLevelItem(i)
            key, label, count = it.data(0, Qt.ItemDataRole.UserRole)
            if on and skin['tb_icons']:
                it.setIcon(0, T.category_icon(T.glyph_for_key(key), color,
                                              skin.get('tb_icon_set', 'line'),
                                              t.get('mode') == 'dark', accent=t['accent']))
            else:
                it.setIcon(0, QIcon())
            if counts == 'inline':
                it.setText(0, '%s (%d)' % (label, count))
                it.setText(1, '')
            else:
                it.setText(0, label)
                it.setText(1, str(count))
        self.tree.setColumnWidth(0, 200)
        if on:
            tbs = T.TagBrowserSkin()
            tbs.tokens = t
            tbs.opts = dict(radius=min(int(skin['radius']), 14), density=skin['tb_density'],
                            accent_bar=skin['tb_accent_bar'], arrows=skin['tb_arrows'],
                            glass=T._wants_glass(skin, 'tb_selection'))
            self.tree.setStyleSheet(tbs._tv_sheet())
        else:
            self.tree.setStyleSheet('')


CSS_EXAMPLE = """/* Examples: delete what you do not want. */

/* bigger, serif synopsis */
.comments { font-family: Georgia, serif; font-size: large; }

/* field names in the accent colour */
table.fields td.title { color: #8da101; }

/* Magazine: thicker accent bar */
td.cs-mag-bar { background-color: #e66868; }

/* Mosaic: darker tiles */
td.cs-mos-tile { background-color: #e6e2cc; }
"""


class CssDialog(QDialog):
    """Library of named CSS styles for Book details, with an editor.

    The list is shared by every skin (saved in the plugin settings); the
    skin remembers which one it uses. Edits are kept while you move between
    styles; Cancel throws away every change made in this window."""

    NONE_ROLE = '\x00none'

    def __init__(self, parent, name, text, on_apply):
        QDialog.__init__(self, parent)
        self.setWindowTitle(_('Custom CSS for Book details'))
        self.on_apply = on_apply
        from calibre_plugins.calibre_skins.config import prefs
        self.lib = dict(prefs['css_library'] or {})
        if text and (not name or self.lib.get(name) != text):
            # CSS stored in the skin that is not (or no longer) in the list
            name = name or _('My CSS')
            if name in self.lib and self.lib[name] != text:
                name = self._unique(name)
            self.lib[name] = text
        self.current = name if name in self.lib else None

        from qt.core import QFontDatabase, QPlainTextEdit, QSplitter
        l = QVBoxLayout(self)
        help_ = QLabel(_(
            'Write CSS rules for the text of the Book details panel. They are applied '
            'after the skin\'s own rules, so they win. calibre\'s panel understands a '
            'reduced CSS: colours, backgrounds, fonts, sizes, margins, padding and '
            'table borders; no rounded corners, shadows, flex or grid.'), self)
        help_.setWordWrap(True)
        l.addWidget(help_)
        classes = QLabel(_(
            '<b>Useful selectors:</b> <code>table.fields td.title</code> (field names), '
            '<code>table.fields td</code> (values), <code>.comments</code> (synopsis), '
            '<code>a</code> (links), <code>p.cs-title</code> / <code>p.cs-authors</code> (header), '
            '<code>table.cs-card</code> (Cards), <code>.cs-cat-*</code> (Catalog card), '
            '<code>.cs-mag-*</code> (Magazine), <code>.cs-mos-*</code> (Mosaic).'), self)
        classes.setWordWrap(True)
        classes.setTextFormat(Qt.TextFormat.RichText)
        l.addWidget(classes)

        split = QSplitter(Qt.Orientation.Horizontal, self)
        left = QWidget(split)
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.addWidget(QLabel(_('Saved styles:'), left))
        self.list = QListWidget(left)
        self.list.currentItemChanged.connect(self._item_changed)
        self.list.itemDoubleClicked.connect(lambda it: self.rename())
        ll.addWidget(self.list, 1)
        grid = QGridLayout()
        for i, (label, fn, tip) in enumerate((
                (_('New'), self.new, _('Start a new, empty style')),
                (_('Duplicate'), self.duplicate, _('Copy the selected style under a new name')),
                (_('Rename'), self.rename, _('Change the name of the selected style')),
                (_('Delete'), self.delete, _('Remove the selected style from the list')),
                (_('Import...'), self.import_files, _('Add .css files as new styles')),
                (_('Export...'), self.export_file, _('Save the selected style as a .css file')))):
            b = QPushButton(label, left)
            b.setAutoDefault(False)
            b.setToolTip(tip)
            b.clicked.connect(fn)
            grid.addWidget(b, i // 2, i % 2)
        ll.addLayout(grid)

        right = QWidget(split)
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        self.title = QLabel(right)
        rl.addWidget(self.title)
        self.edit = QPlainTextEdit(right)
        self.edit.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.edit.setPlaceholderText('.comments { font-size: large; }')
        rl.addWidget(self.edit, 1)
        row = QHBoxLayout()
        self.ex_btn = QPushButton(_('Insert example'), right)
        self.ex_btn.setAutoDefault(False)
        self.ex_btn.clicked.connect(self.insert_example)
        row.addWidget(self.ex_btn)
        self.clear_btn = QPushButton(_('Clear'), right)
        self.clear_btn.setAutoDefault(False)
        self.clear_btn.clicked.connect(lambda: self.edit.setPlainText(''))
        row.addWidget(self.clear_btn)
        row.addStretch(1)
        ap = QPushButton(_('Apply'), right)
        ap.setAutoDefault(False)
        ap.setToolTip(_('See the change in calibre and in the preview without closing'))
        ap.clicked.connect(self.apply_now)
        row.addWidget(ap)
        rl.addLayout(row)
        split.addWidget(left)
        split.addWidget(right)
        split.setStretchFactor(0, 0)
        split.setStretchFactor(1, 1)
        split.setSizes([200, 460])
        l.addWidget(split, 1)

        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok |
                              QDialogButtonBox.StandardButton.Cancel, self)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        l.addWidget(bb)
        self.resize(780, 560)
        self._fill_list()

    # -- list
    def _unique(self, base):
        name, n = base, 2
        while name in self.lib:
            name = '%s (%d)' % (base, n)
            n += 1
        return name

    def _fill_list(self):
        self.list.blockSignals(True)
        self.list.clear()
        none = QListWidgetItem(_('(No custom CSS)'))
        none.setData(Qt.ItemDataRole.UserRole, self.NONE_ROLE)
        f = none.font()
        f.setItalic(True)
        none.setFont(f)
        self.list.addItem(none)
        sel = none
        for name in sorted(self.lib, key=lambda x: x.lower()):
            it = QListWidgetItem(name)
            it.setData(Qt.ItemDataRole.UserRole, name)
            self.list.addItem(it)
            if name == self.current:
                sel = it
        self.list.setCurrentItem(sel)
        self.list.blockSignals(False)
        self._show_current()

    def _store_editor(self):
        if self.current is not None and self.current in self.lib:
            self.lib[self.current] = self.edit.toPlainText()

    def _item_changed(self, cur, prev):
        self._store_editor()
        key = cur.data(Qt.ItemDataRole.UserRole) if cur is not None else self.NONE_ROLE
        self.current = None if key == self.NONE_ROLE else key
        self._show_current()
        self.apply_now()

    def _show_current(self):
        on = self.current is not None
        self.edit.blockSignals(True)
        self.edit.setPlainText(self.lib.get(self.current, '') if on else '')
        self.edit.blockSignals(False)
        for w in (self.edit, self.ex_btn, self.clear_btn):
            w.setEnabled(on)
        self.title.setText(_('Editing: <b>%s</b>') % self.current if on else
                           _('No custom CSS: the Book details use only the skin\'s style. '
                             'Choose a saved style or press New.'))

    def _ask_name(self, title, default):
        name, ok = QInputDialog.getText(self, title, _('Name:'), text=default)
        name = (name or '').strip()
        if not ok or not name:
            return None
        return name

    def new(self):
        name = self._ask_name(_('New style'), self._unique(_('My CSS')))
        if not name:
            return
        self._store_editor()
        name = self._unique(name) if name in self.lib else name
        self.lib[name] = ''
        self.current = name
        self._fill_list()
        self.edit.setFocus()

    def duplicate(self):
        if self.current is None:
            return
        self._store_editor()
        name = self._ask_name(_('Duplicate style'), self._unique(self.current))
        if not name:
            return
        name = self._unique(name) if name in self.lib else name
        self.lib[name] = self.lib[self.current]
        self.current = name
        self._fill_list()

    def rename(self):
        if self.current is None:
            return
        name = self._ask_name(_('Rename style'), self.current)
        if not name or name == self.current:
            return
        if name in self.lib:
            from calibre.gui2 import error_dialog
            error_dialog(self, _('Rename style'), _('There is already a style with that name.'), show=True)
            return
        self._store_editor()
        self.lib[name] = self.lib.pop(self.current)
        self.current = name
        self._fill_list()

    def delete(self):
        if self.current is None:
            return
        from calibre.gui2 import question_dialog
        if not question_dialog(self, _('Delete style'),
                               _('Delete the style "%s" from the list?') % self.current):
            return
        self.lib.pop(self.current, None)
        self.current = None
        self._fill_list()
        self.apply_now()

    def import_files(self):
        from calibre.gui2 import choose_files
        paths = choose_files(self, 'calibre-skins-css-import', _('Import CSS files'),
                             filters=[(_('CSS files'), ['css'])], all_files=True, select_only_single_file=False)
        if not paths:
            return
        import os
        self._store_editor()
        last = None
        for path in paths:
            try:
                with open(path, 'rb') as f:
                    text = f.read().decode('utf-8', 'replace')
            except Exception:
                continue
            base = os.path.splitext(os.path.basename(path))[0] or _('Imported')
            name = self._unique(base) if base in self.lib else base
            self.lib[name] = text
            last = name
        if last:
            self.current = last
            self._fill_list()

    def export_file(self):
        if self.current is None:
            return
        self._store_editor()
        from calibre.gui2 import choose_save_file
        import re
        safe = re.sub(r'[\\/:*?"<>|]+', '_', self.current)
        path = choose_save_file(self, 'calibre-skins-css-export', _('Export CSS'),
                                filters=[(_('CSS files'), ['css'])], initial_filename=safe + '.css')
        if not path:
            return
        with open(path, 'wb') as f:
            f.write(self.lib[self.current].encode('utf-8'))

    # -- editing
    def apply_now(self):
        self.on_apply(self.name(), self.text())

    def insert_example(self):
        cur = self.edit.textCursor()
        cur.movePosition(cur.MoveOperation.End)
        if self.edit.toPlainText().strip():
            cur.insertText('\n\n')
        cur.insertText(CSS_EXAMPLE)

    # -- results
    def name(self):
        return self.current or ''

    def text(self):
        if self.current is None:
            return ''
        return self.edit.toPlainText()

    def accept(self):
        self._store_editor()
        from calibre_plugins.calibre_skins.config import prefs
        prefs['css_library'] = dict(self.lib)
        QDialog.accept(self)


class ColorsDialog(QDialog):
    """Pick every colour of a skin; changes are shown live in calibre."""

    ROWS = [
        ('window', 'Room background'),
        ('base', 'Panels, lists and fields'),
        ('subtle', 'Buttons and surfaces'),
        ('text', 'Text'),
        ('muted', 'Secondary text'),
        ('border', 'Borders'),
        ('border_strong', 'Strong borders'),
        ('accent', 'Accent'),
        ('on_accent', 'Text on the accent'),
    ]

    def __init__(self, parent, colors, auto_backdrop, on_change):
        QDialog.__init__(self, parent)
        self.setWindowTitle(_('Customize colours'))
        self.colors = dict(colors)
        self.start = dict(colors)
        self.auto_backdrop = auto_backdrop
        self.on_change = on_change
        lay = QVBoxLayout(self)
        info = QLabel(_('Click a colour to change it. calibre shows each change '
                        'right away; Cancel puts the previous colours back.'), self)
        info.setWordWrap(True)
        lay.addWidget(info)
        grid = QGridLayout()
        self.buttons = {}
        for i, (key, label) in enumerate(self.ROWS):
            grid.addWidget(QLabel(_(label) + ':', self), i, 0)
            b = QPushButton(self)
            b.setAutoDefault(False)
            b.setMinimumWidth(120)
            b.clicked.connect(lambda checked=False, k=key: self.pick(k))
            grid.addWidget(b, i, 1)
            self.buttons[key] = b
        i = len(self.ROWS)
        grid.addWidget(QLabel(_('Grey window background') + ':', self), i, 0)
        rowb = QHBoxLayout()
        self.auto = QCheckBox(_('Automatic'), self)
        self.auto.setChecked('backdrop' not in self.colors)
        self.auto.toggled.connect(self._auto_toggled)
        bb_ = QPushButton(self)
        bb_.setAutoDefault(False)
        bb_.setMinimumWidth(120)
        bb_.clicked.connect(lambda checked=False: self.pick('backdrop'))
        self.buttons['backdrop'] = bb_
        rowb.addWidget(self.auto)
        rowb.addWidget(bb_, 1)
        grid.addLayout(rowb, i, 1)
        lay.addLayout(grid)
        note = QLabel(_('The grey background is used when "Window background" '
                        'is set to grey.'), self)
        note.setWordWrap(True)
        note.setEnabled(False)
        lay.addWidget(note)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok |
                              QDialogButtonBox.StandardButton.Cancel |
                              QDialogButtonBox.StandardButton.Reset, self)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        bb.button(QDialogButtonBox.StandardButton.Reset).clicked.connect(self.reset)
        lay.addWidget(bb)
        self._refresh()

    def _show(self, key, col):
        b = self.buttons[key]
        pm = QPixmap(16, 16)
        pm.fill(QColor(col))
        b.setIcon(QIcon(pm))
        b.setText(col)

    def _refresh(self):
        for key, _l in self.ROWS:
            self._show(key, self.colors[key])
        self._show('backdrop', self.colors.get('backdrop', self.auto_backdrop))
        self.buttons['backdrop'].setEnabled(not self.auto.isChecked())

    def pick(self, key):
        cur = self.colors.get(key) or self.auto_backdrop
        col = QColorDialog.getColor(QColor(cur), self, _('Choose a colour'))
        if not col.isValid():
            return
        self.colors[key] = col.name()
        self._refresh()
        self.on_change(self.colors)

    def _auto_toggled(self, on):
        if on:
            self.colors.pop('backdrop', None)
        else:
            self.colors['backdrop'] = self.auto_backdrop
        self._refresh()
        self.on_change(self.colors)

    def reset(self):
        self.colors = dict(self.start)
        self.auto.blockSignals(True)
        self.auto.setChecked('backdrop' not in self.colors)
        self.auto.blockSignals(False)
        self._refresh()
        self.on_change(self.colors)


class SkinEditor(QDialog):

    def __init__(self, gui, action):
        QDialog.__init__(self, gui)
        self.gui, self.action = gui, action
        self.setWindowTitle(_('Calibre Skins - editor'))
        self.setObjectName('calibre_skins_editor')
        self.setWindowIcon(get_icons('images/icon.png', 'Calibre Skins'))
        self.orig_skin = current_skin()
        self.orig_enabled = prefs['enabled'] and S.engine.active
        self.skin = copy.deepcopy(self.orig_skin)
        self._loading = False
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(180)
        self._timer.timeout.connect(self.apply_live)

        outer = QVBoxLayout(self)
        self.warning = QLabel(self)
        self.warning.setWordWrap(True)
        self.warning.setVisible(False)
        outer.addWidget(self.warning)

        from qt.core import QSplitter
        self.splitter = body = QSplitter(Qt.Orientation.Horizontal, self)
        body.setChildrenCollapsible(False)
        body.setHandleWidth(10)
        outer.addWidget(body, 1)

        # ---- left: skin list
        left_w = QWidget(self)
        left = QVBoxLayout(left_w)
        left.setContentsMargins(0, 0, 0, 0)
        left.addWidget(QLabel('<b>%s</b>' % _('Skins')))
        self.skin_list = QListWidget(self)
        self.skin_list.setIconSize(QSize(30, 18))
        self.skin_list.setMinimumWidth(160)
        self.skin_list.itemClicked.connect(self.skin_chosen)
        left.addWidget(self.skin_list, 1)
        grid = QGridLayout()
        self.b_save = QPushButton(_('&Save as...'))
        self.b_delete = QPushButton(_('&Delete'))
        self.b_import = QPushButton(_('&Import...'))
        self.b_export = QPushButton(_('E&xport...'))
        for i, b in enumerate((self.b_save, self.b_delete, self.b_import, self.b_export)):
            b.setAutoDefault(False)
            grid.addWidget(b, i // 2, i % 2)
        self.b_save.clicked.connect(self.save_as)
        self.b_delete.clicked.connect(self.delete_skin)
        self.b_import.clicked.connect(self.import_skin)
        self.b_export.clicked.connect(self.export_skin)
        left.addLayout(grid)
        body.addWidget(left_w)

        # ---- middle: settings
        self.tabs = QTabWidget(self)
        self.tabs.addTab(self.build_colors_tab(), _('Colours'))
        self.tabs.addTab(self.build_shape_tab(), _('Shape'))
        self.tabs.addTab(self.build_views_tab(), _('Views'))
        self.tabs.addTab(self.build_advanced_tab(), _('Advanced'))
        self.tabs.setMinimumWidth(280)
        body.addWidget(self.tabs)

        # ---- right: preview
        self.preview = PreviewPanel(self)
        self.preview.setMinimumWidth(260)
        body.addWidget(self.preview)
        body.setStretchFactor(0, 0)
        body.setStretchFactor(1, 1)
        body.setStretchFactor(2, 1)
        sizes = prefs['editor_splitter']
        if isinstance(sizes, list) and len(sizes) == 3 and all(isinstance(x, int) and x > 50 for x in sizes):
            body.setSizes(sizes)
        else:
            body.setSizes([260, 420, 400])

        # ---- bottom
        bottom = QHBoxLayout()
        self.b_none = QPushButton(_('Use &no skin'))
        self.b_none.setAutoDefault(False)
        self.b_none.clicked.connect(self.use_no_skin)
        self.b_about = QPushButton(_('A&bout'))
        self.b_about.setAutoDefault(False)
        self.b_about.clicked.connect(self.action.show_about)
        self.b_help = QPushButton(_('&Help'))
        self.b_help.setAutoDefault(False)
        self.b_help.clicked.connect(lambda: self.action.show_help(self))
        bottom.addWidget(self.b_none)
        bottom.addWidget(self.b_help)
        bottom.addWidget(self.b_about)
        bottom.addStretch(1)
        hint = QLabel(_('Changes are shown live on all of calibre. '
                        'Cancel puts back the previous look.'))
        hint.setEnabled(False)
        bottom.addWidget(hint)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok |
                              QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        bottom.addWidget(bb)
        outer.addLayout(bottom)

        self.fill_skin_list()
        self.load_into_controls(self.skin)
        size = prefs['editor_size']
        if isinstance(size, list) and len(size) == 2 and all(isinstance(x, int) and x > 300 for x in size):
            self.resize(*size)
        else:
            self.resize(1080, 640)
        # Show the current skin live even if calibre had none applied.
        self.apply_live()

    # ------------------------------------------------------------ tabs

    def build_colors_tab(self):
        w = QWidget()
        f = QFormLayout(w)

        # What calibre has applied, so the work of whoever made the palette
        # stays visible, plus calibre's own light/dark switch.
        from calibre_plugins.calibre_skins import palette_info as P
        self.applied_pal = QLabel(w)
        self.applied_pal.setWordWrap(False)
        self.applied_pal.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        f.addRow(_('Palette applied in calibre:'), self.applied_pal)
        pal_hint = QLabel(_('Only for your information. To change the palette or '
                            'the light/dark mode use Palette Switcher or '
                            'Preferences > Look & feel.'), w)
        pal_hint.setWordWrap(True)
        pal_hint.setEnabled(False)
        f.addRow(pal_hint)
        self.update_applied_palette()
        try:
            QApplication.instance().palette_changed.connect(
                self.update_applied_palette, type=Qt.ConnectionType.QueuedConnection)
        except Exception:
            pass

        self.room = QComboBox(w)
        self.room.setIconSize(QSize(30, 18))
        self.room.addItem(swatch('calibre'), S.room_label('calibre'), 'calibre')
        self._palettes = {}
        self._fill_rooms()
        self.room.currentIndexChanged.connect(self.changed)
        row0 = QHBoxLayout()
        row0.addWidget(self.room, 1)
        b = QPushButton(_('Import &palette...'), w)
        b.setAutoDefault(False)
        b.setToolTip(_('Import a .calibre-palette file (for example one exported '
                       'with Palette Switcher) to use its colours in a skin.'))
        b.clicked.connect(self.import_palette)
        row0.addWidget(b)
        room_label = QLabel(_('Colour &room:'), w)
        room_label.setBuddy(self.room)
        f.addRow(room_label, row0)

        self.room_hint = QLabel(w)
        self.room_hint.setWordWrap(True)
        self.room_hint.setEnabled(False)
        f.addRow(self.room_hint)

        row = QHBoxLayout()
        # where the accent comes from: the palette/room, or a colour you pick
        self.use_accent = QComboBox(w)
        self.use_accent.addItem(_('From the palette'), 'source')
        self.use_accent.addItem(_('Chosen by me'), 'own')
        self.use_accent.currentIndexChanged.connect(self.changed)
        self.accent_btn = QPushButton(w)
        self.accent_btn.setAutoDefault(False)
        self.accent_btn.clicked.connect(self.pick_accent)
        self.accent_btn.setMinimumWidth(90)
        row.addWidget(self.use_accent)
        row.addWidget(self.accent_btn)
        row.addStretch(1)
        acc_label = QLabel(_('&Accent colour:'), w)
        acc_label.setBuddy(self.use_accent)
        f.addRow(acc_label, row)
        acc_hint = QLabel(_('The accent colours the default button, focus frames, '
                            'checked boxes, sliders and progress bars. With calibre\'s '
                            'palette the accent and the selection colour are the ones '
                            'the palette defines; an own accent changes only the accent.'), w)
        acc_hint.setWordWrap(True)
        acc_hint.setEnabled(False)
        f.addRow(acc_hint)

        self.window_bg = QComboBox(w)
        self.window_bg.addItem(_('Room colour'), 'room')
        self.window_bg.addItem(_('Grey, with the panels in the room colour'), 'grey')
        self.window_bg.addItem(_('Soft gradient in the palette colours (shows off glass)'), 'gradient')
        self.window_bg.currentIndexChanged.connect(self.changed)
        f.addRow(_('Window background:'), self.window_bg)

        bc = QPushButton(_('&Customize colours...'), w)
        bc.setAutoDefault(False)
        bc.setToolTip(_('Choose every colour of the skin yourself, starting '
                        'from the current ones. Use "Save as..." to keep them.'))
        bc.clicked.connect(self.customize_colors)
        rowc = QHBoxLayout()
        rowc.addWidget(bc)
        rowc.addStretch(1)
        f.addRow(rowc)

        self.follow = QCheckBox(_('Follow calibre\'s palette changes '
                                  '(dark/light mode, Palette Switcher)'), w)
        self.follow.setChecked(prefs['follow_palette'])
        f.addRow(self.follow)
        self._accent_value = ''
        return w

    def _update_css_button(self):
        if self._bd_css_name:
            self.bd_css_btn.setText(_('Custom CSS: %s...') % self._bd_css_name)
        else:
            n = self._bd_css.count('{')
            self.bd_css_btn.setText(_('Custom CSS...') if not n else
                                    _('Custom CSS (%d rules)...') % n)

    def edit_bd_css(self):
        old = (self._bd_css_name, self._bd_css)

        def live(name, text):
            self._bd_css_name, self._bd_css = name, text
            self.changed()
        d = CssDialog(self, self._bd_css_name, self._bd_css, live)
        if d.exec() == QDialog.DialogCode.Accepted:
            self._bd_css_name, self._bd_css = d.name(), d.text()
        else:
            self._bd_css_name, self._bd_css = old
        self._update_css_button()
        self.changed()

    def update_applied_palette(self):
        from calibre_plugins.calibre_skins import palette_info as P
        try:
            self.applied_pal.setText(P.describe())
        except Exception:
            pass

    def _mode_label(self, t):
        return _('light') if t['mode'] == 'light' else _('dark')

    def _fill_rooms(self):
        """Rooms, then the user's palettes, then (if needed) the colours the
        current skin carries."""
        self._loading_rooms = True
        self.room.blockSignals(True)
        self.room.clear()
        self._palettes = {}
        self.room.addItem(swatch('calibre'), S.room_label('calibre'), 'calibre')
        for key in S.ROOM_ORDER:
            self.room.addItem(swatch(key), '%s (%s)' % (S.room_label(key), self._mode_label(S.ROOMS[key])), key)
        if S.OS_ROOM_ORDER:
            self.room.insertSeparator(self.room.count())
        for key in S.OS_ROOM_ORDER:
            self.room.addItem(swatch(key), S.room_label(key), key)
        pals = S.user_palettes()
        if pals:
            self.room.insertSeparator(self.room.count())
            for pid, name, t in pals:
                data = 'pal::' + pid
                self._palettes[data] = (name, t)
                self.room.addItem(swatch_tokens(t), _('Palette: %s') % name + ' (%s)' % self._mode_label(t), data)
        self.room.blockSignals(False)
        self._loading_rooms = False

    def _select_colors(self, sk):
        """Select the combo entry for a skin's colours."""
        if sk['colors'] != 'custom':
            self._set_combo(self.room, sk['colors'])
            return
        cc = sk.get('custom_colors') or {}
        for data, (name, t) in self._palettes.items():
            if all(t.get(k) == cc.get(k) for k in S.TOKEN_KEYS):
                self._set_combo(self.room, data)
                return
        # the palette is not on this computer: offer the colours the skin carries
        i = self.room.findData('custom')
        if sk.get('custom_name'):
            label = _('Palette: %s') % sk['custom_name'] + ' ' + _('(saved in the skin)')
        else:
            label = _('Custom colours')
        self.room.blockSignals(True)
        if i < 0:
            self.room.addItem(swatch_tokens(cc), label, 'custom')
            i = self.room.count() - 1
        else:
            self.room.setItemText(i, label)
            self.room.setItemIcon(i, swatch_tokens(cc))
        self.room.blockSignals(False)
        self.room.setCurrentIndex(i)

    def customize_colors(self):
        before = copy.deepcopy(self.skin)
        t = S.resolve_tokens(S.normalize(self.skin))
        start = {k: t[k] for k in S.TOKEN_KEYS}
        if t.get('backdrop'):
            start['backdrop'] = t['backdrop']
        auto_backdrop = S.backdrop_color(t)

        def live(colors):
            sk = copy.deepcopy(self.skin)
            sk['colors'] = 'custom'
            sk['custom_colors'] = dict(colors)
            sk['custom_name'] = ''
            sk['accent'] = ''
            self.skin = S.normalize(sk)
            self.apply_live()

        d = ColorsDialog(self, start, auto_backdrop, live)
        if d.exec() == QDialog.DialogCode.Accepted:
            live(d.colors)
            self.load_into_controls(self.skin)
        else:
            self.skin = before
            self.load_into_controls(before)
            self.apply_live()

    def import_palette(self):
        paths = choose_files(self, 'calibre-skins-import-palette', _('Import palette'),
                             filters=[(_('Palettes'), ['calibre-palette', 'json'])],
                             all_files=True, select_only_single_file=True)
        if not paths:
            return
        try:
            with open(paths[0], 'rb') as f:
                data = json.loads(f.read().decode('utf-8-sig'))
        except Exception as e:
            return error_dialog(self, _('Could not import'),
                                _('This file could not be read as a palette.'),
                                det_msg=str(e), show=True)
        found = S.find_palette_dicts(data)
        base = os.path.splitext(os.path.basename(paths[0]))[0]
        imp = dict(prefs['imported_palettes'])
        added = []
        for sub, d in found:
            t = S.tokens_from_palette_dict(d)
            if t is None:
                continue
            part = S.palette_part_label(sub)
            name = base if not part or len(found) == 1 else '%s (%s)' % (base, part)
            imp[name] = t
            added.append(name)
        if not added:
            return error_dialog(self, _('Could not import'),
                                _('No colours were found in this file.'), show=True)
        prefs['imported_palettes'] = imp
        self._fill_rooms()
        self._set_combo(self.room, 'pal::imported:' + added[0])
        self.changed()

    def build_shape_tab(self):
        w = QWidget()
        f = QFormLayout(w)
        self.shape = QComboBox(w)
        for key in S.SHAPE_ORDER:
            self.shape.addItem(S.shape_label(key), key)
        self.shape.addItem(_('Custom'), 'custom')
        self.shape.currentIndexChanged.connect(self.shape_preset_chosen)
        f.addRow(_('&Base shape:'), self.shape)

        lim = S.LIMITS
        self.radius = LabeledSlider(*lim['radius'])
        self.pad_v = LabeledSlider(*lim['pad_v'])
        self.pad_h = LabeledSlider(*lim['pad_h'])
        self.border = LabeledSlider(*lim['border'])
        self.scrollbar = LabeledSlider(*lim['scrollbar'])
        f.addRow(_('Corner radius:'), self.radius)
        f.addRow(_('Button padding (vertical):'), self.pad_v)
        f.addRow(_('Button padding (horizontal):'), self.pad_h)
        f.addRow(_('Border width:'), self.border)
        f.addRow(_('Scrollbar width:'), self.scrollbar)
        for s in (self.radius, self.pad_v, self.pad_h, self.border, self.scrollbar):
            s.slider.valueChanged.connect(self.shape_tweaked)

        self.button_style = QComboBox(w)
        for key, label in S.BUTTON_STYLES:
            self.button_style.addItem(_(label), key)
        self.toolbar_style = QComboBox(w)
        for key, label in S.TOOLBAR_STYLES:
            self.toolbar_style.addItem(_(label), key)
        self.tab_style = QComboBox(w)
        for key, label in S.TAB_STYLES:
            self.tab_style.addItem(_(label), key)
        self.input_style = QComboBox(w)
        for key, label in S.INPUT_STYLES:
            self.input_style.addItem(_(label), key)
        self.scroll_style = QComboBox(w)
        for key, label in S.SCROLL_STYLES:
            self.scroll_style.addItem(_(label), key)
        for c in (self.button_style, self.toolbar_style, self.tab_style,
                  self.input_style, self.scroll_style):
            c.currentIndexChanged.connect(self.shape_tweaked)
        f.addRow(_('Buttons:'), self.button_style)
        f.addRow(_('Toolbar:'), self.toolbar_style)
        f.addRow(_('Tabs:'), self.tab_style)
        f.addRow(_('Text fields:'), self.input_style)
        f.addRow(_('Scrollbars:'), self.scroll_style)

        from qt.core import QFontComboBox
        row = QHBoxLayout()
        self.use_font = QCheckBox(_('Own font:'), w)
        self.font_box = QFontComboBox(w)
        self.font_box.setEnabled(False)
        row.addWidget(self.use_font)
        row.addWidget(self.font_box, 1)
        self.use_font.toggled.connect(self.font_box.setEnabled)
        self.use_font.toggled.connect(self.changed)
        self.font_box.currentFontChanged.connect(self.changed)
        f.addRow(_('Font:'), row)
        self.font_note = QLabel(w)
        self.font_note.setWordWrap(True)
        self.font_note.setEnabled(False)
        f.addRow(self.font_note)
        return w

    def _choice_combo(self, parent, key):
        c = QComboBox(parent)
        for value, label in S.VIEW_CHOICES[key]:
            c.addItem(_(label), value)
        c.currentIndexChanged.connect(self.changed)
        setattr(self, key, c)
        return c

    def build_views_tab(self):
        from qt.core import QScrollArea
        outer = QScrollArea()
        outer.setWidgetResizable(True)
        outer.setFrameShape(outer.Shape.NoFrame)
        w = QWidget()
        outer.setWidget(w)
        lay = QVBoxLayout(w)

        # ---- Tag browser
        g = QGroupBox(_('Tag browser'), w)
        f = QFormLayout(g)
        self.tb_style = QComboBox(g)
        for key, label in S.TB_STYLES:
            self.tb_style.addItem(_(label), key)
        self.tb_style.currentIndexChanged.connect(self.changed)
        self.tb_style.currentIndexChanged.connect(self._update_tb_enabled)
        f.addRow(_('Look:'), self.tb_style)
        f.addRow(_('Counts:'), self._choice_combo(g, 'tb_counts'))
        f.addRow(_('Row height:'), self._choice_combo(g, 'tb_density'))
        f.addRow(_('Selection:'), self._choice_combo(g, 'tb_selection'))
        self.tb_title = QCheckBox(_('Show a title on top'), g)
        self.tb_find_top = QCheckBox(_('Find box on top, always visible'), g)
        self.tb_icons = QCheckBox(_('Own icons for the categories'), g)
        self.tb_accent_bar = QCheckBox(_('Accent bar on the selected row'), g)
        self.tb_arrows = QCheckBox(_('Thin expand arrows'), g)
        self._tb_widgets = [self.tb_counts, self.tb_density, self.tb_selection]
        for c in (self.tb_title, self.tb_find_top, self.tb_icons, self.tb_accent_bar, self.tb_arrows):
            c.toggled.connect(self.changed)
            f.addRow(c)
            self._tb_widgets.append(c)
            if c is self.tb_icons:
                f.addRow(_('Icon style:'), self._choice_combo(g, 'tb_icon_set'))
                self._tb_widgets.append(self.tb_icon_set)
                self.tb_icons.toggled.connect(
                    lambda on: self.tb_icon_set.setEnabled(on and self.tb_icons.isEnabled()))
        note = QLabel(_('Category icons you chose yourself in calibre are kept. '
                        'Nothing is saved in calibre\'s preferences: choosing '
                        '"No skin" brings the Tag browser back as it was.'), g)
        note.setWordWrap(True)
        note.setEnabled(False)
        f.addRow(note)
        lay.addWidget(g)

        # ---- Book details
        g2 = QGroupBox(_('Book details'), w)
        f2 = QFormLayout(g2)
        self.bd_style = QComboBox(g2)
        for key, label in S.TB_STYLES:
            self.bd_style.addItem(_(label), key)
        self.bd_style.currentIndexChanged.connect(self.changed)
        self.bd_style.currentIndexChanged.connect(self._update_tb_enabled)
        f2.addRow(_('Look:'), self.bd_style)
        self.bd_text = QCheckBox(_('Modern style for the fields and the comments'), g2)
        self.bd_header = QCheckBox(_('Title and authors as a header above the fields'), g2)
        self.bd_unjustify = QCheckBox(_('Synopsis aligned left (not justified)'), g2)
        self.bd_unjustify.setToolTip(_('Justified text opens big gaps between words in a '
                                       'narrow panel'))
        self._bd_widgets = []
        for c in (self.bd_text, self.bd_header, self.bd_unjustify):
            c.toggled.connect(self.changed)
            f2.addRow(c)
            self._bd_widgets.append(c)
        self.bd_text.toggled.connect(self._update_tb_enabled)
        for key, label in (('bd_layout', _('Layout:')),
                           ('bd_align', _('Data alignment:')),
                           ('bd_tag_style', _('Tags:')),
                           ('bd_stars', _('Rating stars:')),
                           ('bd_series_num', _('Series number:')),
                           ('bd_comments_font', _('Synopsis font:')),
                           ('bd_comments_size', _('Synopsis size:')),
                           ('bd_shadow', _('Cover shadow:'))):
            f2.addRow(label, self._choice_combo(g2, key))
            self._bd_widgets.append(getattr(self, key))
        self._bd_css = ''
        self._bd_css_name = ''
        self.bd_css_btn = QPushButton(_('Custom CSS...'), g2)
        self.bd_css_btn.setAutoDefault(False)
        self.bd_css_btn.setToolTip(_('Your own CSS rules for the Book details text. '
                                     'They are saved in the skin and applied last.'))
        self.bd_css_btn.clicked.connect(self.edit_bd_css)
        f2.addRow(_('Your CSS:'), self.bd_css_btn)
        self._bd_widgets.append(self.bd_css_btn)
        note2 = QLabel(_('If you style the Book details with another plugin '
                         '(for example Calibre CSS), turn off the modern style '
                         'here so they do not mix.'), g2)
        note2.setWordWrap(True)
        note2.setEnabled(False)
        f2.addRow(note2)
        lay.addWidget(g2)

        # ---- Book list
        g4 = QGroupBox(_('Book list'), w)
        f4 = QFormLayout(g4)
        self.bl_style = QComboBox(g4)
        for key, label in S.TB_STYLES:
            self.bl_style.addItem(_(label), key)
        self.bl_style.currentIndexChanged.connect(self.changed)
        self.bl_style.currentIndexChanged.connect(self._update_tb_enabled)
        f4.addRow(_('Look:'), self.bl_style)
        self.bl_soft_selection = QCheckBox(_('Soft selection (accent tint, normal text)'), g4)
        self.bl_accent_bar = QCheckBox(_('Accent bar on the selected rows'), g4)
        self.bl_hover = QCheckBox(_('Highlight the whole row under the mouse'), g4)
        self._bl_widgets = []
        for c in (self.bl_soft_selection, self.bl_accent_bar, self.bl_hover):
            c.toggled.connect(self.changed)
            f4.addRow(c)
            self._bl_widgets.append(c)
        f4.addRow(_('Column titles:'), self._choice_combo(g4, 'bl_header'))
        self._bl_widgets.append(self.bl_header)
        f4.addRow(_('Title pill size:'), self._choice_combo(g4, 'bl_pill_size'))
        self._bl_widgets.append(self.bl_pill_size)
        f4.addRow(_('Selection:'), self._choice_combo(g4, 'bl_selection'))
        self._bl_widgets.append(self.bl_selection)
        f4.addRow(_('Title alignment:'), self._choice_combo(g4, 'bl_header_align'))
        self._bl_widgets.append(self.bl_header_align)
        self.bl_two_line = QCheckBox(_('Titles of two or more words on two lines'), g4)
        self.bl_two_line.toggled.connect(self.changed)
        f4.addRow(self.bl_two_line)
        self._bl_widgets.append(self.bl_two_line)
        self.bl_rounded = QCheckBox(_('Rounded corners'), g4)
        self.bl_rounded.toggled.connect(self.changed)
        f4.addRow(self.bl_rounded)
        self._bl_widgets.append(self.bl_rounded)
        self.bl_round_rows = QCheckBox(_('Selection and highlight as rounded bands'), g4)
        self.bl_round_rows.toggled.connect(self.changed)
        f4.addRow(self.bl_round_rows)
        self._bl_widgets.append(self.bl_round_rows)
        self.dlg_round_lists = QCheckBox(_('Rounded tables and selection in dialogs too'), g4)
        self.dlg_round_lists.setToolTip(_('Lists and tables in calibre\'s windows, such as Get plugins '
                                          'or Preferences: rounded box and rounded selection'))
        self.dlg_round_lists.toggled.connect(self.changed)
        f4.addRow(self.dlg_round_lists)
        note4 = QLabel(_('The colours of your own column colouring rules are kept.'), g4)
        note4.setWordWrap(True)
        note4.setEnabled(False)
        f4.addRow(note4)
        lay.addWidget(g4)

        # ---- Cover browser
        g3 = QGroupBox(_('Cover browser'), w)
        f3 = QFormLayout(g3)
        f3.addRow(_('Show:'), self._choice_combo(g3, 'cf_mode'))
        self.cf_spine_titles = QCheckBox(_('Titles along the spines'), g3)
        self.cf_spine_heights = QCheckBox(_('Spines of different heights'), g3)
        self.cf_spine_round = QCheckBox(_('Rounded heads on the spines'), g3)
        for c in (self.cf_spine_titles, self.cf_spine_heights, self.cf_spine_round):
            c.toggled.connect(self.changed)
            f3.addRow(c)
        f3.addRow(_('Spines show:'), self._choice_combo(g3, 'cf_spine_fill'))
        f3.addRow(_('Under the mouse:'), self._choice_combo(g3, 'cf_spine_hover'))
        f3.addRow(_('Click on a spine:'), self._choice_combo(g3, 'cf_spine_click'))
        f3.addRow(_('Shelves:'), self._choice_combo(g3, 'cf_shelf_lines'))
        f3.addRow(_('Width of the spines:'), self._choice_combo(g3, 'cf_spine_width'))
        f3.addRow(_('Opened cover (several shelves):'), self._choice_combo(g3, 'cf_spine_zoom'))
        f3.addRow(_('Shelf background:'), self._choice_combo(g3, 'cf_shelf_bg'))
        self.cf_spine_status = QComboBox(g3)
        self.cf_spine_status.addItem(_('No indicator'), '')
        self.cf_spine_status.addItem(_('"Read" column (found automatically)'), 'auto')
        try:
            db = self.action.gui.current_db.new_api
            fm = db.field_metadata
            for k in sorted(fm.custom_field_keys()):
                m = fm[k]
                if m.get('datatype') in ('bool', 'enumeration', 'text') and not m.get('is_multiple'):
                    self.cf_spine_status.addItem('%s (%s)' % (m.get('name') or k, k), k)
        except Exception:
            pass
        self.cf_spine_status.setToolTip(_('A coloured dot at the foot of each spine. Yes/no columns: '
                                          'green when yes. Columns with values: a colour per value '
                                          '(read green, reading blue, want to read amber, abandoned red).'))
        self.cf_spine_status.currentIndexChanged.connect(self.changed)
        f3.addRow(_('Status indicator:'), self.cf_spine_status)
        self.cf_mode.currentIndexChanged.connect(self._update_cf_enabled)
        f3.addRow(_('Spotlight:'), self._choice_combo(g3, 'cf_spotlight'))
        f3.addRow(_('Floor light:'), self._choice_combo(g3, 'cf_glow'))
        rowg = QHBoxLayout()
        self.cf_glow_btn = QPushButton(g3)
        self.cf_glow_btn.setAutoDefault(False)
        self.cf_glow_btn.setMinimumWidth(90)
        self.cf_glow_btn.setToolTip(_('Colour of the floor light'))
        self.cf_glow_btn.clicked.connect(self.pick_glow_color)
        rowg.addWidget(self.cf_glow_btn)
        rowg.addStretch(1)
        f3.addRow(_('Light colour:'), rowg)
        f3.addRow(_('Light strength:'), self._choice_combo(g3, 'cf_glow_strength'))
        self._glow_value = S.DEFAULT_SKIN['cf_glow_color']
        self.cf_rounded = QCheckBox(_('Rounded corners'), g3)
        self.cf_rounded.toggled.connect(self.changed)
        f3.addRow(self.cf_rounded)
        note3 = QLabel(_('calibre draws the Cover browser on a fixed black stage; '
                         'these effects are painted on top of it. With the '
                         'spotlight and the light turned off and no rounded '
                         'corners, calibre\'s own look stays.'), g3)
        note3.setWordWrap(True)
        note3.setEnabled(False)
        f3.addRow(note3)
        note5 = QLabel(_('The shelf of spines takes the place of the covers: double click a spine '
                         'to open the book, scroll with the mouse wheel or the bar on the shelf. '
                         'Spotlight and floor light apply to the covers; rounded corners to both.'), g3)
        note5.setWordWrap(True)
        note5.setEnabled(False)
        f3.addRow(note5)
        lay.addWidget(g3)
        lay.addStretch(1)
        return outer

    def _update_cf_enabled(self, *args):
        spines = self.cf_mode.currentData() == 'spines'
        for c in (self.cf_spine_titles, self.cf_spine_heights, self.cf_spine_round,
                  self.cf_shelf_bg, self.cf_spine_status, self.cf_spine_hover,
                  self.cf_spine_click, self.cf_spine_fill, self.cf_shelf_lines,
                  self.cf_spine_width, self.cf_spine_zoom):
            c.setEnabled(spines)
        for c in (self.cf_spotlight, self.cf_glow, self.cf_glow_strength):
            c.setEnabled(not spines)
        self.cf_rounded.setEnabled(True)    # also rounds the shelf
        try:
            self._update_glow_button()
        except Exception:
            pass

    def _update_tb_enabled(self, *args):
        on = self.tb_style.currentData() != 'calibre'
        for c in self._tb_widgets:
            c.setEnabled(on)
        self.tb_icon_set.setEnabled(on and self.tb_icons.isChecked())
        if hasattr(self, 'bl_style'):
            on = self.bl_style.currentData() != 'calibre'
            for c in self._bl_widgets:
                c.setEnabled(on)
        on = self.bd_style.currentData() != 'calibre'
        text_on = on and self.bd_text.isChecked()
        for c in self._bd_widgets:
            c.setEnabled(on)
        # these only exist as part of the modern text style
        for c in (self.bd_header, self.bd_unjustify, self.bd_align, self.bd_tag_style, self.bd_stars, self.bd_layout,
                  self.bd_comments_font, self.bd_comments_size):
            c.setEnabled(text_on)

    def build_advanced_tab(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lab = QLabel(_('Extra Qt stylesheet (QSS) added after the skin. '
                       'You can use it to fine-tune anything, for example:'
                       '<br><code>QPushButton { font-weight: bold; }</code>'), w)
        lab.setWordWrap(True)
        lay.addWidget(lab)
        self.extra = QPlainTextEdit(w)
        self.extra.setPlaceholderText('QToolTip { font-size: 11pt; }')
        self.extra.textChanged.connect(self.changed)
        lay.addWidget(self.extra, 1)
        b = QPushButton(_('&View the generated stylesheet...'), w)
        b.setAutoDefault(False)
        b.clicked.connect(self.show_generated)
        lay.addWidget(b)
        return w

    # ------------------------------------------------------------ list

    def fill_skin_list(self):
        self.skin_list.clear()

        def header(text):
            it = QListWidgetItem(text)
            it.setFlags(Qt.ItemFlag.NoItemFlags)
            f = it.font()
            f.setBold(True)
            it.setFont(f)
            self.skin_list.addItem(it)

        for grp, title in (('calibre', _('With calibre\'s palette')), ('base', _('Colour rooms')),
                           ('os', _('Inspired by operating systems'))):
            if not any(sk.get('group', 'base') == grp for sk in S.PRESET_SKINS):
                continue
            header(title)
            for sk in S.PRESET_SKINS:
                if sk.get('group', 'base') != grp:
                    continue
                label = S.room_label(sk['colors']) if grp == 'os' else S.preset_label(sk)
                it = QListWidgetItem(swatch(sk['colors']), label)
                it.setData(ROLE_SKIN, ('preset', sk['name']))
                self.skin_list.addItem(it)
        saved = prefs['saved_skins']
        if saved:
            header(_('My skins'))
            for name in sorted(saved, key=lambda x: x.lower()):
                sk = S.normalize(saved[name])
                it = QListWidgetItem(swatch(sk['custom_colors'] if sk['colors'] == 'custom' else sk['colors'], sk['accent']), name)
                it.setData(ROLE_SKIN, ('saved', name))
                self.skin_list.addItem(it)

    def _skin_for_item(self, it):
        data = it.data(ROLE_SKIN) if it is not None else None
        if not data:
            return None, None
        kind, name = data
        if kind == 'preset':
            for sk in S.PRESET_SKINS:
                if sk['name'] == name:
                    return kind, copy.deepcopy(sk)
        else:
            sk = prefs['saved_skins'].get(name)
            if sk:
                sk = S.normalize(sk)
                sk['name'] = name
                return kind, sk
        return None, None

    def skin_chosen(self, it):
        kind, sk = self._skin_for_item(it)
        if sk is None:
            return
        self.skin = sk
        self.load_into_controls(sk)
        self.apply_live()

    # ------------------------------------------------------------ controls

    def _set_combo(self, combo, value):
        i = combo.findData(value)
        combo.setCurrentIndex(max(0, i))

    def load_into_controls(self, sk):
        self._loading = True
        try:
            self._select_colors(sk)
            self._set_combo(self.window_bg, sk.get('window_bg', 'room'))
            self._accent_value = sk['accent'] or ''
            self.use_accent.setCurrentIndex(1 if sk['accent'] else 0)
            self._update_accent_button()
            shape = sk['shape'] if sk['shape'] in S.SHAPES else 'custom'
            self._set_combo(self.shape, shape)
            for k in ('radius', 'pad_v', 'pad_h', 'border', 'scrollbar'):
                getattr(self, k).setValue(sk[k])
            self._set_combo(self.button_style, sk['button_style'])
            self._set_combo(self.toolbar_style, sk['toolbar_style'])
            self._set_combo(self.tab_style, sk['tab_style'])
            self._set_combo(self.input_style, sk['input_style'])
            self._set_combo(self.scroll_style, sk['scroll_style'])
            fam = S.resolve_font(sk.get('font', ''))
            self.use_font.setChecked(bool(sk.get('font')))
            self.font_box.setEnabled(bool(sk.get('font')))
            if fam:
                from qt.core import QFont
                self.font_box.setCurrentFont(QFont(fam))
            self._font_spec = sk.get('font', '')
            self.extra.setPlainText(sk.get('extra_qss') or '')
            self._bd_css = sk.get('bd_custom_css') or ''
            self._bd_css_name = sk.get('bd_css_name') or ''
            i = self.cf_spine_status.findData(sk.get('cf_spine_status', 'auto'))
            if i < 0:
                # a column of another library: keep it, shown by its key
                self.cf_spine_status.addItem(sk.get('cf_spine_status'), sk.get('cf_spine_status'))
                i = self.cf_spine_status.count() - 1
            self.cf_spine_status.setCurrentIndex(i)
            self._update_css_button()
            self._set_combo(self.tb_style, sk['tb_style'])
            self._set_combo(self.bd_style, sk['bd_style'])
            self._set_combo(self.bl_style, sk['bl_style'])
            for k in S.TB_BOOL_KEYS + S.BD_BOOL_KEYS + S.CF_BOOL_KEYS + S.BL_BOOL_KEYS:
                getattr(self, k).setChecked(sk[k])
            for k in S.VIEW_CHOICES:
                self._set_combo(getattr(self, k), sk[k])
            self._glow_value = sk.get('cf_glow_color') or S.DEFAULT_SKIN['cf_glow_color']
        finally:
            self._loading = False
        self._update_hints()
        self._update_tb_enabled()
        self._update_glow_button()
        self._update_cf_enabled()

    def read_controls(self):
        sk = copy.deepcopy(self.skin)
        data = self.room.currentData()
        if data and data.startswith('pal::') and data in self._palettes:
            name, t = self._palettes[data]
            sk['colors'] = 'custom'
            sk['custom_colors'] = dict(t)
            sk['custom_name'] = name
        elif data == 'custom':
            sk['colors'] = 'custom'   # keep the colours already in the skin
        else:
            sk['colors'] = data or 'calibre'
        sk['accent'] = self._accent_value if self.use_accent.currentData() == 'own' else ''
        sk['window_bg'] = self.window_bg.currentData() or 'room'
        sk['shape'] = self.shape.currentData()
        for k in ('radius', 'pad_v', 'pad_h', 'border', 'scrollbar'):
            sk[k] = getattr(self, k).value()
        sk['button_style'] = self.button_style.currentData()
        sk['toolbar_style'] = self.toolbar_style.currentData()
        sk['tab_style'] = self.tab_style.currentData()
        sk['input_style'] = self.input_style.currentData()
        sk['scroll_style'] = self.scroll_style.currentData()
        if not self.use_font.isChecked():
            sk['font'] = ''
        else:
            fam = self.font_box.currentFont().family()
            spec = getattr(self, '_font_spec', '') or ''
            # keep a preset's list of alternatives while its font is the one shown
            sk['font'] = spec if spec and S.resolve_font(spec) == fam else fam
        sk['extra_qss'] = self.extra.toPlainText()
        sk['bd_custom_css'] = self._bd_css
        sk['bd_css_name'] = self._bd_css_name
        sk['cf_spine_status'] = self.cf_spine_status.currentData() or ''
        sk['tb_style'] = self.tb_style.currentData()
        sk['bd_style'] = self.bd_style.currentData()
        sk['bl_style'] = self.bl_style.currentData()
        for k in S.TB_BOOL_KEYS + S.BD_BOOL_KEYS + S.CF_BOOL_KEYS + S.BL_BOOL_KEYS:
            sk[k] = getattr(self, k).isChecked()
        for k in S.VIEW_CHOICES:
            sk[k] = getattr(self, k).currentData()
        sk['cf_glow_color'] = self._glow_value
        return S.normalize(sk)

    def changed(self, *args):
        if self._loading:
            return
        self.skin = self.read_controls()
        self._update_accent_button()
        self._update_hints()
        self._timer.start()

    def shape_preset_chosen(self, *args):
        if self._loading:
            return
        key = self.shape.currentData()
        if key in S.SHAPES:
            self._loading = True
            try:
                for k in S.SHAPE_KEYS:
                    val = S.SHAPES[key][k]
                    w = getattr(self, k)
                    if isinstance(w, QComboBox):
                        self._set_combo(w, val)
                    else:
                        w.setValue(val)
            finally:
                self._loading = False
        self.changed()

    def shape_tweaked(self, *args):
        if self._loading:
            return
        key = self.shape.currentData()
        if key in S.SHAPES:
            preset = S.SHAPES[key]
            same = all(
                (getattr(self, k).currentData() if isinstance(getattr(self, k), QComboBox)
                 else getattr(self, k).value()) == preset[k] for k in S.SHAPE_KEYS)
            if not same:
                self._loading = True
                self._set_combo(self.shape, 'custom')
                self._loading = False
        self.changed()

    def _update_accent_button(self):
        sk = dict(self.skin)
        sk['accent'] = ''
        try:
            default = S.resolve_tokens(S.normalize(sk))['accent']
        except Exception:
            default = '#3c64d8'
        own = self.use_accent.currentData() == 'own'
        if own and not self._accent_value:
            self._accent_value = default    # start from the colour in use
        # name the source in the first entry: palette, room or own colours
        colors = sk.get('colors')
        if colors == 'calibre':
            try:
                from calibre_plugins.calibre_skins.palette_info import applied_palette
                info = applied_palette()
                name = info['name'] if info['kind'] == 'named' else ''
            except Exception:
                name = ''
            src = _('From the palette (%s)') % name if name else _('From the palette')
        elif colors == 'custom':
            src = _('From the custom colours')
        else:
            src = _('From the colour room (%s)') % S.room_label(colors)
        self.use_accent.setItemText(0, src)
        col = (self._accent_value or default) if own else default
        self.accent_btn.setEnabled(own)
        self.accent_btn.setToolTip(_('Click to choose your accent colour') if own else
                                   _('Accent colour in use, taken from the palette or the room. '
                                     'Choose "Chosen by me" to pick another.'))
        self.accent_btn.setText(col)
        pm = QPixmap(14, 14)
        pm.fill(QColor(col))
        self.accent_btn.setIcon(QIcon(pm))
        self._update_glow_button()

    def _update_glow_button(self):
        mode = self.cf_glow.currentData()
        if mode == 'accent':
            try:
                col = S.resolve_tokens(self.skin)['accent']
            except Exception:
                col = '#3c64d8'
        else:
            col = self._glow_value
        self.cf_glow_btn.setEnabled(mode == 'custom')
        self.cf_glow_btn.setText(col)
        pm = QPixmap(14, 14)
        pm.fill(QColor(col))
        self.cf_glow_btn.setIcon(QIcon(pm))
        self.cf_glow_strength.setEnabled(mode != 'off')
        if getattr(self, 'cf_mode', None) is not None and self.cf_mode.currentData() == 'spines':
            self.cf_glow_btn.setEnabled(False)
            self.cf_glow_strength.setEnabled(False)

    def pick_glow_color(self):
        col = QColorDialog.getColor(QColor(self._glow_value), self,
                                    _('Colour of the floor light'))
        if col.isValid():
            self._glow_value = col.name()
            self.changed()

    def pick_accent(self):
        if self.use_accent.currentData() != 'own':
            return
        start = QColor(self.accent_btn.text())
        col = QColorDialog.getColor(start, self, _('Accent colour'))
        if col.isValid():
            self._accent_value = col.name()
            self.changed()

    def _update_font_note(self):
        spec = self.skin.get('font', '') if self.skin else ''
        if not spec:
            self.font_note.setText(_('The skin uses calibre\'s font.'))
        elif S.resolve_font(spec):
            self.font_note.setText(_('Used for buttons, menus, fields and labels. '
                                     'The book list and the Tag browser keep calibre\'s font.'))
        else:
            self.font_note.setText(_('None of these fonts is installed, so calibre\'s '
                                     'font is used: %s') % spec)

    def _update_hints(self):
        self._update_font_note()
        if S.is_room(self.skin['colors']):
            self.room_hint.setText(_('The room replaces calibre\'s colours while '
                                     'the skin is active.'))
            room_dark = S.resolve_tokens(self.skin)['mode'] == 'dark'
            host_dark = S.engine.host_is_dark()
            if room_dark != host_dark:
                msg = (_('This room is dark but calibre is in light mode.')
                       if room_dark else
                       _('This room is light but calibre is in dark mode.'))
                self.warning.setText('⚠ ' + msg + ' ' + _(
                    'Some icons may not match. You can change calibre\'s mode in '
                    'Preferences > Look & feel.'))
                self.warning.setVisible(True)
            else:
                self.warning.setVisible(False)
        else:
            self.room_hint.setText(_('Only the shape changes; the colours come from '
                                     'calibre or from Palette Switcher.'))
            self.warning.setVisible(False)

    # ------------------------------------------------------------ apply

    def _style_editor(self):
        """Grey window, panels (skin list, settings, preview) in the room's
        colour, so the boxes stand out."""
        try:
            t = S.engine.tokens or S.resolve_tokens(self.skin)
        except Exception:
            return
        grey = S.backdrop_color(t)
        r = min(int(self.skin.get('radius', 8)), 12)
        self.setStyleSheet('''
QDialog#calibre_skins_editor { background: %(grey)s; }
QDialog#calibre_skins_editor > QLabel, QDialog#calibre_skins_editor QSplitter > QWidget > QLabel {
    background: transparent; }
QDialog#calibre_skins_editor QTabWidget::pane {
    background: %(panel)s; border: 1px solid %(border)s; border-radius: %(r)dpx; }
QDialog#calibre_skins_editor QGroupBox#calibre_skins_preview {
    background: %(panel)s; border: 1px solid %(border)s; border-radius: %(r)dpx;
    margin-top: 0; padding-top: 22px; }
QDialog#calibre_skins_editor QGroupBox#calibre_skins_preview::title {
    subcontrol-origin: padding; subcontrol-position: top left; left: 10px; top: 4px; }
QDialog#calibre_skins_editor QScrollArea,
QDialog#calibre_skins_editor QScrollArea > QWidget > QWidget { background: transparent; }
QDialog#calibre_skins_editor QSplitter::handle { background: transparent; }
QDialog#calibre_skins_editor QSplitter::handle:hover { background: rgba(%(arg)s, 60); }
''' % dict(grey=grey, panel=t['base'], border=t['border'], r=r, arg=t['accent_rgb']))

    def apply_live(self):
        try:
            prefs['follow_palette'] = self.follow.isChecked()
            S.engine.apply(self.skin, self.follow.isChecked())
            self._style_editor()
            self.preview.refresh(S.normalize(self.skin),
                                 S.engine.tokens or S.resolve_tokens(S.normalize(self.skin)))
        except Exception as e:
            import traceback
            traceback.print_exc()
            error_dialog(self, _('Could not apply the skin'), str(e),
                         det_msg=traceback.format_exc(), show=True)

    def _save_layout(self):
        try:
            prefs['editor_splitter'] = [int(x) for x in self.splitter.sizes()]
            prefs['editor_size'] = [self.width(), self.height()]
        except Exception:
            pass

    def done(self, r):
        self._save_layout()
        QDialog.done(self, r)

    def use_no_skin(self):
        prefs['enabled'] = False
        S.engine.remove()
        QDialog.accept(self)

    def accept(self):
        self.skin = self.read_controls()
        set_current_skin(self.skin)
        prefs['enabled'] = True
        prefs['follow_palette'] = self.follow.isChecked()
        self.action.apply_current()
        QDialog.accept(self)

    def reject(self):
        if self.orig_enabled:
            S.engine.apply(self.orig_skin, prefs['follow_palette'])
        else:
            S.engine.remove()
        QDialog.reject(self)

    # ------------------------------------------------------------ save / share

    def save_as(self):
        name, ok = QInputDialog.getText(self, _('Save skin'), _('Name of the skin:'),
                                        QLineEdit.EchoMode.Normal,
                                        self.skin.get('name') or '')
        name = (name or '').strip()
        if not ok or not name:
            return
        saved = dict(prefs['saved_skins'])
        if name in saved and not question_dialog(
                self, _('Replace skin?'),
                _('There is already a skin called "%s". Replace it?') % name):
            return
        sk = self.read_controls()
        sk['name'] = name
        saved[name] = sk
        prefs['saved_skins'] = saved
        self.skin = sk
        self.fill_skin_list()

    def delete_skin(self):
        it = self.skin_list.currentItem()
        data = it.data(ROLE_SKIN) if it is not None else None
        if not data or data[0] != 'saved':
            return error_dialog(self, _('Nothing to delete'),
                                _('Select one of your own skins in the list. '
                                  'Built-in skins cannot be deleted.'), show=True)
        name = data[1]
        if not question_dialog(self, _('Delete skin?'),
                               _('Delete the skin "%s"?') % name):
            return
        saved = dict(prefs['saved_skins'])
        saved.pop(name, None)
        prefs['saved_skins'] = saved
        self.fill_skin_list()

    def export_skin(self):
        sk = self.read_controls()
        fname = (sk.get('name') or 'skin').replace(os.sep, '_')
        path = choose_save_file(self, 'calibre-skins-export', _('Export skin'),
                                filters=[(_('Calibre skin'), ['calibre-skin'])],
                                initial_filename=fname + '.calibre-skin')
        if not path:
            return
        with open(path, 'w', encoding='utf-8') as f:
            json.dump({'calibre_skins': 1, 'skin': sk}, f, indent=2,
                      ensure_ascii=False)

    def import_skin(self):
        paths = choose_files(self, 'calibre-skins-import', _('Import skin'),
                             filters=[(_('Calibre skin'), ['calibre-skin', 'json'])],
                             all_files=False, select_only_single_file=True)
        if not paths:
            return
        try:
            with open(paths[0], 'rb') as f:
                data = json.loads(f.read().decode('utf-8'))
            raw = data.get('skin', data) if isinstance(data, dict) else None
            if not isinstance(raw, dict):
                raise ValueError(_('This file does not contain a skin.'))
            sk = S.normalize(raw)
        except Exception as e:
            return error_dialog(self, _('Could not import'), str(e), show=True)
        name = (raw.get('name') or os.path.splitext(os.path.basename(paths[0]))[0]).strip()
        saved = dict(prefs['saved_skins'])
        if name in saved and not question_dialog(
                self, _('Replace skin?'),
                _('There is already a skin called "%s". Replace it?') % name):
            return
        sk['name'] = name
        saved[name] = sk
        prefs['saved_skins'] = saved
        self.skin = sk
        self.fill_skin_list()
        self.load_into_controls(sk)
        self.apply_live()

    def show_generated(self):
        d = QDialog(self)
        d.setWindowTitle(_('Generated stylesheet'))
        lay = QVBoxLayout(d)
        te = QPlainTextEdit(d)
        te.setReadOnly(True)
        te.setPlainText(S.engine.generated_qss(self.read_controls()))
        lay.addWidget(te)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, d)
        cp = bb.addButton(_('&Copy'), QDialogButtonBox.ButtonRole.ActionRole)
        cp.clicked.connect(lambda: QApplication.clipboard().setText(te.toPlainText()))
        bb.rejected.connect(d.reject)
        lay.addWidget(bb)
        d.resize(700, 560)
        d.exec()
