#!/usr/bin/env python
# -*- coding: utf-8 -*-
# Importa ajustes exportados del complemento "Generate Cover" (de kiwidude) y los
# convierte en plantillas de este complemento. Es una conversión propia a partir de
# los datos del archivo JSON de ajustes; no reutiliza código de Generate Cover.

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

try:
    load_translations()
except NameError:
    pass

import io
import json
import os
import zipfile

from calibre_plugins.cover_styles import templates as T

IMAGE_EXTS = ('.png', '.jpg', '.jpeg', '.svg', '.webp', '.bmp', '.gif')

# Alto aproximado de cada campo, en "renglones", para repartir el espacio vertical
FIELD_LINES = {'Title': 2.3, 'Author': 1.5, 'Series': 1.3, 'Custom Text': 1.3}
FIELD_ZONE = {'Title': 'title', 'Author': 'author', 'Series': 'series', 'Custom Text': 'text'}
SPANISH_SERIES = {
    'Book {series_index} of {series}': _('Book {series_index} of {series}'),
    '{series} [{series_index}]': '{series} [{series_index}]',
}


# ----------------------------------------------------------------------- lectura

def _is_gc(data):
    return isinstance(data, dict) and isinstance(data.get('SavedSettings'), dict)


def _scan_zip(zf, found, images):
    for name in zf.namelist():
        if name.startswith('__MACOSX/') or name.endswith('/'):
            continue
        low = name.lower()
        base = os.path.basename(name)
        if low.endswith('.zip'):
            try:
                with zipfile.ZipFile(io.BytesIO(zf.read(name))) as inner:
                    _scan_zip(inner, found, images)
            except zipfile.BadZipFile:
                pass
        elif low.endswith('.json'):
            try:
                data = json.loads(zf.read(name).decode('utf-8-sig'))
            except Exception:
                continue
            if _is_gc(data):
                found.append(data)
        elif low.endswith(IMAGE_EXTS):
            images.setdefault(base.lower(), zf.read(name))


def read_presets(path):
    ''' Devuelve (lista de ajustes {nombre: dict}, {nombre de imagen en minúsculas: bytes}).
    Acepta un ZIP (también con ZIPs adentro) o un JSON suelto con las imágenes al lado. '''
    found, images = [], {}
    if path.lower().endswith('.zip'):
        with zipfile.ZipFile(path) as zf:
            _scan_zip(zf, found, images)
    else:
        with open(path, 'rb') as f:
            data = json.loads(f.read().decode('utf-8-sig'))
        if _is_gc(data):
            found.append(data)
        folder = os.path.dirname(path)
        for fn in os.listdir(folder):
            if fn.lower().endswith(IMAGE_EXTS):
                with open(os.path.join(folder, fn), 'rb') as f:
                    images.setdefault(fn.lower(), f.read())
    presets = []
    for data in found:
        for name, s in data['SavedSettings'].items():
            if isinstance(s, dict):
                presets.append((name, s))
    return presets, images


# ----------------------------------------------------------------- conversión

def _num(v, default=0):
    try:
        return float(v)
    except Exception:
        return float(default)


def convert(name, s):
    ''' Traduce un ajuste a nuestra plantilla. Devuelve (plantilla, nombre de la imagen o ''). '''
    size = s.get('size') or [1200, 1800]
    W, H = max(100.0, _num(size[0], 1200)), max(100.0, _num(size[1], 1800))
    m = s.get('margins') or {}
    top, bottom = _num(m.get('top'), 50), _num(m.get('bottom'), 50)
    left, right = _num(m.get('left'), 50), _num(m.get('right'), 50)
    gap, img_gap = _num(m.get('text'), 20), _num(m.get('image'), 10)
    colors = s.get('colors') or {}
    fonts = s.get('fonts') or {}
    text_color = colors.get('fill') or '#000000'

    tpl = T.new_template(name)
    tpl['size'] = [int(W), int(H)]
    tpl['bg'] = colors.get('background') or '#ffffff'
    tpl['fit'] = 'stretch'
    tpl['credit'] = _('Imported from a Generate Cover setting')
    for z in tpl['zones'].values():
        z['enabled'] = False

    image_name = (s.get('imageFile') or '').strip()
    image_is_bg = bool(s.get('backgroundImage'))
    tpl['image_as_bg'] = image_is_bg

    bw = _num((s.get('borders') or {}).get('coverBorder'), 0)
    if bw > 0:
        tpl['frame_width'] = bw / W
        tpl['frame_color'] = colors.get('border') or '#000000'

    # Campos a mostrar, en orden
    order = []
    for f in s.get('fieldOrder') or []:
        if f.get('display') and f.get('name') in ('Title', 'Author', 'Series', 'Custom Text', 'Image'):
            if f['name'] == 'Image' and image_is_bg:
                continue
            order.append(f['name'])
    font_key = {'Title': 'title', 'Author': 'author', 'Series': 'series', 'Custom Text': 'custom'}

    heights = {}
    for fld in order:
        if fld == 'Image':
            continue
        fsize = _num((fonts.get(font_key[fld]) or {}).get('size'), 40)
        lines = FIELD_LINES[fld]
        if fld == 'Custom Text':
            lines = max(1, (s.get('customText') or '').count('\n') + 1) * 1.25
        heights[fld] = fsize * lines
    avail = H - top - bottom
    gaps = sum(img_gap if 'Image' in (a, b) else gap for a, b in zip(order, order[1:]))
    text_h = sum(heights.values())
    img_h = 0.0
    if 'Image' in order:
        img_h = max(H * 0.1, avail - text_h - gaps)
    total = text_h + gaps + img_h
    k = min(1.0, avail / total) if total > 0 else 1.0

    y = top
    prev = None
    for fld in order:
        if prev is not None:
            y += (img_gap if 'Image' in (prev, fld) else gap) * k
        h = (img_h if fld == 'Image' else heights[fld]) * k
        rect = [left / W, y / H, max(0.05, (W - left - right) / W), max(0.01, h / H)]
        if fld == 'Image':
            z = tpl['zones']['cover']
            z.update({'enabled': True, 'rect': rect, 'shape': 'rect', 'tone': 'color', 'below': False,
                      'source': 'image' if image_name else 'cover'})
        else:
            fz = fonts.get(font_key[fld]) or {}
            z = tpl['zones'][FIELD_ZONE[fld]]
            z.update({
                'enabled': True, 'rect': rect,
                'size': round(_num(fz.get('size'), 40) / W * 100, 2),
                'font': fz.get('name') or '',
                'align': fz.get('align') if fz.get('align') in ('left', 'center', 'right') else 'center',
                'valign': 'center', 'color': text_color, 'bold': False, 'italic': False,
                'uppercase': False, 'spacing': 0,
            })
            if fld == 'Series':
                fmt = s.get('seriesText') or ''
                z['value'] = SPANISH_SERIES.get(fmt, fmt)
            elif fld == 'Custom Text':
                z['value'] = s.get('customText') or ''
        y += h
        prev = fld
    return tpl, image_name


def import_file(path, existing, rasterize):
    ''' Importa todos los ajustes del archivo. rasterize(datos, nombre, ancho, alto) -> (bytes, ext).
    Devuelve (ids creados, avisos). '''
    presets, images = read_presets(path)
    if not presets:
        raise ValueError(_('No Generate Cover settings were found in the file.'))
    created, notes = [], []
    existing = set(existing)
    for name, s in presets:
        tpl, img_name = convert(name, s)
        data = images.get(os.path.basename(img_name).lower()) if img_name else None
        ext = None
        if img_name and data is None:
            notes.append(_('“%s”: image %s not found (the template keeps only the background colour).')
                         % (name, img_name))
            if tpl['zones']['cover'].get('source') == 'image':
                tpl['zones']['cover']['source'] = 'cover'
        if data is not None:
            data, ext = rasterize(data, img_name, tpl['size'][0], tpl['size'][1])
            if data is None:
                notes.append(_('“%s”: could not read image %s.') % (name, img_name))
        tid = T.unique_id(name, existing)
        existing.add(tid)
        tpl['image'] = ''
        T.save(tid, tpl, data, ext)
        created.append(tid)
    return created, notes
