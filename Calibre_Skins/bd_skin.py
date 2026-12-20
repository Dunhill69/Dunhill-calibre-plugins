#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Re-styles calibre's Book details panel: card look, cover shadow and a
modern text style for the fields.

* The text is HTML rendered by Qt's rich text engine with calibre's
  templates/book_details.css set through ``setDefaultStyleSheet``. Our CSS is
  appended after it (between markers) and the current book is re-rendered.
  Only the CSS subset Qt rich text supports is used.
* The card is a widget stylesheet on calibre's BookDetails (a QSplitter).
* The cover shadow is a QGraphicsDropShadowEffect on the CoverView.

Everything is reversible and nothing is written to calibre's preferences.
Written against calibre 9.x (gui2/book_details.py).
"""

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

try:
    load_translations()
except NameError:
    pass

BD_MARK_BEGIN = '/* >>> Calibre Skins BD >>> */'
BD_MARK_END = '/* <<< Calibre Skins BD <<< */'
CARD_NAME = 'calibre_skins_bd_card'


def _strip(css):
    css = css or ''
    while BD_MARK_BEGIN in css:
        a = css.index(BD_MARK_BEGIN)
        b = css.find(BD_MARK_END, a)
        b = len(css) if b < 0 else b + len(BD_MARK_END)
        css = css[:a] + css[b:]
    return css.strip()


def _guard(base):
    """calibre's details CSS can be a user's own copy of book_details.css.
    If that copy has a rule left open (a missing "}") everything after it,
    our rules included, is swallowed by that rule. Close what is left open
    and add a throwaway rule that absorbs any leftover parse error, so our
    rules are read as written. The user's file is not changed."""
    import re
    clean = re.sub(r'/\*.*?\*/', '', base or '', flags=re.DOTALL)
    depth = 0
    for ch in clean:
        if ch == '{':
            depth += 1
        elif ch == '}' and depth > 0:
            depth -= 1
    return '}' * depth + '\ncs-guard { }\n'


def details_css(t, o=None):
    """Rich-text CSS for the header, the fields table and the comments."""
    from calibre_plugins.calibre_skins.skins import mix
    o = o or {}
    # links in the palette's own link colour when the colours come from
    # calibre (the user chose it); otherwise derived from the accent
    link = t.get('doc_link') or (t['accent'] if t['mode'] == 'light'
                                  else mix(t['accent'], '#ffffff', 0.25))
    v = dict(b=BD_MARK_BEGIN, e=BD_MARK_END, text=t.get('doc_text', t['text']), link=link,
             accent=t['accent'], on_accent=t['on_accent'],
             border=t['border'], muted=t['muted'],
             chip=mix(t['base'], t['accent'], 0.18 if t['mode'] == 'dark' else 0.12),
             card=mix(t['base'], t['window'], 0.55),
             sep=mix(mix(t['base'], t['window'], 0.55), t['text'], 0.08),
             fmt=mix(t['base'], '#3a9a5b', 0.18),
             fmt_text='#2e7d4a' if t['mode'] == 'light' else '#7fd39a')
    css = ["""
%(b)s
body { color: %(text)s; }
a { color: %(link)s; text-decoration: none; }
table.fields td {
    padding-top: 3px; padding-bottom: 3px;
    border-bottom: 1px solid %(border)s;
}
/* the series number ("I of") in the same colour as the series name, which
   calibre makes a link: one value, one colour (series columns too) */
tr.datatype_series td { color: %(link)s; font-weight: 600; }
table.fields td.title {
    white-space: nowrap; text-align: left;
    color: %(muted)s; font-style: normal; font-weight: 600;
    font-size: small; text-transform: uppercase;
    padding-right: 10px;
}
.series_name { font-style: normal; font-weight: 600; }
.comments-heading, .comments h3 {
    color: %(link)s; font-size: medium; font-weight: 600;
    text-transform: uppercase; margin-top: 12px;
}
.comments { line-height: 125%%; color: %(text)s; }
p.cs-title { font-size: x-large; font-weight: 700; color: %(text)s;
             margin-top: 0; margin-bottom: 2px; }
p.cs-authors { font-size: medium; color: %(muted)s; margin-top: 0; margin-bottom: 10px; }
a.cs-chip { background-color: %(chip)s; color: %(text)s; }
a.cs-chip-solid { background-color: %(accent)s; color: %(on_accent)s; font-weight: 600; }
a.cs-hashtag { color: %(link)s; font-weight: 600; }
span.cs-dot { color: %(muted)s; }
p.cs-rating { margin-top: 0; margin-bottom: 6px; }
p.cs-tags { margin-top: 0; margin-bottom: 10px; line-height: 160%%; }
table.cs-card {
    background-color: %(card)s; border: 1px solid %(border)s;
    border-collapse: collapse; margin-top: 10px; margin-bottom: 4px;
}
td.cs-card-title {
    font-weight: 700; color: %(text)s;
    padding: 8px 10px 4px 10px;
}
td.cs-k {
    white-space: nowrap;
    color: %(muted)s; padding: 5px 10px;
    border-bottom: 1px solid %(sep)s;
}
td.cs-v {
    text-align: right;
    font-weight: 600; color: %(text)s; padding: 5px 10px;
    border-bottom: 1px solid %(sep)s;
}
td.cs-fmts { padding: 4px 10px 10px 10px; line-height: 170%%; }
td.cs-syn { padding: 2px 12px 10px 12px; line-height: 140%%; }
td.cs-syn-title {
    font-weight: 700; color: %(link)s;
    padding: 8px 10px 4px 10px;
}
/* headings written inside the synopsis keep their own colour, like in calibre */
.comments h1, .comments h2, .comments h4, .comments h5, .comments h6 {
    color: %(link)s; font-weight: 700;
}
a.cs-fmt { background-color: %(fmt)s; color: %(fmt_text)s; font-weight: 600; }
""" % v]
    stars = o.get('stars', 'gold')
    if stars != 'normal':
        css.append('td.rating, span.rating { color: %s; }' % ('#e0a526' if stars == 'gold' else link))
    num = o.get('series_num', 'link')
    if num != 'link':
        # the number ("II of") in another colour of the palette; the field
        # name keeps its own colour
        col = {'accent': t['accent'], 'text': t.get('doc_text', t['text']),
               'muted': t['muted']}.get(num, link)
        css.append('tr.datatype_series td { color: %s; }\n'
                   'tr.datatype_series td.title { color: %s; }\n'
                   'tr.datatype_series a, .series_name { color: %s; }' % (col, t['muted'], link))
    if o.get('comments_font') == 'serif':
        css.append('.comments { font-family: "Georgia", "Noto Serif", "DejaVu Serif", serif; }')
    if o.get('comments_size') == 'large':
        css.append('.comments { font-size: large; }')
    css.append(_MODELS_CSS % dict(
        text=t.get('doc_text', t['text']), muted=t['muted'], link=link, accent=t['accent'],
        on_accent=t['on_accent'], window=t['window'],
        rule=mix(t['base'], t['text'], 0.20),
        rule2=mix(t['base'], t['text'], 0.12),
        tile=mix(t['base'], t['accent'], 0.09 if t['mode'] == 'light' else 0.16),
        box=mix(t['base'], t['text'], 0.05),
        band2=mix(t['accent'], '#000000', 0.18)))
    css.append(_align_css(o.get('align', 'auto')))
    custom = (o.get('custom_css') or '').strip()
    if custom:
        # the user's own rules go last, so they win
        css.append('/* custom CSS */\n' + custom.replace(BD_MARK_END, ''))
    css.append(BD_MARK_END)
    return '\n'.join(css)


# Catalog card, Magazine and Mosaic: only the CSS Qt rich text knows
# (tables, cell borders and backgrounds, fonts); no rounded corners.
_MODELS_CSS = """
/* catalog card */
p.cs-cat-series { font-size: x-small; letter-spacing: 2px; text-transform: uppercase;
    color: %(muted)s; margin: 0 0 2px 0; font-family: Georgia, "Noto Serif", serif; }
p.cs-cat-title { font-family: Georgia, "Noto Serif", "DejaVu Serif", serif; font-size: x-large;
    font-weight: 700; margin: 0; color: %(text)s; }
p.cs-cat-authors { font-family: Georgia, "Noto Serif", serif; font-style: italic;
    margin: 2px 0 6px 0; }
td.cs-cat-double { border-top: 3px double %(rule)s; font-size: 4px; }
td.cs-cat-k { font-variant: small-caps; color: %(muted)s; padding: 4px 6px 4px 2px;
    border-bottom: 1px dotted %(rule)s; font-family: Georgia, "Noto Serif", serif; }
td.cs-cat-v { padding: 4px 2px; border-bottom: 1px dotted %(rule)s;
    font-family: Georgia, "Noto Serif", serif; }
p.cs-cat-tags { color: %(muted)s; margin: 8px 0 6px 0; font-family: Georgia, "Noto Serif", serif; }
td.cs-cat-line { border-top: 1px solid %(rule)s; font-size: 4px; }
div.cs-cat-syn, div.cs-cat-syn p { font-family: Georgia, "Noto Serif", "DejaVu Serif", serif;
    font-style: italic; line-height: 150%%; text-indent: 18px; }

/* magazine */
td.cs-mag-bar { background-color: %(accent)s; }
td.cs-mag-head { padding-left: 10px; }
p.cs-mag-series { font-size: x-small; font-weight: 700; text-transform: uppercase;
    color: %(link)s; margin: 0; }
p.cs-mag-title { font-family: Georgia, "Noto Serif", "DejaVu Serif", serif; font-size: xx-large;
    font-weight: 700; margin: 0; color: %(text)s; }
p.cs-mag-authors { font-variant: small-caps; letter-spacing: 1px; margin: 2px 0 0 0; }
td.cs-mag-meta { color: %(muted)s; font-size: small; padding: 5px 0;
    border-top: 1px solid %(rule2)s; border-bottom: 1px solid %(rule2)s; }
div.cs-mag-syn, div.cs-mag-syn p { font-family: Georgia, "Noto Serif", "DejaVu Serif", serif;
    font-size: large; line-height: 150%%; }
p.cs-mag-tags { margin: 10px 0 6px 0; line-height: 170%%; }
td.cs-mag-k { color: %(muted)s; font-size: small; padding: 2px 8px 2px 0; }
td.cs-mag-v { font-size: small; padding: 2px 0; }

/* page (like the Book page window) */
p.cs-pg-series { font-size: small; font-weight: 700; color: %(link)s; margin: 0 0 2px 0; }
p.cs-pg-title { font-family: Georgia, "Noto Serif", "DejaVu Serif", serif; font-size: xx-large;
    font-weight: 700; margin: 0 0 6px 0; color: %(text)s; }
p.cs-pg-by { margin: 0 0 12px 0; }
span.cs-pg-sep { color: %(rule)s; }
p.cs-pg-syn-h { font-weight: 700; margin: 4px 0 4px 0; color: %(link)s; }
div.cs-pg-syn { line-height: 150%%; }
p.cs-pg-tags { margin: 12px 0 4px 0; line-height: 170%%; }

/* mosaic */
p.cs-mos-title { font-size: x-large; font-weight: 700; margin: 0; color: %(text)s; }
p.cs-mos-authors { margin: 2px 0 6px 0; }
td.cs-mos-band { background-color: %(accent)s; color: %(on_accent)s; font-weight: 700;
    font-size: small; padding: 4px 8px; }
td.cs-mos-band a { color: %(on_accent)s; }
td.cs-mos-tile { background-color: %(tile)s; padding: 6px 9px; }
span.cs-mos-k { font-size: x-small; letter-spacing: 1px; text-transform: uppercase; color: %(muted)s; }
span.cs-mos-v { font-size: medium; font-weight: 700; color: %(text)s; }
p.cs-mos-tags { margin: 4px 0 8px 0; line-height: 170%%; }
td.cs-mos-bar { background-color: %(accent)s; }
td.cs-mos-syn { background-color: %(box)s; padding: 8px 10px; line-height: 145%%; }
"""

def _align_css(mode):
    """Alignment of field names and values in every layout.
    auto: the best for each layout (names left; values right in the cards);
    left: everything left; right: names left, values right;
    calibre: names right next to their values, values left."""
    if mode == 'left':
        return """
table.fields td.title, td.cs-k, td.cs-cat-k, td.cs-mag-k { text-align: left; }
table.fields td.value, td.cs-v, td.cs-cat-v, td.cs-mag-v, td.cs-mos-tile { text-align: left; }"""
    if mode == 'right':
        return """
table.fields td.title, td.cs-k, td.cs-cat-k, td.cs-mag-k { text-align: left; }
table.fields td.value, td.cs-v, td.cs-cat-v, td.cs-mag-v, td.cs-mos-tile { text-align: right; }"""
    if mode == 'calibre':
        return """
table.fields td.title, td.cs-k, td.cs-cat-k, td.cs-mag-k { text-align: right; }
table.fields td.value, td.cs-v, td.cs-cat-v, td.cs-mag-v, td.cs-mos-tile { text-align: left; }"""
    return ''   # auto: each layout's own CSS


# Fields shown on the Magazine's one-line summary; the rest go below.
_MAG_META = ('publisher', 'pubdate', 'languages', 'formats')


_ROW = r'<tr id="%s" class="[^"]*">\s*<td class="title">.*?</td>\s*<td class="value">(.*?)</td>\s*</tr>'


def transform_html(html, o):
    """Rework calibre's rendered HTML: header block and tag chips."""
    import re
    if not html:
        return html
    if o.get('unjustify', True):
        # justified synopses open big gaps in a narrow panel: align them left
        html = re.sub(r'(?i)text-align\s*:\s*justify', 'text-align: left', html)
        html = re.sub(r'(?i)align\s*=\s*(["\']?)justify\1', 'align="left"', html)
    if o.get('layout') == 'cards':
        out = transform_cards(html, o.get('tag_style', 'soft'), o.get('pill'))
        if out is not None:
            return out
    if o.get('layout') == 'page':
        out = transform_page(html, o.get('tag_style', 'soft'), o.get('pill'))
        if out is not None:
            return out
    if o.get('layout') in ('catalog', 'magazine', 'mosaic'):
        out = transform_model(html, o['layout'], o.get('tag_style', 'soft'),
                              o.get('pill'), o.get('dropcap'))
        if out is not None:
            return out
    style = o.get('tag_style', 'plain')
    if style != 'plain':
        def chips(m):
            return m.group(1) + style_tags(m.group(2), style, o.get('pill')) + m.group(3)
        html = re.sub(r'(<tr id="tags" class="[^"]*">\s*<td class="title">.*?</td>\s*<td class="value">)(.*?)(</td>\s*</tr>)',
                      chips, html, count=1, flags=re.DOTALL)
    if o.get('header'):
        tm = re.search(_ROW % 'title', html, flags=re.DOTALL)
        if tm is not None:
            am = re.search(_ROW % 'authors', html, flags=re.DOTALL)
            head = '<p class="cs-title">%s</p>' % tm.group(1)
            if am is not None:
                head += '<p class="cs-authors">%s</p>' % am.group(1)
            # drop the rows (authors first: it comes after title in the text)
            if am is not None:
                html = html[:am.start()] + html[am.end():]
            tm = re.search(_ROW % 'title', html, flags=re.DOTALL)
            html = html[:tm.start()] + html[tm.end():]
            bm = re.search(r'<body[^>]*>', html)
            if bm is not None:
                html = html[:bm.end()] + head + html[bm.end():]
    return html


_ANY_ROW = (r'<tr id="([^"]+)" class="[^"]*">\s*<td class="title">(.*?)</td>\s*'
            r'<td class="([^"]*)"([^>]*)>(.*?)</td>\s*</tr>')


def _chips(val, cls):
    import re
    val = val.replace('</a>, <a', '</a> <a')
    return re.sub(r'<a (?![^>]*class=)([^>]*)>(.*?)</a>',
                  r'<a class="%s" \1>&nbsp;\2&nbsp;</a>' % cls, val, flags=re.DOTALL)


def style_tags(val, style, pill=None):
    """Restyle calibre's tag links ('<a>Essay</a>, <a>History</a>').
    ``pill`` draws a rounded image for a tag: (text, solid) -> (path, w, h)."""
    import re
    links = re.findall(r'<a (?![^>]*class=)[^>]*>.*?</a>', val, flags=re.DOTALL)
    if not links or style == 'plain':
        return val
    if style in ('pill', 'pill_solid'):
        if pill is None:
            style = 'soft' if style == 'pill' else 'solid'
        else:
            from html import unescape
            out = []
            for link in links:
                m = re.match(r'<a ([^>]*)>(.*?)</a>', link, flags=re.DOTALL)
                text = unescape(re.sub(r'<[^>]+>', '', m.group(2))).strip()
                try:
                    path, w, h = pill(text, style == 'pill_solid')
                except Exception:
                    path = None
                if not path:
                    out.append(link)
                    continue
                out.append('<a class="cs-pill" %s><img src="%s" width="%d" height="%d" '
                           'style="vertical-align: middle"></a>' % (
                               m.group(1), path, w, h))
            return '&nbsp; '.join(out)

    def relabel(link, cls, pre='', pad=True):
        def rep(m):
            text = m.group(2)
            if pad:
                text = '&nbsp;&nbsp;%s%s&nbsp;&nbsp;' % (pre, text)
            else:
                text = pre + text
            return '<a class="%s" %s>%s</a>' % (cls, m.group(1), text)
        return re.sub(r'<a ([^>]*)>(.*?)</a>', rep, link, count=1, flags=re.DOTALL)

    if style == 'soft':
        return '&nbsp; '.join(relabel(l, 'cs-chip') for l in links)
    if style == 'solid':
        return '&nbsp; '.join(relabel(l, 'cs-chip-solid') for l in links)
    if style == 'hashtag':
        return '&nbsp; '.join(relabel(l, 'cs-hashtag', '#', pad=False) for l in links)
    if style == 'dots':
        return ' <span class="cs-dot">&middot;</span> '.join(links)
    return val


def transform_cards(html, tag_style='soft', pill=None):
    """'Card' layout, in the spirit of Reading Nook's book page: header (title,
    authors, rating, tags as chips), then a 'Book details' card with the label
    on the left and the value on the right, and a 'Formats' card. Rows keep
    calibre's order, its field selection and every link. Returns None when the
    HTML does not look like calibre's, so the caller keeps the normal layout.
    Qt rich text has no rounded corners, so the cards are square."""
    import re
    tm = re.search(r'<table class="fields"[^>]*>(.*?)</table>', html, flags=re.DOTALL)
    if tm is None:
        return None
    rows = re.findall(_ANY_ROW, tm.group(1), flags=re.DOTALL)
    if not rows:
        return None
    by_id = {}
    order = []
    for rid, label, cls, attrs, value in rows:
        by_id[rid] = (label, cls, attrs, value)
        order.append(rid)

    head = []
    if 'title' in by_id:
        head.append('<p class="cs-title">%s</p>' % by_id['title'][3])
    if 'authors' in by_id:
        head.append('<p class="cs-authors">%s</p>' % by_id['authors'][3])
    if 'rating' in by_id:
        _l, _c, attrs, value = by_id['rating']
        style = re.search(r'style=(["\'])(.*?)\1', attrs or '')
        st = (' style="%s"' % style.group(2).replace('"', "'")) if style else ''
        head.append('<p class="cs-rating"><span%s>%s</span></p>' % (st, value))
    if 'tags' in by_id:
        head.append('<p class="cs-tags">%s</p>' % style_tags(by_id['tags'][3], tag_style, pill))

    skip = {'title', 'authors', 'rating', 'tags', 'formats'}
    detail_rows = []
    for rid in order:
        if rid in skip:
            continue
        label, cls, attrs, value = by_id[rid]
        if not re.sub(r'<[^>]+>|&nbsp;|\s', '', value):
            continue
        detail_rows.append(
            '<tr><td class="cs-k" width="1%%">%s</td><td class="cs-v">%s</td></tr>' % (
                re.sub(r'\s*:\s*$', '', label), value))
    cards = []
    if detail_rows:
        cards.append(
            '<table class="cs-card" width="100%%" cellspacing="0" cellpadding="0">'
            '<tr><td class="cs-card-title" colspan="2">%s</td></tr>%s</table>' % (
                _('Book details'), ''.join(detail_rows)))
    if 'formats' in by_id:
        cards.append(
            '<table class="cs-card" width="100%%" cellspacing="0" cellpadding="0">'
            '<tr><td class="cs-card-title">%s</td></tr>'
            '<tr><td class="cs-fmts">%s</td></tr></table>' % (
                _('Formats'), _chips(by_id['formats'][3], 'cs-fmt')))
    block = ''.join(head) + ''.join(cards)
    rest = _wrap_synopsis(html[tm.end():])
    return html[:tm.start()] + block + rest


def _take_comments(html):
    """Find calibre's Comments block. Returns (start, end, inner) where inner
    has no heading, or None."""
    import re
    m = re.search(r'<div id="comments" class="comments">', html)
    if m is None:
        return None
    depth, end = 0, None
    for t in re.finditer(r'<div\b[^>]*>|</div\s*>', html[m.start():]):
        if t.group().startswith('</'):
            depth -= 1
            if depth == 0:
                end = m.start() + t.end()
                break
        else:
            depth += 1
    if end is None:
        return None
    inner = html[m.end():end - len('</div>')]
    inner = re.sub(r'<h3 class="comments-heading">.*?</h3>', '', inner, count=1, flags=re.DOTALL)
    return m.start(), end, inner


def _add_dropcap(inner, dropcap):
    """Replace the first letter of the synopsis with a large initial drawn as
    an image (Qt rich text cannot float text, but it floats images)."""
    import re
    if dropcap is None:
        return inner
    m = re.search(r'(?:^|>)(\s*)([^\W\d_])', inner)
    if m is None:
        return inner
    try:
        url, w, h = dropcap(m.group(2))
    except Exception:
        return inner
    if not url:
        return inner
    img = '<img src="%s" width="%d" height="%d" align="left" style="float: left">' % (url, w, h)
    return inner[:m.start(2)] + img + inner[m.end(2):]


def transform_page(html, tag_style='soft', pill=None):
    """'Page' layout, like the Book page window: with the panel below the
    book list (calibre's horizontal Book details) it becomes two columns
    next to calibre's cover: series, title, author and stars, synopsis and
    tags in the middle; the 'Book details' and 'Formats' cards on the
    right. In a narrow, vertical panel it falls back to the card layout."""
    import re
    bm = re.search(r'<body class="([^"]*)"[^>]*>', html)
    if bm is None or 'horizontal' not in bm.group(1):
        return transform_cards(html, tag_style, pill)
    tm = re.search(r'<table class="fields"[^>]*>(.*?)</table>', html, flags=re.DOTALL)
    if tm is None:
        return None
    rows = re.findall(_ANY_ROW, tm.group(1), flags=re.DOTALL)
    if not rows:
        return None
    by_id, order = {}, []
    for rid, label, cls, attrs, value in rows:
        by_id[rid] = (re.sub(r'\s*:\s*$', '', label), cls, attrs, value)
        order.append(rid)
    com = _take_comments(html)
    synopsis = com[2] if com else ''
    end = html.rfind('</body>')
    if end < 0:
        end = len(html)

    mid = []
    if 'series' in by_id:
        mid.append('<p class="cs-pg-series">%s</p>' % by_id['series'][3])
    if 'title' in by_id:
        mid.append('<p class="cs-pg-title">%s</p>' % by_id['title'][3])
    by = by_id['authors'][3] if 'authors' in by_id else ''
    if 'rating' in by_id:
        _l, _c, attrs, value = by_id['rating']
        style = re.search(r'style=(["\'])(.*?)\1', attrs or '')
        st = (' style="%s"' % style.group(2).replace('"', "'")) if style else ''
        by += '&nbsp;&nbsp;<span class="cs-pg-sep">|</span>&nbsp;&nbsp;<span class="rating"%s>%s</span>' % (st, value)
    if by:
        mid.append('<p class="cs-pg-by">%s</p>' % by)
    if synopsis:
        mid.append('<p class="cs-pg-syn-h">%s</p><div class="cs-pg-syn comments">%s</div>' % (
            _('Synopsis'), synopsis))
    if 'tags' in by_id:
        mid.append('<p class="cs-pg-tags">%s</p>' % style_tags(by_id['tags'][3], tag_style, pill))

    skip = {'title', 'authors', 'rating', 'tags', 'formats'}
    detail_rows = []
    for rid in order:
        if rid in skip:
            continue
        label, cls, attrs, value = by_id[rid]
        if not re.sub(r'<[^>]+>|&nbsp;|\s', '', value):
            continue
        detail_rows.append('<tr><td class="cs-k" width="1%%">%s</td><td class="cs-v">%s</td></tr>' % (
            label, value))
    side = []
    if detail_rows:
        side.append('<table class="cs-card" width="100%%" cellspacing="0" cellpadding="0">'
                    '<tr><td class="cs-card-title" colspan="2">%s</td></tr>%s</table>' % (
                        _('Book details'), ''.join(detail_rows)))
    if 'formats' in by_id:
        side.append('<table class="cs-card" width="100%%" cellspacing="0" cellpadding="0">'
                    '<tr><td class="cs-card-title">%s</td></tr>'
                    '<tr><td class="cs-fmts">%s</td></tr></table>' % (
                        _('Formats'), _chips(by_id['formats'][3], 'cs-fmt')))
    page = ('<table width="100%%" cellspacing="0" cellpadding="0"><tr>'
            '<td valign="top" width="60%%" class="cs-pg-mid">%s</td>'
            '<td width="18">&nbsp;</td>'
            '<td valign="top" width="40%%">%s</td></tr></table>') % (''.join(mid), ''.join(side))
    return html[:bm.end()] + page + html[end:]


def transform_model(html, model, tag_style='soft', pill=None, dropcap=None):
    """'Catalog card', 'Magazine' and 'Mosaic' layouts. Like the card layout
    they keep calibre's fields, their order and every link; only the
    arrangement changes. Returns None when the HTML is not calibre's."""
    import re
    tm = re.search(r'<table class="fields"[^>]*>(.*?)</table>', html, flags=re.DOTALL)
    if tm is None:
        return None
    rows = re.findall(_ANY_ROW, tm.group(1), flags=re.DOTALL)
    if not rows:
        return None
    by_id, order = {}, []
    for rid, label, cls, attrs, value in rows:
        by_id[rid] = (re.sub(r'\s*:\s*$', '', label), cls, attrs, value)
        order.append(rid)

    def val(rid):
        return by_id[rid][3] if rid in by_id else ''

    def has_text(v):
        return bool(re.sub(r'<[^>]+>|&nbsp;|\s', '', v or ''))

    rating = ''
    if 'rating' in by_id:
        _l, _c, attrs, value = by_id['rating']
        style = re.search(r'style=(["\'])(.*?)\1', attrs or '')
        st = (' style="%s"' % style.group(2).replace('"', "'")) if style else ''
        rating = '<span class="rating"%s>%s</span>' % (st, value)
    if model == 'catalog':
        tags = style_tags(val('tags'), 'dots', pill) if 'tags' in by_id else ''
    else:
        tags = style_tags(val('tags'), tag_style, pill) if 'tags' in by_id else ''
    skip = {'title', 'authors', 'rating', 'tags', 'series'}
    fields = [(by_id[r][0], by_id[r][3], r) for r in order
              if r not in skip and has_text(by_id[r][3])]

    # synopsis: moved under the block in the vertical layout; restyled in
    # place when calibre shows it in its own column (wide layout)
    vertical = 'class="vertical"' in html[:html.find('>', html.find('<body')) + 1] if '<body' in html else True
    rest = html[tm.end():]
    com = _take_comments(rest)
    syn_inner = com[2] if com else ''
    if com and vertical:
        rest = rest[:com[0]] + rest[com[1]:]
    if model == 'magazine' and syn_inner:
        syn_inner = _add_dropcap(syn_inner, dropcap)

    out = []
    if model == 'catalog':
        if 'series' in by_id:
            out.append('<p class="cs-cat-series">%s</p>' % val('series'))
        out.append('<p class="cs-cat-title">%s</p>' % val('title'))
        if 'authors' in by_id:
            out.append('<p class="cs-cat-authors">%s</p>' % val('authors'))
        out.append('<table width="100%" cellspacing="0" cellpadding="0"><tr>'
                   '<td class="cs-cat-double">&nbsp;</td></tr></table>')
        rows_html = ''.join('<tr><td class="cs-cat-k" width="36%%">%s</td>'
                            '<td class="cs-cat-v">%s</td></tr>' % (k.lower(), v) for k, v, _r in fields)
        if rating:
            rows_html += '<tr><td class="cs-cat-k">%s</td><td class="cs-cat-v">%s</td></tr>' % (
                by_id['rating'][0].lower(), rating)
        out.append('<table width="100%%" cellspacing="0" cellpadding="0">%s</table>' % rows_html)
        if tags:
            out.append('<p class="cs-cat-tags">%s</p>' % tags)
        syn_box = ('<table width="100%%" cellspacing="0" cellpadding="0"><tr><td class="cs-cat-line">&nbsp;</td></tr></table>'
                   '<div class="cs-cat-syn comments">%s</div>') % syn_inner if syn_inner else ''
    elif model == 'magazine':
        head = []
        if 'series' in by_id:
            head.append('<p class="cs-mag-series">%s</p>' % val('series'))
        head.append('<p class="cs-mag-title">%s</p>' % val('title'))
        head.append('<p class="cs-mag-authors">%s%s</p>' % (
            val('authors'), ('&nbsp;&nbsp; ' + rating) if rating else ''))
        out.append('<table width="100%%" cellspacing="0" cellpadding="0"><tr>'
                   '<td class="cs-mag-bar" width="5">&nbsp;</td><td class="cs-mag-head">%s</td>'
                   '</tr></table>' % ''.join(head))
        meta = [v for k, v, r in fields if r in _MAG_META]
        more = [(k, v) for k, v, r in fields if r not in _MAG_META]
        if meta:
            out.append('<table width="100%%" cellspacing="0" cellpadding="0" style="margin-top: 10px; margin-bottom: 10px">'
                       '<tr><td class="cs-mag-meta">%s</td></tr></table>' % ' &middot; '.join(meta))
        syn_box = '<div class="cs-mag-syn comments">%s</div>' % syn_inner if syn_inner else ''
        tail = []
        if tags:
            tail.append('<p class="cs-mag-tags">%s</p>' % tags)
        if more:
            tail.append('<table cellspacing="0" cellpadding="0">%s</table>' % ''.join(
                '<tr><td class="cs-mag-k">%s</td><td class="cs-mag-v">%s</td></tr>' % (k, v)
                for k, v in more))
        syn_box = syn_box + ''.join(tail) if vertical else syn_box
        if not vertical:
            out.extend(tail)
    else:  # mosaic
        out.append('<p class="cs-mos-title">%s</p>' % val('title'))
        if 'authors' in by_id:
            out.append('<p class="cs-mos-authors">%s</p>' % val('authors'))
        if 'series' in by_id:
            out.append('<table width="100%%" cellspacing="0" cellpadding="0"><tr>'
                       '<td class="cs-mos-band">%s &middot; %s</td></tr></table>' % (
                           by_id['series'][0].upper(), val('series')))
        tiles = [(k, v) for k, v, _r in fields]
        if rating:
            tiles.append((by_id['rating'][0], rating))
        if tiles:
            trs = []
            for i in range(0, len(tiles), 2):
                pair = tiles[i:i + 2]
                tds = ''.join('<td class="cs-mos-tile" width="50%%"><span class="cs-mos-k">%s</span><br>'
                              '<span class="cs-mos-v">%s</span></td>' % (k, v) for k, v in pair)
                if len(pair) == 1:
                    tds += '<td width="50%"></td>'
                trs.append('<tr>%s</tr>' % tds)
            out.append('<table width="100%%" cellspacing="5" cellpadding="0">%s</table>' % ''.join(trs))
        if tags:
            out.append('<p class="cs-mos-tags">%s</p>' % tags)
        syn_box = ('<table width="100%%" cellspacing="0" cellpadding="0"><tr>'
                   '<td class="cs-mos-bar" width="4">&nbsp;</td><td class="cs-mos-syn">'
                   '<span class="cs-mos-k">%s</span><br><div class="comments">%s</div></td></tr></table>') % (
                       _('Synopsis'), syn_inner) if syn_inner else ''

    block = ''.join(out)
    if vertical:
        block += syn_box
    elif com:
        # wide layout: keep the synopsis in calibre's right column, restyled
        rest = rest[:com[0]] + syn_box + rest[com[1]:]
    return html[:tm.start()] + block + rest


def _wrap_synopsis(html):
    """Put calibre's Comments block (the synopsis) in a 'Synopsis' card like
    the others. Other long-text fields stay as they are. If the comments are
    shown in a separate panel they are not in this HTML and nothing changes."""
    import re
    m = re.search(r'<div id="comments" class="comments">', html)
    if m is None:
        return html
    # find the matching </div>, counting nested divs
    depth, pos, end = 0, m.start(), None
    for t in re.finditer(r'<div\b[^>]*>|</div\s*>', html[m.start():]):
        if t.group().startswith('</'):
            depth -= 1
            if depth == 0:
                end = m.start() + t.end()
                break
        else:
            depth += 1
    if end is None:
        return html
    inner = html[m.end():end - len('</div>')]
    inner = re.sub(r'<h3 class="comments-heading">.*?</h3>', '', inner, count=1, flags=re.DOTALL)
    card = ('<table class="cs-card" width="100%%" cellspacing="0" cellpadding="0">'
            '<tr><td class="cs-syn-title">%s</td></tr>'
            '<tr><td class="cs-syn"><div class="comments">%s</div></td></tr></table>') % (
                _('Synopsis'), inner)
    return html[:m.start()] + card + html[end:]


def draw_pill(text, solid, t, font):
    """Draw a rounded pill for a tag into a cached PNG (twice the size, shown
    at half: crisp on any screen). Returns (file url, width, height)."""
    import hashlib
    import os
    from qt.core import (QColor, QFont, QFontMetricsF, QImage, QPainter,
                         QRectF, Qt, QUrl)
    from calibre_plugins.calibre_skins.skins import _cache_dir, mix
    font = QFont(font)
    font.setBold(bool(solid))
    if solid:
        bg, fg = t['accent'], t['on_accent']
    else:
        bg = mix(t['base'], t['accent'], 0.18 if t['mode'] == 'dark' else 0.13)
        fg = t['text']
    fm = QFontMetricsF(font)
    w = int(fm.horizontalAdvance(text) + 22 + 0.5)
    h = int(fm.height() + 7 + 0.5)
    key = '|'.join((text, bg, fg, font.toString(), str(w), str(h)))
    name = 'pill_' + hashlib.sha1(key.encode('utf-8')).hexdigest()[:16] + '.png'
    path = os.path.join(_cache_dir(), name)
    if not os.path.exists(path):
        scale = 2
        img = QImage(w * scale, h * scale, QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(Qt.GlobalColor.transparent)
        p = QPainter(img)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        p.scale(scale, scale)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(bg))
        p.drawRoundedRect(QRectF(0.5, 0.5, w - 1, h - 1), (h - 1) / 2.0, (h - 1) / 2.0)
        p.setPen(QColor(fg))
        p.setFont(font)
        p.drawText(QRectF(0, 0, w, h), int(Qt.AlignmentFlag.AlignCenter), text)
        p.end()
        img.save(path, 'PNG')
    return QUrl.fromLocalFile(path).toString(), w, h


def draw_dropcap(letter, t, font):
    """Large serif initial in the accent colour, transparent background,
    drawn at twice the size for sharp screens. Returns (file url, w, h)."""
    import hashlib
    import os
    from qt.core import (QColor, QFont, QFontMetricsF, QImage, QPainter,
                         QRectF, Qt, QUrl)
    from calibre_plugins.calibre_skins.skins import _cache_dir
    base = QFont(font)
    size = (base.pointSizeF() if base.pointSizeF() > 0 else 10) * 3.6
    f = QFont('Georgia')
    f.setStyleHint(QFont.StyleHint.Serif)
    f.setBold(True)
    f.setPointSizeF(size)
    fm = QFontMetricsF(f)
    w = int(fm.horizontalAdvance(letter) + 8 + 0.5)
    h = int(fm.ascent() + 2 + 0.5)
    key = '|'.join((letter, t['accent'], f.toString(), str(w), str(h)))
    name = 'cap_' + hashlib.sha1(key.encode('utf-8')).hexdigest()[:16] + '.png'
    path = os.path.join(_cache_dir(), name)
    if not os.path.exists(path):
        scale = 2
        img = QImage(w * scale, h * scale, QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(Qt.GlobalColor.transparent)
        p = QPainter(img)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        p.scale(scale, scale)
        p.setFont(f)
        p.setPen(QColor(t['accent']))
        p.drawText(QRectF(0, 0, w - 6, h), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom), letter)
        p.end()
        img.save(path, 'PNG')
    return QUrl.fromLocalFile(path).toString(), w, h


def _custom_css(skin):
    """The skin's CSS; when it names a style of the shared list, the list's
    current text (so editing a style updates every skin that uses it)."""
    name = skin.get('bd_css_name') or ''
    if name:
        try:
            from calibre_plugins.calibre_skins.config import prefs
            lib = prefs['css_library'] or {}
            if name in lib:
                return lib[name]
        except Exception:
            pass
    return skin.get('bd_custom_css', '')


class BookDetailsSkin(object):

    def __init__(self):
        self.gui = None
        self.tokens = None
        self.opts = None
        self.applied = False
        self._connected = False
        self._saved_margins = None
        self._saved_object_name = None
        self._shadow = None
        self._css_applied = False

    def pill_image(self, text, solid):
        bd, bi, cv = self._parts()
        from qt.core import QFont
        font = QFont(bi.font()) if bi is not None else QFont()
        return draw_pill(text, solid, self.tokens, font)

    def dropcap_image(self, letter):
        bd, bi, cv = self._parts()
        from qt.core import QFont
        font = QFont(bi.font()) if bi is not None else QFont()
        return draw_dropcap(letter, self.tokens, font)

    def _parts(self):
        bd = getattr(self.gui, 'book_details', None)
        if bd is None:
            return None, None, None
        return bd, getattr(bd, 'book_info', None), getattr(bd, 'cover_view', None)

    # -- public

    def apply(self, gui, tokens, skin):
        self.gui, self.tokens = gui, tokens
        self.opts = dict(style=skin.get('bd_style', 'card'),
                         text=skin.get('bd_text', True),
                         header=skin.get('bd_header', True),
                         layout=skin.get('bd_layout', 'list'),
                         tag_style=skin.get('bd_tag_style', 'soft'),
                         stars=skin.get('bd_stars', 'gold'),
                         series_num=skin.get('bd_series_num', 'link'),
                         comments_font=skin.get('bd_comments_font', 'normal'),
                         comments_size=skin.get('bd_comments_size', 'normal'),
                         shadow=skin.get('bd_shadow', 'soft'),
                         custom_css=_custom_css(skin),
                         unjustify=skin.get('bd_unjustify', True),
                         align=skin.get('bd_align', 'auto'),
                         radius=min(int(skin.get('radius', 8)), 14))
        bd, bi, cv = self._parts()
        if bd is None:
            return
        if self.opts['style'] == 'calibre':
            self.remove()
            return
        self._sync_layout(bool(self.opts['text']) and self.opts['layout'] == 'page')
        self._connect_once(bi)
        self.applied = True   # before the steps: the re-render checks it
        for step in (self._apply_card, self._apply_text, self._apply_shadow):
            try:
                step(bd, bi, cv)
            except Exception:
                import traceback
                traceback.print_exc()

    def _sync_layout(self, page_on):
        """The 'Page' layout needs the Book details below the book list
        (calibre's narrow layout). When it is chosen, switch calibre to the
        narrow layout the same way calibre's own "Toggle layout" (Alt+Shift+L)
        does, and remember it; when another layout is chosen (or the skin is
        removed) switch back, but only if the plugin made the change. Acts only
        when the choice changes, so a layout set by hand later is respected."""
        gui = self.gui
        lc = getattr(gui, 'layout_container', None)
        if lc is None or not hasattr(lc, 'change_layout') or not hasattr(lc, 'is_wide'):
            return
        from calibre_plugins.calibre_skins.config import prefs
        active = prefs['page_layout_active']
        try:
            if page_on and not active:
                was_wide = bool(lc.is_wide)
                prefs['page_layout_was_wide'] = was_wide
                prefs['page_layout_active'] = True
                if was_wide:
                    lc.change_layout(gui, False)
            elif not page_on and active:
                prefs['page_layout_active'] = False
                if prefs['page_layout_was_wide'] and not lc.is_wide:
                    lc.change_layout(gui, True)
                prefs['page_layout_was_wide'] = False
        except Exception:
            import traceback
            traceback.print_exc()

    def remove(self):
        bd, bi, cv = self._parts()
        self._sync_layout(False)
        self.applied = False
        if bd is None:
            return
        for step in (self._remove_shadow, self._remove_text, self._remove_card):
            try:
                step(bd, bi, cv)
            except Exception:
                import traceback
                traceback.print_exc()

    # -- card

    def _apply_card(self, bd, bi, cv):
        t, r = self.tokens, self.opts['radius']
        if bd.objectName() != CARD_NAME:
            self._saved_object_name = bd.objectName()
            bd.setObjectName(CARD_NAME)
        sheet = '''
%(b)s
QSplitter#%(n)s {
    background: %(base)s; border: 1px solid %(border)s; border-radius: %(r)dpx;
}
QSplitter#%(n)s::handle { background: transparent; }
%(e)s''' % dict(b=BD_MARK_BEGIN, e=BD_MARK_END, n=CARD_NAME, base=t['base'],
                border=t['border'], r=r)
        bd.setStyleSheet(_strip(bd.styleSheet()) + '\n' + sheet)
        if self._saved_margins is None:
            m = bd.contentsMargins()
            self._saved_margins = (m.left(), m.top(), m.right(), m.bottom())
        bd.setContentsMargins(10, 10, 8, 8)

    def _remove_card(self, bd, bi, cv):
        bd.setStyleSheet(_strip(bd.styleSheet()))
        if bd.objectName() == CARD_NAME:
            bd.setObjectName(self._saved_object_name or '')
        if self._saved_margins is not None:
            bd.setContentsMargins(*self._saved_margins)
            self._saved_margins = None

    # -- text (rich text CSS)

    def _apply_text(self, bd, bi, cv):
        if bi is None:
            return
        if not self.opts['text']:
            self._remove_text(bd, bi, cv)
            return
        self._set_css(bi, details_css(self.tokens, self.opts))
        self._css_applied = True

    def _remove_text(self, bd, bi, cv):
        if bi is None or not self._css_applied:
            return
        self._set_css(bi, None)
        self._css_applied = False

    def _set_css(self, bi, ours):
        doc = bi.document()
        base = _strip(doc.defaultStyleSheet())
        bi.setDefaultStyleSheet(base + ('\n' + _guard(base) + ours if ours else ''))
        self._rerender(bi)

    def _rerender(self, bi):
        last = getattr(bi, 'last_rendered_html', None)
        if last and last[0]:
            html = last[0]
            if self.applied or self._css_applied:
                html = transform_html(html, self._html_opts())
            bi.setHtml(html)

    def _html_opts(self):
        o = self.opts or {}
        on = self.applied and o.get('style') != 'calibre' and o.get('text')
        return dict(header=bool(on and o.get('header')),
                    pill=self.pill_image,
                    tag_style=o.get('tag_style', 'soft') if on else 'plain',
                    layout=o.get('layout', 'list') if on else 'list',
                    unjustify=bool(on and o.get('unjustify', True)),
                    dropcap=self.dropcap_image)

    def _connect_once(self, bi):
        """calibre resets the details CSS in refresh_css() (look & feel
        changes) and the colours change with the palette: put ours back."""
        if self._connected or bi is None:
            return
        orig = bi.refresh_css
        skin = self

        def refresh_css():
            orig()
            if skin.applied and skin.opts and skin.opts['text']:
                skin._set_css(bi, details_css(skin.tokens, skin.opts))
        bi.refresh_css = refresh_css

        orig_show = bi.show_data

        def show_data(mi):
            orig_show(mi)
            if skin.applied:
                ho = skin._html_opts()
                if ho['header'] or ho['tag_style'] != 'plain' or ho['layout'] != 'list' or ho['unjustify']:
                    last = getattr(bi, 'last_rendered_html', None)
                    if last and last[0]:
                        bi.setHtml(transform_html(last[0], ho))
        bi.show_data = show_data

        from qt.core import QApplication, Qt
        sig = getattr(QApplication.instance(), 'palette_changed', None)
        if sig is not None:
            sig.connect(self._on_palette_changed, type=Qt.ConnectionType.QueuedConnection)
        self._connected = True

    def _on_palette_changed(self, *args):
        if self.applied and self.opts and self.opts['text']:
            bd, bi, cv = self._parts()
            if bi is not None:
                self._set_css(bi, details_css(self.tokens, self.opts))

    # -- cover shadow

    def _apply_shadow(self, bd, bi, cv):
        if cv is None:
            return
        if self.opts['shadow'] in ('off', False, None):
            self._remove_shadow(bd, bi, cv)
            return
        from qt.core import QColor, QGraphicsDropShadowEffect
        if self._shadow is None or cv.graphicsEffect() is not self._shadow:
            if cv.graphicsEffect() is not None and cv.graphicsEffect() is not self._shadow:
                return  # someone else put an effect there: leave it alone
            self._shadow = QGraphicsDropShadowEffect(cv)
            cv.setGraphicsEffect(self._shadow)
        dark = self.tokens['mode'] == 'dark'
        strong = self.opts['shadow'] == 'strong'
        self._shadow.setBlurRadius(34 if strong else 22)
        self._shadow.setOffset(0, 9 if strong else 5)
        alpha = (200 if strong else 150) if dark else (140 if strong else 90)
        self._shadow.setColor(QColor(0, 0, 0, alpha))

    def _remove_shadow(self, bd, bi, cv):
        if cv is not None and self._shadow is not None and cv.graphicsEffect() is self._shadow:
            cv.setGraphicsEffect(None)
        self._shadow = None


bd_skin = BookDetailsSkin()
