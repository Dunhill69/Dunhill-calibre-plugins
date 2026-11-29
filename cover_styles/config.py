#!/usr/bin/env python
# -*- coding: utf-8 -*-

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

try:
    load_translations()
except NameError:
    pass

import os

from calibre.constants import config_dir
from calibre.utils.config import JSONConfig

OLD_NAME, NEW_NAME = 'Classic Cover Generator', 'Cover Styles'


def _migrate_from_old_name():
    ''' El complemento se llamaba "Classic Cover Generator": la primera vez copia sus ajustes,
    plantillas y copias de portadas al nombre nuevo (sin borrar nada del viejo). '''
    import shutil
    base = os.path.join(config_dir, 'plugins')
    try:
        old_json, new_json = os.path.join(base, OLD_NAME + '.json'), os.path.join(base, NEW_NAME + '.json')
        if os.path.exists(old_json) and not os.path.exists(new_json):
            shutil.copyfile(old_json, new_json)
        for suffix in (' templates', ' backups'):
            old, new = os.path.join(base, OLD_NAME + suffix), os.path.join(base, NEW_NAME + suffix)
            if os.path.isdir(old) and not os.path.exists(new):
                shutil.copytree(old, new)
    except Exception:
        pass


_migrate_from_old_name()
prefs = JSONConfig('plugins/' + NEW_NAME)
prefs.defaults['style'] = 'clothbound'
prefs.defaults['options'] = {}
prefs.defaults['size'] = 'auto'
prefs.defaults['backup'] = True
prefs.defaults['vary'] = False
prefs.defaults['finish'] = {'hardcover': False, 'strength': 'normal', 'rtl': False, 'book3d': False,
                            'angle': 30, 'thickness': 20, 'spine': 'classic', 'background': 'grid',
                            'background_color': '#ffffff', 'shadow': True, 'rounded': False, 'radius': 4}
prefs.defaults['embed'] = False
prefs.defaults['inside'] = None            # 'none' | 'exlibris' | 'cover' (None: se toma de 'embed')
prefs.defaults['exlibris_pos'] = 'after_cover'
prefs.defaults['geometry'] = None

SIZES = [
    ('auto', _('Automatic (1200 × 1800, or the template size)')),
    ('1200x1800', _('1200 × 1800 (2:3, recommended)')),
    ('1600x2400', _('1600 × 2400 (2:3, high resolution)')),
    ('1072x1448', '1072 × 1448 (Kindle / Kobo)'),
    ('1264x1680', '1264 × 1680 (Kobo Libra / Clara)'),
    ('750x1100', _('750 × 1100 (like the paperback template)')),
]


def backup_dir(library_id):
    d = os.path.join(config_dir, 'plugins', 'Cover Styles backups', str(library_id))
    os.makedirs(d, exist_ok=True)
    return d
