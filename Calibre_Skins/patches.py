#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Small, reversible patches to calibre functions that hard-code a look.

calibre.gui2.widgets.stylesheet_for_lineedit() gives validated fields (Title
sort, Author sort, Ids, the search box, the tweak editor) a green/red border
with a fixed 3px radius, which overrides the skin's rounded corners. While a
skin is active we swap in an identical function that keeps calibre's
green/red meaning but uses the skin's radius. Removing the skin puts the
original function back.

Written against calibre 9.x (gui2/widgets.py, gui2/search_box.py).
"""

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

# modules that call or import the function by name
_TARGETS = ('calibre.gui2.widgets', 'calibre.gui2.search_box',
            'calibre.gui2.preferences.tweaks')

_original = None
_radius = 3


def _skinned_stylesheet_for_lineedit(ok, selector='QLineEdit'):
    if ok is None:
        return ''
    col = '#50c878' if ok else '#FF2400'
    return '%s { border: 2px solid %s; border-radius: %dpx }' % (selector, col, _radius)


def apply(radius):
    """Install the skinned function (or just update the radius)."""
    global _original, _radius
    import sys
    _radius = max(3, int(radius))
    try:
        import calibre.gui2.widgets as w
    except Exception:
        return
    if _original is None:
        fn = getattr(w, 'stylesheet_for_lineedit', None)
        if fn is None or fn is _skinned_stylesheet_for_lineedit:
            return
        _original = fn
    for name in _TARGETS:
        mod = sys.modules.get(name)
        if mod is not None and getattr(mod, 'stylesheet_for_lineedit', None) is _original:
            mod.stylesheet_for_lineedit = _skinned_stylesheet_for_lineedit


def remove():
    global _original
    import sys
    if _original is None:
        return
    for name in _TARGETS:
        mod = sys.modules.get(name)
        if mod is not None and getattr(mod, 'stylesheet_for_lineedit', None) is _skinned_stylesheet_for_lineedit:
            mod.stylesheet_for_lineedit = _original
    _original = None
