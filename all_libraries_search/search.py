"""Read-only search over calibre metadata.db files. Nothing is ever written."""
import json
import os
import re
import shlex
import unicodedata
from datetime import datetime, timezone
from html import unescape

import apsw

YES, NO = 'Yes', 'No'  # the dialog replaces them with translated words

# field -> keys of the book record that are searched
FIELDS = {
    'all': ('title', 'authors', 'series', 'tags', 'publisher', 'identifiers', 'languages', 'formats', 'custom'),
    'title': ('title',),
    'authors': ('authors',),
    'series': ('series',),
    'tags': ('tags',),
    'publisher': ('publisher',),
    'identifiers': ('identifiers',),
}


def normalize(text):
    text = unicodedata.normalize('NFKD', text or '')
    return ''.join(c for c in text if not unicodedata.combining(c)).casefold()


def parse_query(query):
    """Return (wanted, excluded). Quotes keep a phrase together, -word excludes."""
    lex = shlex.shlex(query, posix=True)
    lex.whitespace_split = True
    lex.quotes = '"'
    lex.escape = ''
    lex.commenters = ''
    try:
        tokens = list(lex)
    except ValueError:  # unbalanced quote
        tokens = query.replace('"', ' ').split()
    wanted, excluded = [], []
    for token in tokens:
        if token.startswith('-') and len(token) > 1:
            excluded.append(normalize(token[1:]))
        elif token:
            wanted.append(normalize(token))
    return wanted, excluded


def db_path(library):
    return os.path.join(library, 'metadata.db')


def _multi(cursor, sql):
    ans = {}
    for book, value in cursor.execute(sql):
        ans.setdefault(book, []).append(value)
    return ans


def _custom_columns(cursor):
    """Columns stored in the database. Composite ones are computed by calibre, so they are not."""
    return list(cursor.execute(
        "SELECT id, label, name, datatype, is_multiple, normalized, display FROM custom_columns "
        "WHERE mark_for_delete=0 AND datatype != 'composite' ORDER BY name"))


def custom_columns(library):
    """Return [('#label', name)] for one library."""
    conn = apsw.Connection(db_path(library), flags=apsw.SQLITE_OPEN_READONLY)
    try:
        conn.setbusytimeout(2000)
        return [('#' + row[1], row[2]) for row in _custom_columns(conn.cursor())]
    finally:
        conn.close()


def _format_custom(value, datatype):
    if datatype == 'bool':
        return YES if value else NO
    if datatype == 'rating':
        return '%g' % (value / 2) if value else ''
    if datatype == 'comments':
        return ' '.join(re.sub(r'<[^>]+>', ' ', unescape(str(value))).split())
    if datatype == 'datetime':
        try:
            d = datetime.fromisoformat(str(value))
            if d.year <= 101:  # calibre's "no date"
                return ''
            # Not d.astimezone(): on Windows it fails with errno 22 for dates before 1970
            if d.tzinfo is None:
                d = d.replace(tzinfo=timezone.utc)
            return d.astimezone(timezone(datetime.now().astimezone().utcoffset())).strftime('%Y-%m-%d')
        except (ValueError, OverflowError, OSError):
            return str(value)[:10]
    return str(value)


def _custom_values(cursor):
    """Return {book_id: {'#label': text}}."""
    ans = {}
    for num, label, _name, datatype, is_multiple, normalized, display in _custom_columns(cursor):
        table = 'custom_column_%d' % num
        if normalized:
            extra = 'l.extra' if datatype == 'series' else 'NULL'
            sql = ('SELECT l.book, c.value, %s FROM books_%s_link l JOIN %s c ON c.id=l.value '
                   'ORDER BY l.id' % (extra, table, table))
        else:
            sql = 'SELECT book, value, NULL FROM %s' % table
        values = {}
        for book, value, extra in cursor.execute(sql):
            if value is None:
                continue
            text = _format_custom(value, datatype)
            if datatype == 'series' and extra is not None:
                text = '%s [%g]' % (text, extra)
            if text:
                values.setdefault(book, []).append(text)
        try:
            names = json.loads(display or '{}').get('is_names')
        except ValueError:
            names = False
        separator = ' & ' if is_multiple and names else ', '
        for book, texts in values.items():
            ans.setdefault(book, {})['#' + label] = separator.join(texts)
    return ans


def read_library(library):
    conn = apsw.Connection(db_path(library), flags=apsw.SQLITE_OPEN_READONLY)
    try:
        conn.setbusytimeout(5000)
        c = conn.cursor()
        authors = _multi(c, 'SELECT l.book, a.name FROM books_authors_link l '
                            'JOIN authors a ON a.id=l.author ORDER BY l.id')
        tags = _multi(c, 'SELECT l.book, t.name FROM books_tags_link l '
                         'JOIN tags t ON t.id=l.tag ORDER BY t.name')
        series = _multi(c, 'SELECT l.book, s.name FROM books_series_link l JOIN series s ON s.id=l.series')
        publishers = _multi(c, 'SELECT l.book, p.name FROM books_publishers_link l '
                               'JOIN publishers p ON p.id=l.publisher')
        languages = _multi(c, 'SELECT l.book, n.lang_code FROM books_languages_link l '
                              'JOIN languages n ON n.id=l.lang_code ORDER BY l.item_order')
        identifiers = _multi(c, "SELECT book, type || ':' || val FROM identifiers")
        formats = {}
        for book, fmt, name in c.execute('SELECT book, format, name FROM data ORDER BY format'):
            formats.setdefault(book, []).append((fmt, name))

        ratings = _multi(c, 'SELECT l.book, r.rating FROM books_ratings_link l JOIN ratings r ON r.id=l.rating')

        custom = _custom_values(c)
        column_names = {'#' + r[1]: r[2] for r in _custom_columns(c)}

        books = []
        for book_id, title, path, series_index, added, pubdate in c.execute(
                'SELECT id, title, path, series_index, timestamp, pubdate FROM books'):
            s = series.get(book_id, [''])[0]
            books.append({
                'id': book_id,
                'library': library,
                'path': path,
                'title': title or '',
                'authors': ' & '.join(a.replace('|', ',') for a in authors.get(book_id, [])),
                'series': '%s [%g]' % (s, series_index or 0) if s else '',
                'series_name': s,
                'series_index': series_index or 0,
                'tags': ', '.join(tags.get(book_id, [])),
                'publisher': ', '.join(publishers.get(book_id, [])),
                'identifiers': ', '.join(identifiers.get(book_id, [])),
                'languages': ', '.join(languages.get(book_id, [])),
                'formats': ', '.join(f for f, _n in formats.get(book_id, [])),
                'rating': _format_custom(ratings.get(book_id, [0])[0], 'rating'),
                'pubdate': _format_custom(pubdate, 'datetime') if pubdate else '',
                'timestamp': _format_custom(added, 'datetime') if added else '',
                'files': [(f, n) for f, n in formats.get(book_id, [])],
                'custom': custom.get(book_id, {}),
                'column_names': column_names,  # shared by all books of the library
            })
            books[-1].update(books[-1]['custom'])
        return books
    finally:
        conn.close()


def read_comments(library, book_id):
    conn = apsw.Connection(db_path(library), flags=apsw.SQLITE_OPEN_READONLY)
    try:
        conn.setbusytimeout(5000)
        for (text,) in conn.cursor().execute('SELECT text FROM comments WHERE book=?', (book_id,)):
            return text or ''
        return ''
    finally:
        conn.close()


def all_comments(library):
    """Return {book_id: comments as stored (HTML)}."""
    conn = apsw.Connection(db_path(library), flags=apsw.SQLITE_OPEN_READONLY)
    try:
        conn.setbusytimeout(5000)
        return {book: text or '' for book, text in conn.cursor().execute('SELECT book, text FROM comments')}
    finally:
        conn.close()


class Cache:
    """Keeps each library in memory until its metadata.db changes."""

    def __init__(self):
        self.data = {}

    def get(self, library):
        stamp = tuple((s.st_mtime_ns, s.st_size) for s in
                      (os.stat(p) for p in (db_path(library), db_path(library) + '-wal') if os.path.exists(p)))
        if not stamp:
            raise FileNotFoundError(db_path(library))
        cached = self.data.get(library)
        if cached is None or cached[0] != stamp:
            books = read_library(library)
            for b in books:
                b['search'] = {k: normalize(b[k]) for k in FIELDS['all'] if k != 'custom'}
                b['search'].update((k, normalize(v)) for k, v in b['custom'].items())
                b['search']['custom'] = '\n'.join(b['search'][k] for k in b['custom'])
            self.data[library] = cached = (stamp, books)
        return cached[1]


def matches(book, field, wanted, excluded):
    if field.startswith('#'):  # custom column: libraries without it never match
        if field not in book['column_names']:
            return False
        haystack = book['search'].get(field, '')
    else:
        haystack = '\n'.join(book['search'][k] for k in FIELDS[field])
    return all(w in haystack for w in wanted) and not any(x in haystack for x in excluded)
