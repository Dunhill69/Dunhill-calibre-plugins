from calibre.ebooks.metadata.sources.base import Source
from calibre.ebooks.metadata.book.base import Metadata

import urllib.request
import urllib.parse
import json
import datetime
import re
import threading
import time

BASE = 'https://openlibrary.org'
# Open Library pide que las aplicaciones se identifiquen
USER_AGENT = 'OpenLibraryPlus/2.3 (calibre plugin; +https://github.com/Dunhill69)'

_lock = threading.Lock()
_last_request = [0.0]


class OpenLibraryPlus(Source):

    name = 'OpenLibraryPlus'
    description = 'OpenLibrary metadata (API JSON) with cover, rating, tags and series'
    author = 'Walter - Dunhill'
    version = (2, 3, 0)
    minimum_calibre_version = (6, 0, 0)
    supported_platforms = ['windows', 'osx', 'linux']
    capabilities = frozenset(['identify', 'cover'])
    touched_fields = frozenset([
        'title', 'authors', 'identifier:openlibrary', 'identifier:isbn',
        'comments', 'publisher', 'pubdate', 'languages', 'rating', 'tags',
        'series',
    ])

    # --------------------------------------------------
    # Utils
    # --------------------------------------------------

    def fetch_url(self, url, timeout=30):
        # Como mucho 1 pedido por segundo (límite de Open Library)
        with _lock:
            wait = 1.0 - (time.monotonic() - _last_request[0])
            if wait > 0:
                time.sleep(wait)
            _last_request[0] = time.monotonic()
        req = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()

    def fetch_json(self, log, url, timeout):
        try:
            return json.loads(self.fetch_url(url, timeout).decode('utf-8'))
        except Exception as e:
            log.error(f'Error en {url}: {e}')
            return {}

    def search(self, log, timeout, **params):
        params.setdefault('limit', 1)
        params['fields'] = ('key,author_name,ratings_average,series_name,'
                            'series_position,editions,editions.key')
        url = f'{BASE}/search.json?{urllib.parse.urlencode(params)}'
        docs = self.fetch_json(log, url, timeout).get('docs')
        return docs[0] if docs else {}

    def clean_ol_id(self, value):
        m = re.search(r'OL\d+[MW]', value or '', re.I)
        return m.group(0).upper() if m else None

    def parse_publish_date(self, raw):
        m = re.search(r'\b(\d{4})\b', raw or '')
        if not m or not int(m.group(1)):
            return None
        return datetime.datetime(int(m.group(1)), 1, 2,
                                 tzinfo=datetime.timezone.utc)

    def text_value(self, value):
        if isinstance(value, dict):
            value = value.get('value')
        return value.strip() if isinstance(value, str) else ''

    def parse_tags(self, subjects):
        tags = []
        for s in subjects:
            # Descartar etiquetas internas (nyt:..., award:..., series:...)
            if ':' in s or '=' in s:
                continue
            s = s.replace(',', ';').strip()
            if s and s not in tags:
                tags.append(s)
        return tags[:15]

    def parse_series(self, doc, edition, subjects):
        names = doc.get('series_name') or []
        if names:
            positions = doc.get('series_position') or []
            return names[0], positions[0] if positions else None
        for raw in edition.get('series') or []:
            m = re.match(r'(.+?)\s*(?:--|—|–|#|;|,)\s*(?:#|v\.|vol\.|bk\.|book )?\s*'
                         r'(\d+(?:\.\d+)?)\s*\)?$', raw.strip(), re.I)
            if m:
                return m.group(1).strip(' ,;-'), m.group(2)
            return raw.strip(), None
        for s in subjects:
            if s.lower().startswith('series:'):
                return s.split(':', 1)[1].replace('_', ' ').strip(), None
        return None, None

    # --------------------------------------------------
    # IDENTIFY
    # --------------------------------------------------

    def identify(self, log, result_queue, abort,
                 title=None, authors=None, identifiers={},
                 timeout=30, **kwargs):
        try:
            mi = self.build_metadata(log, abort, title, authors,
                                     identifiers, timeout)
        except Exception as e:
            log.exception(f'Identify error: {e}')
            return str(e)
        if mi is not None:
            mi.source_relevance = 0
            self.clean_downloaded_metadata(mi)
            result_queue.put(mi)

    def build_metadata(self, log, abort, title, authors, identifiers, timeout):
        ol_id = self.clean_ol_id(identifiers.get('openlibrary'))
        isbn = re.sub(r'[^0-9Xx]', '', identifiers.get('isbn', ''))
        edition, doc = {}, {}

        # --- Buscar por ISBN ---
        if not ol_id and isbn:
            edition = self.fetch_json(log, f'{BASE}/isbn/{isbn}.json', timeout)
            ol_id = self.clean_ol_id(edition.get('key'))

        # --- Buscar por título / autor ---
        if not ol_id and title:
            params = {'title': title}
            if authors:
                params['author'] = authors[0]
            doc = self.search(log, timeout, **params)
            if not doc:
                q = f'{title} {authors[0]}' if authors else title
                doc = self.search(log, timeout, q=q)
            eds = (doc.get('editions') or {}).get('docs') or []
            ol_id = self.clean_ol_id(
                eds[0]['key'] if eds else doc.get('key'))

        if not ol_id or abort.is_set():
            return None

        # --- Edición y obra ---
        work_key = None
        if ol_id.endswith('W'):
            work_key = f'/works/{ol_id}'
        else:
            if not edition:
                edition = self.fetch_json(
                    log, f'{BASE}/books/{ol_id}.json', timeout)
            works = edition.get('works') or []
            work_key = works[0]['key'] if works else None

        work = self.fetch_json(
            log, f'{BASE}{work_key}.json', timeout) if work_key else {}
        if not edition and not work:
            return None

        # Autores, puntuación y serie vienen de la búsqueda
        if work_key and not doc.get('author_name'):
            doc = self.search(log, timeout, q=f'key:{work_key}') or doc

        title_val = edition.get('title') or work.get('title') or title
        authors_val = doc.get('author_name') or []
        if not authors_val:
            refs = edition.get('authors') or [
                a.get('author') or {} for a in work.get('authors') or []]
            for ref in refs[:4]:
                if ref.get('key'):
                    name = self.fetch_json(
                        log, f'{BASE}{ref["key"]}.json', timeout).get('name')
                    if name:
                        authors_val.append(name)

        mi = Metadata(title_val, authors_val or authors or [])
        mi.set_identifier('openlibrary', ol_id)

        isbns = (edition.get('isbn_13') or []) + (edition.get('isbn_10') or [])
        if isbn or isbns:
            mi.isbn = isbn or isbns[0]

        desc = (self.text_value(edition.get('description'))
                or self.text_value(work.get('description')))
        if desc:
            mi.comments = desc

        pubdate = self.parse_publish_date(
            edition.get('publish_date') or work.get('first_publish_date'))
        if pubdate:
            mi.pubdate = pubdate

        if edition.get('publishers'):
            mi.publisher = edition['publishers'][0]

        if edition.get('languages'):
            mi.language = edition['languages'][0]['key'].split('/')[-1]

        if doc.get('ratings_average'):
            rating = int(round(float(doc['ratings_average'])))
            if 0 <= rating <= 5:
                mi.rating = rating

        subjects = work.get('subjects') or edition.get('subjects') or []
        tags = self.parse_tags(subjects)
        if tags:
            mi.tags = tags

        series, position = self.parse_series(doc, edition, subjects)
        if series:
            mi.series = series
            m = re.search(r'\d+(?:\.\d+)?', str(position or ''))
            mi.series_index = float(m.group(0)) if m else 1.0

        covers = [c for c in (edition.get('covers') or []) +
                  (work.get('covers') or []) if c and c > 0]
        if covers:
            url = f'https://covers.openlibrary.org/b/id/{covers[0]}-L.jpg'
            self.cache_identifier_to_cover_url(ol_id, url)
            mi.has_cached_cover_url = True

        return mi

    # --------------------------------------------------
    # COVER
    # --------------------------------------------------

    def get_cached_cover_url(self, identifiers):
        ol_id = self.clean_ol_id(identifiers.get('openlibrary'))
        return self.cached_identifier_to_cover_url(ol_id) if ol_id else None

    def download_cover(self, log, result_queue, abort,
                       title=None, authors=None, identifiers={},
                       timeout=30, **kwargs):
        url = self.get_cached_cover_url(identifiers)

        if not url:
            ol_id = self.clean_ol_id(identifiers.get('openlibrary'))
            isbn = re.sub(r'[^0-9Xx]', '', identifiers.get('isbn', ''))
            if ol_id:
                kind = 'works' if ol_id.endswith('W') else 'books'
                data = self.fetch_json(
                    log, f'{BASE}/{kind}/{ol_id}.json', timeout)
                covers = [c for c in data.get('covers') or [] if c and c > 0]
                if covers:
                    url = f'https://covers.openlibrary.org/b/id/{covers[0]}-L.jpg'
            if not url and isbn:
                url = (f'https://covers.openlibrary.org/b/isbn/{isbn}-L.jpg'
                       '?default=false')

        if not url or abort.is_set():
            return

        try:
            result_queue.put((self, self.fetch_url(url, timeout)))
        except Exception as e:
            log.error(f'Cover download error: {e}')
