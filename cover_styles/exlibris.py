#!/usr/bin/env python
# -*- coding: utf-8 -*-
# Hoja ex libris: una página nueva dentro del EPUB/KEPUB con la cinta y el sello.
# La portada del libro no se toca. Si la hoja ya existe, solo se cambia su imagen.

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

import os
import posixpath
import shutil

PAGE = 'exlibris_ccg.xhtml'
IMAGE = 'exlibris_ccg.png'
FORMATS = ('EPUB', 'KEPUB')

XHTML = '''<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">
<head>
<title>Ex libris</title>
<style type="text/css">
@page { margin: 0; }
html, body { margin: 0; padding: 0; height: 100%%; background: #ffffff; }
div.exlibris { height: 100%%; text-align: center; page-break-after: always; }
div.exlibris img { height: 100%%; max-width: 100%%; object-fit: contain; }
</style>
</head>
<body>
<div class="exlibris"><img src="%s" alt="Ex libris"/></div>
</body>
</html>
'''


def _names(container):
    base = posixpath.dirname(container.opf_name)
    join = (lambda n: posixpath.join(base, n)) if base else (lambda n: n)
    return join(PAGE), join(IMAGE)


def _insert_index(container, position):
    if position != 'after_cover':
        return 0
    spine = [name for name, linear in container.spine_names]
    if not spine:
        return 0
    try:
        from calibre.ebooks.oeb.polish.cover import find_cover_page
        cover = find_cover_page(container)
    except Exception:
        cover = None
    if cover and cover in spine:
        return spine.index(cover) + 1
    first = spine[0].lower()
    return 1 if ('cover' in first or 'titlepage' in first or 'portada' in first) else 0


def _edit(db, book_id, action):
    ''' Abre cada formato en una copia temporal, aplica `action(container)` y, si hubo
    cambios, lo vuelve a guardar en la biblioteca. Devuelve (formatos cambiados, errores). '''
    from calibre.ebooks.oeb.polish.container import get_container
    from calibre.ptempfile import TemporaryDirectory
    changed, errors = [], []
    for fmt in FORMATS:
        try:
            if not db.has_format(book_id, fmt):
                continue
            src = db.format_abspath(book_id, fmt)
            if not src:
                continue
            with TemporaryDirectory('_ccg') as tdir:
                path = os.path.join(tdir, 'book.' + ('epub' if fmt == 'EPUB' else 'kepub'))
                shutil.copyfile(src, path)
                container = get_container(path, tweak_mode=True)
                if action(container):
                    container.commit()
                    db.add_format(book_id, fmt, path, replace=True, run_hooks=False)
                    changed.append(fmt)
        except Exception as e:
            errors.append('%s: %s' % (fmt, e))
    return changed, errors


def add_exlibris(db, book_id, png_data, position='after_cover'):
    def action(c):
        page, image = _names(c)
        if c.has_name(page) and c.has_name(image):
            with c.open(image, 'wb') as f:
                f.write(png_data)
            return True
        for name in (page, image):
            if c.has_name(name):
                c.remove_item(name)
        c.add_file(image, png_data, media_type='image/png')
        xhtml = XHTML % c.name_to_href(image, page)
        c.add_file(page, xhtml.encode('utf-8'), media_type='application/xhtml+xml',
                   spine_index=_insert_index(c, position))
        return True
    return _edit(db, book_id, action)


def remove_exlibris(db, book_id):
    def action(c):
        page, image = _names(c)
        found = False
        for name in (page, image):
            if c.has_name(name):
                c.remove_item(name)
                found = True
        return found
    return _edit(db, book_id, action)
