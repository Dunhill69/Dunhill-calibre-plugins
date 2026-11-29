#!/usr/bin/env python
# -*- coding: utf-8 -*-

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

"""HTML for the 'Book page' and 'Author page' windows.

Pure functions: they get plain dicts (filled by pages.py from the library)
and the skin colours, and return a complete HTML document. No JavaScript:
tabs and "Show more" work with CSS only, so the page can run with scripts
turned off. Internal links use the cskins: scheme and are handled by the
window (open a book, go to an author, search the library...)."""

from html import escape

try:
    load_translations()
except NameError:
    pass


def e(s):
    return escape(str(s or ''), quote=True)


def _css(t, radius):
    r = max(4, min(int(radius or 8), 16))
    return '''
:root { color-scheme: %(scheme)s; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: %(window)s; color: %(text)s;
  font-family: system-ui, "Segoe UI", "Noto Sans", "DejaVu Sans", sans-serif; font-size: 14px; }
a { color: %(accent)s; text-decoration: none; }
a:hover { text-decoration: underline; }
.wrap { padding: 22px 26px 30px; }
.muted { color: %(muted)s; }
.serif { font-family: Georgia, "Noto Serif", "DejaVu Serif", serif; }

/* ---------- book page ---------- */
.book { display: grid; grid-template-columns: 230px minmax(0, 1fr) 300px; gap: 28px; align-items: start; }
@media (max-width: 980px) { .book { grid-template-columns: 200px minmax(0, 1fr); }
  .book .side { grid-column: 1 / -1; } }
@media (max-width: 640px) { .book { grid-template-columns: 1fr; } }
.cover { width: 100%%; border-radius: %(r2)spx; box-shadow: 0 10px 26px rgba(0,0,0,.28); display: block; }
.nocover { width: 100%%; aspect-ratio: 2 / 3; border-radius: %(r2)spx; background: %(subtle)s;
  border: 1px solid %(border)s; display: flex; align-items: center; justify-content: center;
  padding: 16px; text-align: center; font-size: 18px; color: %(muted)s; }
.btn { display: flex; align-items: center; justify-content: center; gap: 8px; padding: 9px 14px;
  border-radius: %(r)spx; border: 1px solid %(border)s; background: %(base)s; color: %(text)s;
  font-weight: 600; margin-top: 10px; }
.btn:hover { background: %(hover)s; text-decoration: none; }
.btn.primary { background: %(accent)s; border-color: %(accent)s; color: %(on_accent)s; }
.btn.primary:hover { background: %(accent_hover)s; }
.btnrow { display: flex; gap: 8px; } .btnrow .btn { flex: 1; font-size: 12px; text-align: center; padding: 8px 6px; }
.series-line { font-size: 12px; font-weight: 700; letter-spacing: .02em; color: %(accent)s; margin: 2px 0 6px; }
h1 { font-family: Georgia, "Noto Serif", "DejaVu Serif", serif; font-size: 30px; line-height: 1.15; margin: 0 0 10px; }
.byline { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; margin-bottom: 14px; }
.byline .sep { width: 1px; height: 16px; background: %(border_strong)s; }
.stars { color: %(star)s; letter-spacing: 2px; font-size: 16px; }
.stars .off { color: %(border_strong)s; }
.chips { display: flex; flex-wrap: wrap; gap: 7px; margin: 10px 0; }
.chip { display: inline-block; padding: 4px 11px; border-radius: 999px; background: %(chip)s;
  color: %(text)s; font-size: 12px; border: 1px solid transparent; }
a.chip:hover { border-color: %(accent)s; text-decoration: none; }
.chip.read { background: %(ok_bg)s; color: %(ok)s; font-weight: 600; }
.syn-head { display: flex; justify-content: space-between; align-items: baseline; margin: 18px 0 6px; }
.syn-head b { font-size: 15px; }
.syn { position: relative; }
.syn .txt { line-height: 1.6; max-height: 9.6em; overflow: hidden; }
.syn .txt p:first-child { margin-top: 0; }
.syn input { display: none; }
.syn label { cursor: pointer; color: %(accent)s; font-size: 13px; }
.syn label .less { display: none; }
.syn input:checked ~ .txt { max-height: none; }
.syn input:checked + .syn-head label .more { display: none; }
.syn input:checked + .syn-head label .less { display: inline; }
.card { background: %(base)s; border: 1px solid %(border)s; border-radius: %(r2)spx; padding: 14px 16px; margin-bottom: 14px; }
.card h3 { margin: 0 0 10px; font-size: 14px; }
.kv { display: flex; justify-content: space-between; gap: 12px; padding: 7px 0; font-size: 13px; }
.kv + .kv { border-top: 1px solid %(subtle)s; }
.kv .k { color: %(muted)s; white-space: nowrap; }
.kv .v { font-weight: 600; text-align: right; }
.fmt { display: flex; justify-content: space-between; align-items: center; padding: 4px 0; font-size: 13px; }
.fmt .chip { background: %(ok_bg)s; color: %(ok)s; font-weight: 700; }
.tabs { margin-top: 26px; border-top: 1px solid %(border)s; padding-top: 6px; }
.tabs > input { display: none; }
.tabs > label { display: inline-block; padding: 9px 4px 8px; margin-right: 22px; cursor: pointer;
  font-weight: 600; color: %(muted)s; border-bottom: 2px solid transparent; }
.tabs > .panel { display: none; padding-top: 16px; }
#t1:checked ~ label[for=t1], #t2:checked ~ label[for=t2], #t3:checked ~ label[for=t3] {
  color: %(text)s; border-bottom-color: %(accent)s; }
#t1:checked ~ .p1, #t2:checked ~ .p2, #t3:checked ~ .p3 { display: block; }
.shelf { display: flex; flex-wrap: wrap; gap: 18px; }
.mini { width: 112px; color: %(text)s; font-size: 12px; text-align: center; }
.mini:hover { text-decoration: none; }
.mini img, .mini .ph { width: 112px; height: 168px; object-fit: cover; border-radius: %(r)spx;
  box-shadow: 0 4px 12px rgba(0,0,0,.22); display: block; margin-bottom: 7px; }
.mini .ph { background: %(subtle)s; border: 1px solid %(border)s; padding: 8px; display: flex;
  align-items: center; justify-content: center; color: %(muted)s; }
.mini:hover img { transform: translateY(-2px); box-shadow: 0 8px 18px rgba(0,0,0,.28); }
.mini .y { color: %(muted)s; }
.mini .tick { position: relative; }
.mini .tick::after { content: "\\2713"; position: absolute; top: 0; left: 0; width: 26px; height: 26px;
  background: %(ok)s; color: #fff; font-size: 13px; border-radius: %(r)spx 0 %(r)spx 0;
  display: flex; align-items: center; justify-content: center; }
.empty { color: %(muted)s; font-style: italic; }
.credit { margin: 34px 0 0; text-align: center; font-size: 11px; color: %(muted)s; }

/* ---------- author page ---------- */
.author { display: grid; grid-template-columns: 270px minmax(0, 1fr); gap: 30px; align-items: start; }
@media (max-width: 760px) { .author { grid-template-columns: 1fr; } }
.photo { width: 100%%; aspect-ratio: 4 / 5; object-fit: cover; border-radius: %(r3)spx; display: block;
  box-shadow: 0 10px 26px rgba(0,0,0,.25); }
.initials { width: 100%%; aspect-ratio: 4 / 5; border-radius: %(r3)spx; background: %(subtle)s;
  border: 1px solid %(border)s; display: flex; align-items: center; justify-content: center;
  font-family: Georgia, serif; font-size: 72px; color: %(muted)s; }
.stat { margin-top: 12px; border: 1px solid %(border)s; background: %(base)s; border-radius: %(r)spx;
  padding: 8px 12px; display: flex; justify-content: space-between; align-items: center; }
.stat small { color: %(muted)s; display: block; font-size: 11px; }
.stat .big { font-family: Georgia, serif; font-size: 26px; color: %(accent)s; }
.bar { height: 6px; border-radius: 3px; background: %(subtle)s; margin-top: 8px; overflow: hidden; }
.bar i { display: block; height: 100%%; background: %(accent)s; }
.label { margin: 18px 0 6px; font-size: 11px; letter-spacing: .12em; text-transform: uppercase; color: %(muted)s; }
.desc { line-height: 1.6; font-size: 13px; }
.desc img { display: none; }
.series-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 18px; }
.scard { display: block; background: %(base)s; border: 1px solid %(border)s; border-radius: %(r3)spx;
  padding: 14px; color: %(text)s; box-shadow: 0 4px 14px rgba(0,0,0,.10); }
.scard:hover { text-decoration: none; border-color: %(accent)s; }
.scard .top { display: flex; justify-content: flex-end; gap: 6px; }
.badge { background: %(badge)s; color: #fff; border-radius: 999px; padding: 2px 9px; font-size: 12px; font-weight: 700; }
.scard img, .scard .ph { display: block; margin: 8px auto 12px; height: 170px; max-width: 100%%;
  border-radius: %(r)spx; box-shadow: 0 4px 12px rgba(0,0,0,.22); }
.scard .ph { width: 114px; background: %(subtle)s; }
.scard h4 { margin: 10px 0 4px; font-size: 16px; }
.scard .foot { display: flex; justify-content: space-between; align-items: center; margin-top: 10px; }
'''.replace('%(r)s', str(r)).replace('%(r2)s', str(r + 4)).replace('%(r3)s', str(r + 8)) % t


def _colors(t):
    from calibre_plugins.calibre_skins.skins import mix, luminance
    dark = luminance(t['window']) < 0.2
    c = dict(t)
    c.setdefault('hover', mix(t['base'], t['accent'], 0.10))
    c.setdefault('accent_hover', mix(t['accent'], '#000000', 0.12))
    c['scheme'] = 'dark' if dark else 'light'
    c['chip'] = mix(t['base'], t['text'], 0.10)
    c['star'] = '#e0a526'
    c['ok'] = '#3fae5a' if not dark else '#62c47b'
    c['ok_bg'] = mix(t['base'], c['ok'], 0.18)
    c['badge'] = mix(t['text'], t['window'], 0.35)
    return c


def _doc(t, radius, title, body, credit=True):
    foot = ('<p class="credit">%s</p>' % e(_('Views inspired by the Reading Nook plugin by sornay.'))) if credit else ''
    return ('<!DOCTYPE html><html><head><meta charset="utf-8"><title>%s</title>'
            '<style>%s</style></head><body><div class="wrap">%s%s</div></body></html>') % (
                e(title), _css(_colors(t), radius), body, foot)


def stars(rating):
    """rating 0..5 (halves allowed) -> five stars."""
    try:
        full = int(round(float(rating or 0)))
    except Exception:
        full = 0
    full = max(0, min(5, full))
    return '<span class="stars">%s<span class="off">%s</span></span>' % (
        '★' * full, '☆' * (5 - full))


def _cover(url, title, cls='cover'):
    if url:
        return '<img class="%s" src="%s" alt="">' % (cls, e(url))
    return '<div class="no%s serif">%s</div>' % (cls, e(title))


def _mini(b):
    img = ('<img src="%s" alt="">' % e(b['cover_url'])) if b.get('cover_url') else (
        '<div class="ph">%s</div>' % e(b['title']))
    if b.get('read'):
        img = '<div class="tick">%s</div>' % img
    year = ('<div class="y">%s</div>' % e(b['year'])) if b.get('year') else ''
    sub = ('<div class="y">%s</div>' % e(b['sub'])) if b.get('sub') else ''
    return '<a class="mini" href="cskins:book/%d" title="%s">%s<div>%s</div>%s%s</a>' % (
        b['id'], e(b['title']), img, e(b['title']), sub, year)


def _shelf(books, empty):
    if not books:
        return '<p class="empty">%s</p>' % e(empty)
    return '<div class="shelf">%s</div>' % ''.join(_mini(b) for b in books)


def book_page(b, t, radius=8):
    """b: dict(id, title, authors=[(id, name)], series=(name, index) or None,
    rating, tags, comments, cover_url, details=[(label, value)],
    formats=[(fmt, size)], links=[(label, url)], read, same_series,
    same_author, similar)."""
    left = [_cover(b.get('cover_url'), b['title'])]
    left.append('<a class="btn primary" href="cskins:open/%d">\U0001F4D6&nbsp; %s</a>' % (
        b['id'], e(_('Open book'))))
    left.append('<div class="btnrow"><a class="btn" href="cskins:edit/%d">%s</a>'
                '<a class="btn" href="cskins:select/%d">%s</a></div>' % (
                    b['id'], e(_('Edit metadata')), b['id'], e(_('Show in library'))))

    mid = []
    if b.get('series'):
        name, idx = b['series']
        mid.append('<div class="series-line"><a href="cskins:search/%s">%s #%s</a></div>' % (
            e(_search('series', name)), e(name), e(idx)))
    mid.append('<h1>%s</h1>' % e(b['title']))
    by = []
    if b.get('authors'):
        by.append(', '.join('<a href="cskins:author/%d">%s</a>' % (aid, e(n))
                            for aid, n in b['authors']))
    by.append('<span class="sep"></span>' + stars(b.get('rating')))
    if b.get('read'):
        by.append('<span class="chip read">✓ %s</span>' % e(_('Read')))
    mid.append('<div class="byline">%s</div>' % ''.join(by))
    if b.get('comments'):
        mid.append(
            '<div class="syn"><input type="checkbox" id="more">'
            '<div class="syn-head"><b>%s</b><label for="more"><span class="more">%s</span>'
            '<span class="less">%s</span></label></div>'
            '<div class="txt">%s</div></div>' % (
                e(_('Synopsis')), e(_('Show more')), e(_('Show less')), b['comments']))
    else:
        mid.append('<div class="syn-head"><b>%s</b></div><p class="empty">%s</p>' % (
            e(_('Synopsis')), e(_('This book has no synopsis.'))))
    if b.get('tags'):
        mid.append('<div class="chips">%s</div>' % ''.join(
            '<a class="chip" href="cskins:search/%s">%s</a>' % (e(_search('tags', x)), e(x))
            for x in b['tags']))

    side = []
    if b.get('details'):
        side.append('<div class="card"><h3>%s</h3>%s</div>' % (
            e(_('Book details')), ''.join(
                '<div class="kv"><span class="k">%s</span><span class="v">%s</span></div>' % (
                    e(k), v) for k, v in b['details'])))
    if b.get('formats'):
        side.append('<div class="card"><h3>%s</h3>%s</div>' % (
            e(_('Formats')), ''.join(
                '<div class="fmt"><span class="chip">● %s</span><span class="muted">%s</span></div>' % (
                    e(f), e(s)) for f, s in b['formats'])))
    if b.get('links'):
        side.append('<div class="card"><h3>%s</h3>%s</div>' % (
            e(_('Links')), ' &middot; '.join(
                '<a href="%s">%s ↗</a>' % (e(u), e(l)) for l, u in b['links'])))

    body = ['<div class="book"><div>%s</div><div>%s</div><div class="side">%s</div></div>' % (
        ''.join(left), ''.join(mid), ''.join(side))]
    tabs = []
    if b.get('series'):
        tabs.append((_('More in the series'), _shelf(b.get('same_series'), _('No other books in this series.'))))
    tabs.append((_('By the author'), _shelf(b.get('same_author'), _('No other books by this author.'))))
    tabs.append((_('Similar books'), _shelf(b.get('similar'), _('No similar books found.'))))
    body.append(_tabs(tabs))
    return _doc(t, radius, b['title'], ''.join(body))


def _tabs(tabs):
    out = ['<div class="tabs">']
    for i, (label, _p) in enumerate(tabs, 1):
        out.append('<input type="radio" name="tabs" id="t%d"%s>' % (i, ' checked' if i == 1 else ''))
    for i, (label, _p) in enumerate(tabs, 1):
        out.append('<label for="t%d">%s</label>' % (i, e(label)))
    for i, (_l, panel) in enumerate(tabs, 1):
        out.append('<div class="panel p%d">%s</div>' % (i, panel))
    out.append('</div>')
    return ''.join(out)


def _search(field, value):
    """Text after cskins:search/ ; the window builds the calibre search."""
    from urllib.parse import quote
    return quote('%s\x1f%s' % (field, value), safe='')


def initials(name):
    parts = [p for p in (name or '').replace(',', ' ').split() if p[:1].isalpha()]
    if not parts:
        return '?'
    if len(parts) == 1:
        return parts[0][0].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def author_page(a, t, radius=8):
    """a: dict(id, name, photo_url, link, description, books=[mini],
    series=[dict(name, count, cover_url, first_id, read_all)], read_count
    (None when there is no 'read' column), total)."""
    left = []
    if a.get('photo_url'):
        left.append('<img class="photo" src="%s" alt="">' % e(a['photo_url']))
    else:
        left.append('<div class="initials">%s</div>' % e(initials(a['name'])))
    total = a.get('total') or 0
    if a.get('read_count') is not None and total:
        pct = int(round(100.0 * a['read_count'] / total))
        left.append('<div class="stat"><div><small>%s</small><b>%s</b></div><span class="big">%d%%</span></div>'
                    '<div class="bar"><i style="width:%d%%"></i></div>' % (
                        e(_('You have read')), e(_('%(read)d of %(total)d') % dict(read=a['read_count'], total=total)),
                        pct, pct))
    else:
        left.append('<div class="stat"><div><small>%s</small><b>%d</b></div></div>' % (
            e(_('Books in the library')), total))
    left.append('<div class="label">%s</div>' % e(_('Description')))
    if a.get('link'):
        left.append('<p class="muted" style="font-size:12px;margin:0 0 8px">%s <a href="%s"><b>%s ↗</b></a></p>' % (
            e(_('Author page:')), e(a['link']), e(_link_name(a['link']))))
    if a.get('description'):
        left.append('<div class="desc">%s</div>' % a['description'])
    else:
        left.append('<p class="empty desc">%s</p>' % e(_(
            'No notes for this author yet. Add them in calibre with a right click on '
            'the author in the Tag browser > Create note.')))

    right = ['<h1>%s</h1>' % e(a['name'])]
    books_panel = _shelf(a.get('books'), _('No books.'))
    if a.get('series'):
        cards = []
        for s in a['series']:
            img = ('<img src="%s" alt="">' % e(s['cover_url'])) if s.get('cover_url') else '<div class="ph"></div>'
            read = ('<span class="chip read">✓ %s</span>' % e(_('Read'))) if s.get('read_all') else ''
            cards.append(
                '<a class="scard" href="cskins:book/%d"><div class="top"><span class="badge">\U0001F4DA %d</span></div>'
                '%s<h4>%s</h4><div class="foot"><span class="muted">%s</span>%s</div></a>' % (
                    s['first_id'], s['count'], img, e(s['name']),
                    e(_('%d in the library') % s['count']), read))
        series_panel = '<div class="series-grid">%s</div>' % ''.join(cards)
    else:
        series_panel = '<p class="empty">%s</p>' % e(_('No series.'))
    right.append(_tabs([
        ('%s  %d' % (_('Books'), total), books_panel),
        ('%s  %d' % (_('Series'), len(a.get('series') or ())), series_panel),
    ]).replace('class="tabs"', 'class="tabs" style="margin-top:6px;border-top:none"'))
    body = '<div class="author"><div>%s</div><div>%s</div></div>' % (''.join(left), ''.join(right))
    return _doc(t, radius, a['name'], body)


def _link_name(url):
    u = (url or '').lower()
    for key, name in (('goodreads', 'Goodreads'), ('wikipedia', 'Wikipedia'),
                      ('openlibrary', 'Open Library'), ('amazon', 'Amazon')):
        if key in u:
            return name
    try:
        from urllib.parse import urlparse
        return urlparse(url).netloc or url
    except Exception:
        return url


def message_page(t, text, radius=8):
    return _doc(t, radius, '', '<p class="empty" style="margin-top:40px;text-align:center">%s</p>' % e(text), credit=False)
