#!/usr/bin/env python
# -*- coding: utf-8 -*-
# Plantillas del usuario: una carpeta por plantilla con template.json + imagen de fondo.

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

try:
    load_translations()
except NameError:
    pass

import copy
import json
import os
import re
import shutil
import zipfile

from calibre.constants import config_dir

ZONE_KEYS = ['title', 'author', 'series', 'text', 'cover']
ZONE_NAMES = {
    'title': _('Title'), 'author': _('Author'), 'series': _('Series'), 'text': _('Free text'),
    'cover': _('Image (current cover or template image)'),
}

DEFAULT_ZONES = {
    'title': {'enabled': True, 'rect': [0.12, 0.30, 0.76, 0.22], 'size': 9.0, 'bold': False,
              'italic': False, 'color': '#1f3b2c', 'align': 'center', 'valign': 'center',
              'uppercase': False, 'spacing': 0, 'shadow': False, 'font': ''},
    'author': {'enabled': True, 'rect': [0.12, 0.56, 0.76, 0.08], 'size': 4.2, 'bold': False,
               'italic': False, 'color': '#1f3b2c', 'align': 'center', 'valign': 'center',
               'uppercase': True, 'spacing': 14, 'shadow': False, 'font': ''},
    'series': {'enabled': True, 'rect': [0.12, 0.24, 0.76, 0.05], 'size': 3.0, 'bold': False,
               'italic': True, 'color': '#1f3b2c', 'align': 'center', 'valign': 'center',
               'uppercase': False, 'spacing': 0, 'shadow': False, 'font': '', 'value': ''},
    'text': {'enabled': False, 'rect': [0.12, 0.86, 0.76, 0.05], 'size': 2.8, 'bold': False,
             'italic': False, 'color': '#1f3b2c', 'align': 'center', 'valign': 'center',
             'uppercase': True, 'spacing': 18, 'shadow': False, 'font': '', 'value': _('CLASSICS')},
    'cover': {'enabled': False, 'rect': [0.25, 0.62, 0.5, 0.22], 'shape': 'oval', 'tone': 'sepia',
              'below': False, 'border': '', 'border_width': 0.6, 'source': 'cover'},
}


def new_template(name=_('New template')):
    return {
        'name': name,
        'image': '',
        'fit': 'crop',
        'bg': '#ffffff',
        'size': None,
        'image_as_bg': True,
        'frame_width': 0,
        'frame_color': '#000000',
        'credit': '',
        'zones': copy.deepcopy(DEFAULT_ZONES),
    }


def templates_dir():
    d = os.path.join(config_dir, 'plugins', 'Cover Styles templates')
    os.makedirs(d, exist_ok=True)
    return d


def slugify(name):
    s = re.sub(r'[^\w\-]+', '_', name.strip(), flags=re.UNICODE).strip('_')
    return s or 'plantilla'


def normalize(tpl):
    ''' Completa claves que falten (plantillas viejas o importadas). '''
    base = new_template(tpl.get('name') or _('Template'))
    base.update({k: v for k, v in tpl.items() if k != 'zones'})
    zones = tpl.get('zones') or {}
    for k in ZONE_KEYS:
        z = copy.deepcopy(DEFAULT_ZONES[k])
        z.update(zones.get(k) or {})
        base['zones'][k] = z
    return base


def load_all():
    ''' Devuelve {id: plantilla}; cada plantilla trae '_dir' y '_image_data'. '''
    res = {}
    root = templates_dir()
    for entry in sorted(os.listdir(root)):
        d = os.path.join(root, entry)
        jf = os.path.join(d, 'template.json')
        if not os.path.isfile(jf):
            continue
        try:
            with open(jf, 'rb') as f:
                tpl = normalize(json.loads(f.read().decode('utf-8')))
        except Exception:
            continue
        tpl['_dir'] = d
        tpl['_image_data'] = None
        if tpl.get('image'):
            ip = os.path.join(d, tpl['image'])
            if os.path.isfile(ip):
                with open(ip, 'rb') as f:
                    tpl['_image_data'] = f.read()
        res[entry] = tpl
    return res


def unique_id(name, existing):
    base = slugify(name)
    tid, n = base, 2
    while tid in existing or os.path.exists(os.path.join(templates_dir(), tid)):
        tid = '%s_%d' % (base, n)
        n += 1
    return tid


def save(tid, tpl, image_data=None, image_ext=None):
    d = os.path.join(templates_dir(), tid)
    os.makedirs(d, exist_ok=True)
    if image_data is not None:
        ext = (image_ext or 'png').lower().lstrip('.')
        for old in os.listdir(d):
            if old.startswith('background.'):
                os.remove(os.path.join(d, old))
        tpl['image'] = 'background.' + ext
        with open(os.path.join(d, tpl['image']), 'wb') as f:
            f.write(image_data)
    clean = {k: v for k, v in tpl.items() if not k.startswith('_')}
    with open(os.path.join(d, 'template.json'), 'wb') as f:
        f.write(json.dumps(clean, ensure_ascii=False, indent=2).encode('utf-8'))
    return d


def delete(tid):
    d = os.path.join(templates_dir(), tid)
    if os.path.isdir(d):
        shutil.rmtree(d)


def export_zip(tid, path):
    d = os.path.join(templates_dir(), tid)
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as zf:
        for fn in os.listdir(d):
            zf.write(os.path.join(d, fn), fn)


def is_own_template(path):
    ''' True si el archivo es un ZIP exportado por este complemento. '''
    if not path.lower().endswith('.zip'):
        return False
    try:
        with zipfile.ZipFile(path) as zf:
            return any(n.split('/')[-1] == 'template.json' for n in zf.namelist())
    except zipfile.BadZipFile:
        return False


def import_zip(path, existing):
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        jn = next((n for n in names if n.split('/')[-1] == 'template.json'), None)
        if jn is None:
            raise ValueError(_('The ZIP does not contain template.json'))
        prefix = jn[:-len('template.json')]
        tpl = normalize(json.loads(zf.read(jn).decode('utf-8')))
        img = None
        if tpl.get('image') and (prefix + tpl['image']) in names:
            img = zf.read(prefix + tpl['image'])
    tid = unique_id(tpl['name'], existing)
    ext = os.path.splitext(tpl.get('image') or 'x.png')[1] or '.png'
    tpl['image'] = ''
    save(tid, tpl, img, ext)
    return tid


def install_sample(get_resources):
    ''' Instala la plantilla de ejemplo la primera vez (si no hay ninguna). '''
    root = templates_dir()
    if any(os.path.isfile(os.path.join(root, e, 'template.json')) for e in os.listdir(root)):
        return
    try:
        data = get_resources(['images/sample_template.json', 'images/sample_frame.png'])
        tpl = normalize(json.loads(data['images/sample_template.json'].decode('utf-8')))
        tpl['name'] = _('Green and gold frame (sample)')
        tpl['zones']['text']['value'] = _('CLASSICS')
        tpl['image'] = ''
        save('marco_verde_y_oro', tpl, data['images/sample_frame.png'], 'png')
    except Exception:
        pass
