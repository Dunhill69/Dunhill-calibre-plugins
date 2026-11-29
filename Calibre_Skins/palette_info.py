#!/usr/bin/env python
# -*- coding: utf-8 -*-

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

"""Which palette and light/dark mode calibre has applied right now.

calibre keeps a custom palette under the name '__current__' with no
record of where it came from, so the name is found by comparing its colours
with the palettes the user keeps: calibre's own named palettes, palette
files kept by palette plugins (such as Palette Switcher) and palettes
imported into Calibre Skins. Only reads: nothing is changed in calibre."""

import glob
import json
import os

try:
    load_translations()
except NameError:
    pass

MODES = (
    ('light', 'Light'),
    ('dark', 'Dark'),
    ('system', 'Same as the system'),
)

# Roles compared to decide that two palettes are the same one.
_KEY_ROLES = ('Window', 'WindowText', 'Base', 'Text', 'Button', 'Highlight',
              'HighlightedText', 'Link', 'AlternateBase', 'Accent')


def mode_label(mode):
    for k, label in MODES:
        if k == mode:
            return _(label)
    return mode


def _gprefs():
    from calibre.gui2 import gprefs
    return gprefs


def current_mode():
    """'light', 'dark' or 'system' (what calibre's selector says)."""
    try:
        m = _gprefs()['color_palette']
        return m if m in ('light', 'dark', 'system') else 'system'
    except Exception:
        return 'system'


def is_dark_now():
    """True when calibre is showing its dark palette at this moment."""
    try:
        from qt.core import QApplication
        app = QApplication.instance()
        pm = getattr(app, 'palette_manager', None)
        if pm is not None:
            return bool(pm.use_dark_palette)
    except Exception:
        pass
    try:
        from qt.core import QApplication, QPalette
        from calibre_plugins.calibre_skins.skins import luminance
        w = QApplication.instance().palette().color(QPalette.ColorRole.Window)
        return luminance(w.name()) < 0.2
    except Exception:
        return False


# ------------------------------------------------------------------ names

def _norm(d):
    out = {}
    if not isinstance(d, dict):
        return out
    for k in _KEY_ROLES:
        v = d.get(k)
        if isinstance(v, str) and v.strip():
            v = v.strip().lower()
            if len(v) == 9 and v.startswith('#'):
                v = '#' + v[3:]      # Qt's #aarrggbb -> #rrggbb
            out[k] = v
    return out


def _same(a, b):
    """Same palette when every role both define matches, and they share at
    least the window, text and base colours."""
    if not a or not b:
        return False
    common = set(a) & set(b)
    if not {'Window', 'Base'} <= common:
        return False
    return all(a[k] == b[k] for k in common)


def _plugin_palette_files():
    """Palettes kept in other plugins' settings files whose name mentions
    'palette' (Palette Switcher and similar). Returns [(name, dict)]."""
    out = []
    try:
        from calibre.utils.config import config_dir
        from calibre_plugins.calibre_skins.skins import find_palette_dicts
        pattern = os.path.join(config_dir, 'plugins', '*.json')
        for path in glob.glob(pattern):
            base = os.path.basename(path).lower()
            if 'palette' not in base or 'calibre_skins' in base:
                continue
            try:
                with open(path, 'rb') as f:
                    data = json.loads(f.read().decode('utf-8'))
            except Exception:
                continue
            for name, d in find_palette_dicts(data):
                out.append((name, d))
    except Exception:
        pass
    return out


def _palette_folder_files():
    """Palette files in calibre's configuration folder, where Palette
    Switcher keeps them (palettes/*.calibre-palette, subfolders included).
    The name is the file name. Returns [(name, dict)]."""
    out = []
    try:
        from calibre.utils.config import config_dir
        from calibre_plugins.calibre_skins.skins import find_palette_dicts
        root = os.path.join(config_dir, 'palettes')
        if not os.path.isdir(root):
            return out
        for dirpath, dirnames, filenames in os.walk(root):
            for fn in sorted(filenames):
                if not fn.lower().endswith(('.calibre-palette', '.json')):
                    continue
                try:
                    with open(os.path.join(dirpath, fn), 'rb') as f:
                        data = json.loads(f.read().decode('utf-8'))
                except Exception:
                    continue
                stem = fn.rsplit('.', 1)[0]
                for _path, d in find_palette_dicts(data):
                    out.append((stem, d))
    except Exception:
        pass
    return out


def _clean_name(name):
    """'palettes / Everforest / dark / palette' -> 'Everforest' (the mode is
    shown apart)."""
    skip = {'palette', 'palettes', 'colors', 'colours', 'dark', 'light',
            'use_custom', '__current__'}
    parts = [p.strip() for p in (name or '').split('/')]
    parts = [p for p in parts if p and p.lower() not in skip]
    return ' / '.join(parts) or name


def applied_palette():
    """Describe the palette calibre is using now.

    Returns dict(kind, name, mode, dark):
      kind 'default' - calibre's built-in light or dark palette
      kind 'named'   - a palette whose name could be found
      kind 'custom'  - a custom palette with no known name
    """
    dark = is_dark_now()
    side = 'dark' if dark else 'light'
    info = dict(kind='default', name='', mode=current_mode(), dark=dark)
    try:
        gp = _gprefs()
        pname = gp.get('%s_palette_name' % side) or ''
        pals = gp.get('%s_palettes' % side) or {}
    except Exception:
        return info
    if not pname:
        return info
    if pname != '__current__':
        # Something stored the palette under its own name.
        info.update(kind='named', name=pname)
        return info
    cur = _norm(pals.get('__current__'))
    info['kind'] = 'custom'
    if not cur:
        return info
    candidates = [(n, d) for n, d in pals.items() if n != '__current__']
    candidates += _palette_folder_files()
    candidates += _plugin_palette_files()
    try:
        from calibre_plugins.calibre_skins.config import prefs
        imp = prefs['imported_palettes'] or {}
        candidates += list(imp.items())
    except Exception:
        pass
    for name, d in candidates:
        if _same(cur, _norm(d)):
            info.update(kind='named', name=_clean_name(str(name)))
            return info
    return info


def describe(info=None):
    """One line for menus and labels, e.g. 'Everforest · dark mode'."""
    info = info or applied_palette()
    if info['kind'] == 'named':
        name = info['name']
    elif info['kind'] == 'custom':
        name = _('Custom (Look & feel)')
    else:
        name = _('calibre default')
    mode = _('dark mode') if info['dark'] else _('light mode')
    if info['mode'] == 'system':
        mode = _('%s, following the system') % mode
    return '%s  ·  %s' % (name, mode)


def short_name(info=None):
    """Short name of the applied palette for lists: 'everforest, light',
    'custom, dark' or 'default, light'."""
    info = info or applied_palette()
    if info['kind'] == 'named':
        name = info['name']
    elif info['kind'] == 'custom':
        name = _('custom')
    else:
        name = _('default')
    return '%s, %s' % (name, _('dark') if info['dark'] else _('light'))


def signature():
    """Identifies the palette calibre is showing, to notice when another
    palette is applied (Palette Switcher, Look & feel, light/dark mode)."""
    try:
        from qt.core import QApplication, QPalette
        pal = QApplication.instance().palette()
        R = QPalette.ColorRole
        return ' '.join(pal.color(getattr(R, r)).name() for r in
                        ('Window', 'Base', 'WindowText', 'Highlight', 'Button'))
    except Exception:
        return ''
