#!/usr/bin/env python
# -*- coding: utf-8 -*-

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

"""'Book page' and 'Author page' window.

A separate window (calibre's main window is not changed) that shows the
current book, or one of its authors, as a page drawn with the skin colours.
Reads the library only; actions (open, edit metadata, search) go through
calibre's own actions, as if the user had clicked them."""

import os
import re
from urllib.parse import unquote

from qt.core import (QCheckBox, QDialog, QHBoxLayout, QLabel, QPushButton, Qt,
                     QTimer, QUrl, QVBoxLayout)

try:
    load_translations()
except NameError:
    pass

READ_LABELS = ('#read', '#leido', '#leído', '#leidos', '#isread', '#is_read')
PAGE_LABELS = ('#pages', '#paginas', '#páginas', '#pagecount', '#page_count', '#count_pages')


# ------------------------------------------------------------------ helpers

def _file_url(path):
    return QUrl.fromLocalFile(path).toString()


def _clean_html(html):
    """Remove scripts, styles, event handlers and images from comments and
    notes (the page runs without JavaScript anyway)."""
    if not html:
        return ''
    html = re.sub(r'(?is)<(script|style|iframe|object|embed)\b.*?</\1\s*>', '', html)
    html = re.sub(r'(?is)<(script|style|iframe|object|embed|link|meta)\b[^>]*>', '', html)
    html = re.sub(r'(?is)<img\b[^>]*>', '', html)
    html = re.sub(r'''(?is)\son\w+\s*=\s*(".*?"|'.*?'|[^\s>]+)''', '', html)
    html = re.sub(r'''(?is)(href|src)\s*=\s*(["'])\s*javascript:.*?\2''', r'\1="#"', html)
    return html


def _find_col(db, labels, datatypes, words):
    fm = db.field_metadata
    keys = list(fm.custom_field_keys())
    for k in keys:
        if k.lower() in labels and fm[k]['datatype'] in datatypes:
            return k
    for k in keys:
        name = (fm[k].get('name') or '').lower()
        if fm[k]['datatype'] in datatypes and any(w in name for w in words):
            return k
    return None


class Library(object):
    """Reads what the pages need from calibre's database (new_api)."""

    def __init__(self, db):
        self.db = db
        # new_api keeps the folder in its backend
        self.library_path = (getattr(db, 'library_path', None)
                             or getattr(getattr(db, 'backend', None), 'library_path', ''))
        self.read_col = _find_col(db, READ_LABELS, ('bool',), ('leído', 'leido', 'read'))
        self.pages_col = _find_col(db, PAGE_LABELS, ('int', 'float'), ('página', 'pagina', 'pages'))

    def cover_url(self, book_id):
        db = self.db
        try:
            if not db.field_for('cover', book_id):
                return ''
            path = os.path.join(self.library_path, db.field_for('path', book_id), 'cover.jpg')
            return _file_url(path) if os.path.exists(path) else ''
        except Exception:
            return ''

    def is_read(self, book_id):
        if not self.read_col:
            return None
        try:
            return bool(self.db.field_for(self.read_col, book_id))
        except Exception:
            return None

    def year(self, book_id):
        try:
            from calibre.utils.date import is_date_undefined
            d = self.db.field_for('pubdate', book_id)
            if d is None or is_date_undefined(d):
                return ''
            return str(d.year)
        except Exception:
            return ''

    def mini(self, book_id, sub=''):
        return dict(id=book_id, title=self.db.field_for('title', book_id) or '',
                    cover_url=self.cover_url(book_id), year=self.year(book_id),
                    read=self.is_read(book_id), sub=sub)

    # -------------------------------------------------------------- book
    def book(self, book_id):
        db = self.db
        mi = db.get_metadata(book_id, get_cover=False)
        from calibre.ebooks.metadata import fmt_sidx
        authors = []
        for name in mi.authors or ():
            aid = db.get_item_id('authors', name)
            if aid is not None:
                authors.append((aid, name))
        series = None
        if mi.series:
            series = (mi.series, fmt_sidx(mi.series_index or 1))
        comments = ''
        if mi.comments:
            try:
                from calibre.library.comments import comments_to_html
                comments = _clean_html(comments_to_html(mi.comments))
            except Exception:
                comments = _clean_html(mi.comments)

        details = []
        if mi.publisher:
            details.append((_('Publisher'), '<a href="cskins:search/%s">%s</a>' % (
                _q('publisher', mi.publisher), _e(mi.publisher))))
        y = self.year(book_id)
        if y:
            details.append((_('Published'), _e(y)))
        if mi.languages:
            try:
                from calibre.utils.localization import calibre_langcode_to_name
                langs = ', '.join(calibre_langcode_to_name(x) for x in mi.languages)
            except Exception:
                langs = ', '.join(mi.languages)
            details.append((_('Language'), _e(langs)))
        if self.pages_col:
            v = db.field_for(self.pages_col, book_id)
            if v:
                details.append((_('Pages'), _e(int(v) if float(v).is_integer() else v)))
        if self.library_path:
            details.append((_('Library'), _e(os.path.basename(self.library_path.rstrip('/\\')))))
        if series:
            details.append((_('Series'), '<a href="cskins:search/%s">%s #%s</a>' % (
                _q('series', series[0]), _e(series[0]), _e(series[1]))))

        formats = []
        from calibre import human_readable
        for fmt in sorted(mi.formats or ()):
            try:
                size = db.format_metadata(book_id, fmt).get('size') or 0
                formats.append((fmt, human_readable(size) if size else ''))
            except Exception:
                formats.append((fmt, ''))

        links = []
        try:
            from calibre.ebooks.metadata.sources.identify import urls_from_identifiers
            for name, _t, _v, url in urls_from_identifiers(mi.identifiers or {}):
                links.append((name, url))
        except Exception:
            pass

        same_series = []
        if series:
            sid = db.get_item_id('series', mi.series)
            if sid is not None:
                ids = [i for i in db.books_for_field('series', sid) if i != book_id]
                ids.sort(key=lambda i: db.field_for('series_index', i) or 0)
                same_series = [self.mini(i, '#' + fmt_sidx(db.field_for('series_index', i) or 1))
                               for i in ids[:40]]

        by_author = set()
        for aid, _n in authors:
            by_author |= set(db.books_for_field('authors', aid))
        by_author.discard(book_id)
        same_author = [self.mini(i) for i in sorted(
            by_author, key=lambda i: (self.year(i) or '9999', db.field_for('sort', i) or ''))[:40]]

        counts = {}
        for tag in mi.tags or ():
            tid = db.get_item_id('tags', tag)
            if tid is None:
                continue
            for i in db.books_for_field('tags', tid):
                counts[i] = counts.get(i, 0) + 1
        for i in list(counts):
            if i == book_id or i in by_author:
                del counts[i]
        best = sorted(counts, key=lambda i: -counts[i])[:18]
        similar = [self.mini(i) for i in best]

        return dict(id=book_id, title=mi.title, authors=authors, series=series,
                    rating=(mi.rating or 0) / 2.0, tags=list(mi.tags or ()),
                    comments=comments, cover_url=self.cover_url(book_id),
                    details=details, formats=formats, links=links,
                    read=self.is_read(book_id), same_series=same_series,
                    same_author=same_author, similar=similar)

    # -------------------------------------------------------------- author
    def author(self, aid, cache_dir):
        db = self.db
        name = db.get_item_name('authors', aid)
        link = ''
        try:
            link = (db.author_data((aid,)).get(aid) or {}).get('link') or ''
        except Exception:
            pass
        description = ''
        photo = ''
        try:
            nd = db.notes_data_for('authors', aid)
        except Exception:
            nd = None
        if nd:
            description = _plain_text(nd, name)
            photo = self._photo(nd.get('resource_hashes') or (), cache_dir)

        ids = list(db.books_for_field('authors', aid))
        ids.sort(key=lambda i: db.field_for('sort', i) or '')
        books = [self.mini(i) for i in ids]
        read_count = None
        if self.read_col:
            read_count = sum(1 for b in books if b['read'])

        groups = {}
        for i in ids:
            s = db.field_for('series', i)
            if s:
                groups.setdefault(s, []).append(i)
        series = []
        for s in sorted(groups):
            members = sorted(groups[s], key=lambda i: db.field_for('series_index', i) or 0)
            cover = ''
            for i in members:
                cover = self.cover_url(i)
                if cover:
                    break
            read_all = bool(self.read_col) and all(self.is_read(i) for i in members)
            series.append(dict(name=s, count=len(members), cover_url=cover,
                               first_id=members[0], read_all=read_all))
        return dict(id=aid, name=name, photo_url=photo, link=link,
                    description=description, books=books, series=series,
                    read_count=read_count, total=len(ids))

    def _photo(self, hashes, cache_dir):
        """First image attached to the author's note, copied to the cache."""
        for h in hashes:
            try:
                res = self.db.get_notes_resource(h)
            except Exception:
                res = None
            if not res:
                continue
            rname = (res.get('name') or '').lower()
            ext = os.path.splitext(rname)[1]
            if ext not in ('.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp'):
                continue
            safe = re.sub(r'[^\w]', '_', h)[:60]
            path = os.path.join(cache_dir, 'author_%s%s' % (safe, ext))
            if not os.path.exists(path):
                try:
                    with open(path, 'wb') as f:
                        f.write(res['data'])
                except Exception:
                    continue
            return _file_url(path)
        return ''


def _plain_text(nd, name):
    """Only the text of the author's note. Notes made by other tools (such as
    GR Author Notes) carry headings, tables, images and styles that do not
    fit the page, so everything but the words is dropped. Table rows become
    "Label: value" lines."""
    from html import unescape
    doc = nd.get('doc') or ''
    if re.sub(r'<[^>]+>|\s|&nbsp;', '', doc):
        doc = re.sub(r'(?is)<(script|style|head)\b.*?</\1\s*>', '', doc)
        doc = re.sub(r'(?is)<img\b[^>]*>', '', doc)

        def row(m):
            cells = re.findall(r'(?is)<t[dh]\b[^>]*>(.*?)</t[dh]\s*>', m.group(1))
            cells = [re.sub(r'\s+', ' ', unescape(re.sub(r'<[^>]+>', ' ', c))).strip() for c in cells]
            cells = [c for c in cells if c]
            return '\n%s\n' % ': '.join(cells)
        doc = re.sub(r'(?is)<tr\b[^>]*>(.*?)</tr\s*>', row, doc)
        doc = re.sub(r'(?i)<br\s*/?>', '\n', doc)
        doc = re.sub(r'(?i)</(p|div|h\d|li|table|blockquote)\s*>', '\n\n', doc)
        doc = re.sub(r'(?i)<(p|div|h\d|li|table|blockquote)\b[^>]*>', '\n', doc)
        text = unescape(re.sub(r'<[^>]+>', '', doc))
    else:
        text = _strip_markdown(nd.get('searchable_text') or '')
    lines = [re.sub(r'[ \t\xa0]+', ' ', x).strip() for x in text.splitlines()]
    # the note often starts with the author's name as a heading
    key = (name or '').lower().strip()
    while lines and (not lines[0] or lines[0].lower().strip(' *#') == key):
        lines.pop(0)
    paras, cur = [], []
    for x in lines:
        if x:
            cur.append(_e(x))
        elif cur:
            paras.append('<br>'.join(cur))
            cur = []
    if cur:
        paras.append('<br>'.join(cur))
    return ''.join('<p>%s</p>' % p for p in paras)


def _strip_markdown(text):
    """calibre keeps a Markdown-like copy of the note for searching."""
    text = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', text)            # images
    text = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', text)          # links
    out = []
    for x in text.splitlines():
        if re.match(r'^\s*[-|: ]{3,}\s*$', x):                    # table rulers
            continue
        x = re.sub(r'^\s*#+\s*', '', x)
        x = x.replace('**', '').replace('__', '')
        if '|' in x:
            x = ': '.join(c.strip() for c in x.split('|') if c.strip())
        out.append(x)
    return '\n'.join(out)


def _e(s):
    from html import escape
    return escape(str(s or ''), quote=True)


def _q(field, value):
    from urllib.parse import quote
    return quote('%s\x1f%s' % (field, value), safe='')


# ------------------------------------------------------------------ window

def _make_view(parent, on_link):
    """QWebEngineView with a private profile, scripts off and our links
    intercepted. Returns None if Qt WebEngine is not available."""
    try:
        from qt.webengine import (QWebEnginePage, QWebEngineProfile,
                                  QWebEngineSettings, QWebEngineView)
    except Exception:
        return None

    class Page(QWebEnginePage):
        def acceptNavigationRequest(self, url, nav_type, is_main_frame):
            scheme = url.scheme()
            if scheme == 'cskins':
                QTimer.singleShot(0, lambda u=url.toString(): on_link(u))
                return False
            if scheme in ('http', 'https', 'mailto'):
                from calibre.gui2 import safe_open_url
                safe_open_url(url)
                return False
            return True

    profile = QWebEngineProfile(parent)   # off the record, only for us
    view = QWebEngineView(parent)
    page = Page(profile, view)
    s = page.settings()
    A = QWebEngineSettings.WebAttribute
    s.setAttribute(A.JavascriptEnabled, False)
    s.setAttribute(A.LocalContentCanAccessFileUrls, True)
    s.setAttribute(A.LocalContentCanAccessRemoteUrls, False)
    view.setPage(page)
    view.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
    return view


class PagesWindow(QDialog):

    def __init__(self, gui):
        QDialog.__init__(self, gui)
        self.gui = gui
        self.setWindowFlags(Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)
        self.history = []
        self.current = None        # ('book', id) or ('author', id)
        self._watched_sm = None

        l = QVBoxLayout(self)
        l.setContentsMargins(0, 0, 0, 0)
        l.setSpacing(0)
        bar = QHBoxLayout()
        bar.setContentsMargins(10, 6, 10, 6)
        self.back_btn = QPushButton('←  ' + _('Back'), self)
        self.back_btn.setAutoDefault(False)
        self.back_btn.clicked.connect(self.go_back)
        bar.addWidget(self.back_btn)
        self.book_btn = QPushButton(_('Book page'), self)
        self.book_btn.setAutoDefault(False)
        self.book_btn.clicked.connect(self.show_current_book)
        bar.addWidget(self.book_btn)
        self.author_btn = QPushButton(_('Author page'), self)
        self.author_btn.setAutoDefault(False)
        self.author_btn.clicked.connect(self.show_current_author)
        bar.addWidget(self.author_btn)
        bar.addStretch(1)
        self.follow = QCheckBox(_('Follow the selected book'), self)
        self.follow.setToolTip(_('Change the page when you select another book in calibre'))
        from calibre_plugins.calibre_skins.config import prefs
        self.follow.setChecked(prefs['pages_follow'])
        self.follow.toggled.connect(self._follow_toggled)
        bar.addWidget(self.follow)
        l.addLayout(bar)

        self.view = _make_view(self, self.on_link)
        if self.view is None:
            msg = QLabel(_('These pages need Qt WebEngine, which this calibre does not have.'), self)
            msg.setAlignment(Qt.AlignmentFlag.AlignCenter)
            l.addWidget(msg, 1)
        else:
            l.addWidget(self.view, 1)

        self._sel_timer = QTimer(self)
        self._sel_timer.setSingleShot(True)
        self._sel_timer.setInterval(150)
        self._sel_timer.timeout.connect(self._selection_settled)
        self.watch_selection()
        self._restore_geometry()

    # ----------------------------------------------------------- settings
    def _restore_geometry(self):
        from calibre_plugins.calibre_skins.config import prefs
        g = prefs['pages_geometry'] or ''
        ok = False
        if g:
            try:
                from qt.core import QByteArray
                ok = self.restoreGeometry(QByteArray.fromHex(g.encode('ascii')))
            except Exception:
                ok = False
        if not ok:
            self.resize(1180, 820)

    def _save_geometry(self):
        from calibre_plugins.calibre_skins.config import prefs
        try:
            prefs['pages_geometry'] = bytes(self.saveGeometry().toHex()).decode('ascii')
        except Exception:
            pass

    def _follow_toggled(self, on):
        from calibre_plugins.calibre_skins.config import prefs
        prefs['pages_follow'] = bool(on)
        if on:
            self._selection_settled()

    def closeEvent(self, ev):
        self._save_geometry()
        QDialog.closeEvent(self, ev)

    def reject(self):
        self._save_geometry()
        QDialog.reject(self)

    # ----------------------------------------------------------- data
    def library(self):
        return Library(self.gui.current_db.new_api)

    def tokens(self):
        from calibre_plugins.calibre_skins import skins as S
        from calibre_plugins.calibre_skins.config import current_skin
        sk = current_skin()
        t = S.engine.tokens if (S.engine.active and S.engine.tokens) else None
        if t is None:
            from qt.core import QApplication
            t = S.resolve_tokens(sk, QApplication.instance().palette())
        return t, sk.get('radius', 8)

    def current_book_id(self):
        v = self.gui.library_view
        idx = v.currentIndex()
        if not idx.isValid():
            return None
        try:
            return v.model().id(idx)
        except Exception:
            return None

    # ----------------------------------------------------------- selection
    def watch_selection(self):
        """(Re)connect to the book list; called again after a library change."""
        try:
            sm = self.gui.library_view.selectionModel()
        except Exception:
            return
        if sm is self._watched_sm or sm is None:
            return
        if self._watched_sm is not None:
            try:
                self._watched_sm.currentChanged.disconnect(self._selection_changed)
            except Exception:
                pass
        self._watched_sm = sm
        sm.currentChanged.connect(self._selection_changed)

    def _selection_changed(self, *a):
        if self.isVisible() and self.follow.isChecked():
            self._sel_timer.start()

    def _selection_settled(self):
        if not (self.isVisible() and self.follow.isChecked()):
            return
        bid = self.current_book_id()
        if bid is None:
            return
        kind = self.current[0] if self.current else 'book'
        if kind == 'author':
            self.show_current_author(push=False)
        elif self.current != ('book', bid):
            self.show_book(bid, push=False)

    # ----------------------------------------------------------- pages
    def _set_html(self, html, title):
        self.setWindowTitle(title)
        self.back_btn.setEnabled(bool(self.history))
        if self.view is None:
            return
        from calibre_plugins.calibre_skins.skins import _cache_dir
        self.view.setHtml(html, QUrl.fromLocalFile(os.path.join(_cache_dir(), 'page.html')))

    def _message(self, text):
        from calibre_plugins.calibre_skins import page_html as H
        t, r = self.tokens()
        self._set_html(H.message_page(t, text, r), _('Book page'))

    def _push(self):
        if self.current:
            self.history.append(self.current)
            del self.history[:-50]

    def show_book(self, book_id, push=True):
        from calibre_plugins.calibre_skins import page_html as H
        try:
            data = self.library().book(book_id)
        except Exception:
            import traceback
            traceback.print_exc()
            self._message(_('This book could not be read.'))
            return
        if push:
            self._push()
        self.current = ('book', book_id)
        t, r = self.tokens()
        self._set_html(H.book_page(data, t, r), '%s — %s' % (data['title'], _('Book page')))

    def show_author(self, aid, push=True):
        from calibre_plugins.calibre_skins import page_html as H
        from calibre_plugins.calibre_skins.skins import _cache_dir
        try:
            data = self.library().author(aid, _cache_dir())
        except Exception:
            import traceback
            traceback.print_exc()
            self._message(_('This author could not be read.'))
            return
        if push:
            self._push()
        self.current = ('author', aid)
        t, r = self.tokens()
        self._set_html(H.author_page(data, t, r), '%s — %s' % (data['name'], _('Author page')))

    def show_current_book(self, *a, push=True):
        bid = self.current_book_id()
        if bid is None:
            self._message(_('Select a book in calibre to see its page.'))
            return
        self.show_book(bid, push=push)

    def show_current_author(self, *a, push=True):
        bid = self.current_book_id()
        if bid is None:
            self._message(_('Select a book in calibre to see its author.'))
            return
        db = self.gui.current_db.new_api
        authors = db.field_for('authors', bid) or ()
        aid = db.get_item_id('authors', authors[0]) if authors else None
        if aid is None:
            self._message(_('This book has no author.'))
            return
        if self.current == ('author', aid):
            return
        self.show_author(aid, push=push)

    def go_back(self):
        if not self.history:
            return
        kind, ident = self.history.pop()
        if kind == 'book':
            self.show_book(ident, push=False)
        else:
            self.show_author(ident, push=False)

    def refresh(self):
        """Draw the page again (new colours, library change)."""
        if not self.current:
            return
        kind, ident = self.current
        try:
            if kind == 'book':
                self.show_book(ident, push=False)
            else:
                self.show_author(ident, push=False)
        except Exception:
            self.current = None

    def library_changed(self):
        self.history = []
        self.current = None
        self.watch_selection()
        if self.isVisible():
            self.show_current_book(push=False)

    # ----------------------------------------------------------- links
    def on_link(self, url):
        path = url[len('cskins:'):] if url.startswith('cskins:') else url
        kind, _sep, arg = path.partition('/')
        if kind in ('book', 'author', 'open', 'edit', 'select'):
            try:
                ident = int(arg)
            except ValueError:
                return
        if kind == 'book':
            self.show_book(ident)
        elif kind == 'author':
            self.show_author(ident)
        elif kind == 'open':
            self._select(ident)
            self._trigger('View')
        elif kind == 'edit':
            self._select(ident)
            self._trigger('Edit Metadata')
        elif kind == 'select':
            self._select(ident)
            self.gui.raise_()
            self.gui.activateWindow()
        elif kind == 'search':
            field, _s, value = unquote(arg).partition('\x1f')
            if field and value:
                value = value.replace('\\', '\\\\').replace('"', '\\"')
                self.gui.search.set_search_string('%s:"=%s"' % (field, value))
                self.gui.raise_()
                self.gui.activateWindow()

    def _select(self, book_id):
        try:
            self.gui.library_view.select_rows([book_id])
        except Exception:
            pass

    def _trigger(self, name):
        ac = self.gui.iactions.get(name)
        if ac is not None:
            ac.qaction.trigger()
