#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""The skin engine for Calibre Skins.

A *skin* is a small JSON-friendly dict with two halves:

* colours  -- one of the built-in "rooms", or "calibre" to keep whatever
              palette calibre (or Palette Switcher) has right now;
* shape    -- corner radius, padding, border width, scrollbar width and the
              style of buttons, tabs and the toolbar.

``SkinEngine.apply`` turns it into a QPalette (only for rooms) plus one
application-wide Qt stylesheet. Removing the skin puts back the original
stylesheet and palette, so calibre itself is never modified.
"""

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

import copy
import os

try:
    load_translations()
except NameError:
    pass


# ------------------------------------------------------------------ rooms

def _room(label, mode, window, base, subtle, text, muted, border,
          border_strong, accent, on_accent):
    return dict(label=label, mode=mode, window=window, base=base,
                subtle=subtle, text=text, muted=muted, border=border,
                border_strong=border_strong, accent=accent,
                on_accent=on_accent)


# Labels are wrapped later with _() so they translate at display time.
ROOMS = {
    'linen': _room('Linen', 'light', '#f3efe8', '#fbf9f5', '#e9e3d8',
                   '#2a2620', '#6e665a', '#dcd4c6', '#c3b8a5', '#2f7d6d', '#ffffff'),
    'porcelain': _room('Porcelain', 'light', '#eef1f6', '#fafbfd', '#e2e7ef',
                       '#1d2330', '#5d6678', '#d3d9e4', '#b5bfce', '#3c64d8', '#ffffff'),
    'meadow': _room('Meadow', 'light', '#eef2ea', '#f9fbf6', '#e1e8da',
                    '#1f2a1f', '#5d6b5b', '#d2dccb', '#b4c2ab', '#4f7f3a', '#ffffff'),
    'walnut': _room('Walnut', 'dark', '#1c1612', '#251d18', '#2f2620',
                    '#efe4d6', '#b5a48f', '#3a2e25', '#54443a', '#c99a5b', '#1d150d'),
    'briar': _room('Briar', 'dark', '#1b1213', '#24191a', '#2e2122',
                   '#f1e4e2', '#b89f9c', '#3a2a2b', '#553e3f', '#d0674f', '#1d0c08'),
    'inkwell': _room('Inkwell', 'dark', '#10151f', '#161d2a', '#1e2737',
                     '#e3e9f3', '#9aa8bd', '#263145', '#3a4862', '#5b9cf2', '#08121f'),
    'heather': _room('Heather', 'dark', '#17131d', '#201a29', '#2a2235',
                     '#ece6f4', '#a99dbb', '#322a40', '#4a3f5c', '#a77be8', '#170d26'),
    'slate': _room('Slate', 'dark', '#18191b', '#202225', '#292b2f',
                   '#e8e9eb', '#a3a6ab', '#303236', '#46494e', '#4fb3a9', '#0b1716'),
}

ROOM_ORDER = ['linen', 'porcelain', 'meadow', 'walnut', 'briar', 'inkwell',
              'heather', 'slate']

OS_ROOM_ORDER = []   # kept empty: the OS-inspired rooms were removed in 1.9


def room_label(key):
    if key == 'calibre':
        # Name the palette calibre has applied, so the menu says what you get.
        try:
            from calibre_plugins.calibre_skins.palette_info import short_name
            name = short_name()
        except Exception:
            name = ''
        if name:
            return _('Calibre\'s palette (%s)') % name
        return _('Calibre\'s current palette')
    r = ROOMS.get(key)
    return _(r['label']) if r else key


# ------------------------------------------------------------------ shapes

SHAPES = {
    'rounded': dict(label='Modern rounded', radius=8, pad_v=5, pad_h=14,
                    border=1, scrollbar=10, button_style='outline',
                    toolbar_style='card', tab_style='underline', input_style='flat', scroll_style='modern'),
    'soft': dict(label='Soft', radius=12, pad_v=6, pad_h=16, border=0,
                 scrollbar=10, button_style='filled', toolbar_style='card',
                 tab_style='pill', input_style='flat', scroll_style='modern'),
    'pill': dict(label='Pill', radius=16, pad_v=5, pad_h=18, border=1,
                 scrollbar=8, button_style='outline', toolbar_style='card',
                 tab_style='pill', input_style='flat', scroll_style='modern'),
    'flat': dict(label='Flat', radius=2, pad_v=5, pad_h=12, border=0,
                 scrollbar=8, button_style='flat', toolbar_style='tinted',
                 tab_style='underline', input_style='flat', scroll_style='modern'),
    'classic': dict(label='Classic relief', radius=4, pad_v=4, pad_h=12,
                    border=1, scrollbar=14, button_style='raised',
                    toolbar_style='card', tab_style='classic', input_style='flat',
                    scroll_style='modern'),
    'compact': dict(label='Compact', radius=5, pad_v=2, pad_h=8, border=1,
                    scrollbar=8, button_style='outline', toolbar_style='card',
                    tab_style='underline', input_style='flat', scroll_style='modern'),
    'glass': dict(label='Glass', radius=14, pad_v=6, pad_h=18, border=1,
                  scrollbar=10, button_style='glass', toolbar_style='glass',
                  tab_style='pill', input_style='flat', scroll_style='modern'),
}

SHAPE_ORDER = ['rounded', 'soft', 'pill', 'flat', 'classic', 'compact', 'glass']
SHAPE_KEYS = ('radius', 'pad_v', 'pad_h', 'border', 'scrollbar',
              'button_style', 'toolbar_style', 'tab_style', 'input_style',
              'scroll_style')

BUTTON_STYLES = [('outline', 'Outline'), ('filled', 'Filled'),
                 ('flat', 'Flat'), ('raised', 'Raised (relief)'),
                 ('bevel', 'Bevel (retro)'), ('glass', 'Glass')]
INPUT_STYLES = [('flat', 'Flat border'), ('sunken', 'Sunken (retro)')]
SCROLL_STYLES = [('modern', 'Slim and rounded'), ('classic', 'Classic with relief')]
TOOLBAR_STYLES = [('plain', 'Transparent'), ('card', 'Card with bottom line'),
                  ('tinted', 'Tinted'), ('glass', 'Glass')]
TAB_STYLES = [('underline', 'Underline'), ('pill', 'Pill'),
              ('classic', 'Classic tabs')]

LIMITS = dict(radius=(0, 20), pad_v=(0, 12), pad_h=(2, 28), border=(0, 3),
              scrollbar=(6, 20))


def shape_label(key):
    s = SHAPES.get(key)
    return _(s['label']) if s else _('Custom')


DEFAULT_SKIN = dict(
    name='Calibre colours, rounded',
    colors='calibre',         # 'calibre' (live palette), a room key, or 'custom'
    custom_colors={},         # colours carried by the skin when colors == 'custom'
    custom_name='',           # where they came from (palette name)
    window_bg='room',         # 'room' or 'grey' (grey windows, panels in the room colour)
    accent='',
    shape='rounded',
    extra_qss='',
    font='',                  # font families, comma separated; '' = calibre's font
    group='',                 # 'base' / 'os' for the built-in skins, '' otherwise
    title='',                 # display name for built-in skins that need one
    # Tag browser view
    tb_style='card',          # 'card' or 'calibre' (untouched)
    tb_icons=True,            # line icons for the categories
    tb_icon_set='line',       # 'line', 'duotone' or 'badge'
    tb_counts='inline',       # 'right' (calibre), 'inline' "Authors (463)", 'pill'
    tb_density='normal',      # 'compact', 'normal', 'comfortable'
    tb_selection='auto',      # 'auto' (glass with the Glass shape), 'glass', 'flat'
    bl_selection='auto',      # same, for the book list
    tb_accent_bar=True,       # accent bar on the left of the selected row
    tb_arrows=True,           # our own thin expand arrows
    tb_find_top=True,         # find box on top, always visible
    tb_title=True,            # "Tag browser" title in the card
    # Book details view
    bd_style='card',          # 'card' or 'calibre' (untouched)
    bd_text=True,             # modern style for the fields and comments
    bd_header=True,           # title and authors as a header above the fields
    bd_layout='list',         # 'list' (fields in a list) or 'cards' (Reading Nook-like)
    bd_tag_style='pill',      # 'pill', 'pill_solid', 'soft', 'solid', 'hashtag', 'dots', 'plain'
    bd_stars='gold',          # 'gold', 'accent', 'normal'
    bd_series_num='link',     # series number: 'link' (like the name), 'accent', 'text', 'muted'
    bd_comments_font='normal',  # 'normal', 'serif'
    bd_comments_size='normal',  # 'normal', 'large'
    bd_shadow='soft',         # 'off', 'soft', 'strong'
    bd_unjustify=True,        # synopsis aligned left instead of justified
    bd_align='auto',          # field names/values: 'auto', 'left', 'right', 'calibre'
    bd_custom_css='',         # the user's own CSS for the Book details text
    bd_css_name='',           # name of that CSS in the shared list ('' = none)
    # Book list
    bl_style='card',          # 'card' (make-up on) or 'calibre' (untouched)
    bl_soft_selection=True,   # accent tint instead of a solid block
    bl_hover=True,            # band over the whole hovered row
    bl_rounded=True,          # rounded corners on the book list box
    bl_round_rows=True,       # selection and hover as rounded bands in the book list
    dlg_round_lists=True,     # rounded box and selection for tables in dialogs
    bl_pill_size='normal',    # 'small', 'normal', 'large' (column title pills)
    bl_header_align='center', # 'left', 'center' (calibre's), 'right'
    bl_accent_bar=True,       # accent bar on the left of selected rows
    bl_header='pills',        # 'pills', 'clean' or 'calibre'
    bl_two_line=True,         # titles of two or more words on two lines
    # Cover browser
    cf_spotlight='soft',      # spotlight: 'soft', 'strong', 'off'
    cf_glow='off',            # floor light: 'off', 'accent', 'custom'
    cf_glow_color='#ffc864',  # colour of the light when cf_glow is 'custom'
    cf_glow_strength='medium',  # 'soft', 'medium', 'strong'
    cf_rounded=True,          # rounded corners on the black stage
    cf_mode='covers',         # 'covers' (calibre's cover browser) or 'spines' (shelf)
    cf_spine_titles=True,     # titles written along the spines
    cf_spine_heights=True,    # spines of slightly different heights
    cf_spine_round=False,     # rounded heads on the spines
    cf_spine_fill='cover',    # 'cover' (slice), 'cover_color' (its colour), 'plain' (colours)
    cf_shelf_bg='dark',       # 'dark', 'skin' or 'wood'
    cf_shelf_lines='one',     # 'one' long shelf or 'auto' (several shelves as height allows)
    cf_spine_width='normal',  # 'narrow', 'normal', 'wide', 'xwide'
    cf_spine_zoom='shelf',    # with several shelves, the opened cover: 'shelf' high or 'large'
    cf_spine_status='auto',   # status dot: '' none, 'auto' (Read column) or '#column'
    cf_spine_hover='cover',   # under the mouse: 'cover' (front), 'lift' or 'none'
    cf_spine_click='select',  # click on a spine: 'select' or 'open'
    **{k: v for k, v in SHAPES['rounded'].items() if k != 'label'}
)

TB_STYLES = [('card', 'Card'), ('calibre', "calibre's normal look")]
TB_BOOL_KEYS = ('tb_icons', 'tb_accent_bar', 'tb_arrows', 'tb_find_top', 'tb_title')
BD_BOOL_KEYS = ('bd_text', 'bd_header', 'bd_unjustify')
CF_BOOL_KEYS = ('cf_rounded', 'cf_spine_titles', 'cf_spine_heights', 'cf_spine_round')
BL_BOOL_KEYS = ('bl_soft_selection', 'bl_hover', 'bl_accent_bar', 'bl_two_line', 'bl_rounded',
                'bl_round_rows', 'dlg_round_lists')
# choice keys: key -> [(value, label)], first value is the default
VIEW_CHOICES = {
    'tb_counts': [('inline', 'Next to the name: "Authors (463)"'),
                  ('pill', 'In a pill on the right'),
                  ('right', "On the right, as in calibre")],
    'cf_spine_fill': [('cover', 'A slice of the cover'), ('cover_color', 'The colour of the cover'),
                      ('plain', 'Plain colours')],
    'cf_spine_hover': [('cover', 'Show the cover from the front'), ('lift', 'Lift the spine'),
                       ('none', 'Nothing')],
    'cf_spine_click': [('select', 'Select the book'), ('open', 'Open the book')],
    'cf_shelf_lines': [('one', 'One long shelf'), ('auto', 'Several shelves, as the height allows')],
    'cf_spine_width': [('normal', 'Normal'), ('narrow', 'Narrow'), ('wide', 'Wide'),
                       ('xwide', 'Very wide')],
    'cf_spine_zoom': [('shelf', 'As high as its shelf'),
                      ('large', 'Larger, over the shelf above')],
    'cf_shelf_bg': [('dark', 'Dark'), ('skin', 'Skin colours'), ('wood', 'Light wood')],
    'cf_mode': [('covers', "Covers (calibre's cover browser)"), ('spines', 'Shelf of spines')],
    'bd_align': [('auto', 'Automatic (the best for each layout)'), ('left', 'Everything left'),
                 ('right', 'Values on the right'), ('calibre', "Like calibre (names on the right)")],
    'bl_pill_size': [('small', 'Small'), ('normal', 'Normal'), ('large', 'Large')],
    'tb_selection': [('auto', 'Glass with the Glass shape, plain otherwise'), ('glass', 'Always glass'),
                     ('flat', 'Always plain')],
    'bl_selection': [('auto', 'Glass with the Glass shape, plain otherwise'), ('glass', 'Always glass'),
                     ('flat', 'Always plain')],
    'bl_header_align': [('center', "Centred (calibre's)"), ('left', 'Left'), ('right', 'Right')],
    'tb_icon_set': [('line', 'Thin line'), ('duotone', 'Duotone (soft fill)'),
                    ('badge', 'Colour badges')],
    'tb_density': [('normal', 'Normal'), ('compact', 'Compact'),
                   ('comfortable', 'Comfortable')],
    'bd_layout': [('list', 'List of fields'), ('cards', 'Card (title, then detail cards)'),
                  ('catalog', 'Catalog card (serif, ruled lines)'),
                  ('magazine', 'Magazine (accent bar, drop cap)'),
                  ('mosaic', 'Mosaic (data tiles, series band)'),
                  ('page', 'Page, like the Book page (moves the panel below the list)')],
    'bd_tag_style': [('pill', 'Rounded pills, soft'), ('pill_solid', 'Rounded pills in the accent colour'),
                     ('soft', 'Soft pills'), ('solid', 'Solid pills in the accent colour'),
                     ('hashtag', 'Hashtags: #Essay #History'),
                     ('dots', 'Separated by dots: Essay · History'),
                     ('plain', "Separated by commas, as in calibre")],
    'bd_stars': [('gold', 'Gold'), ('accent', 'Accent colour'), ('normal', 'Text colour')],
    'bd_series_num': [('link', 'Same colour as the series name'), ('accent', 'Accent colour'),
                      ('text', 'Text colour'), ('muted', 'Soft, like the field names')],
    'bd_comments_font': [('normal', "calibre's font"), ('serif', 'Serif (book-like)')],
    'bd_comments_size': [('normal', 'Normal'), ('large', 'Larger')],
    'bd_shadow': [('soft', 'Soft'), ('strong', 'Strong'), ('off', 'None')],
    'bl_header': [('pills', 'Titles in pills, sorted column in accent'),
                  ('clean', 'Clean: muted titles, no separators'),
                  ('calibre', "calibre's normal look")],
    'cf_spotlight': [('soft', 'Soft spotlight'), ('strong', 'Strong spotlight'),
                     ('off', 'No spotlight (as in calibre)')],
    'cf_glow': [('off', 'No light (as in calibre)'), ('accent', 'Accent colour'),
                ('custom', 'Colour of my choice')],
    'cf_glow_strength': [('medium', 'Medium'), ('soft', 'Soft'), ('strong', 'Strong')],
}


def make_skin(name, colors, shape, font='', group='base'):
    s = copy.deepcopy(DEFAULT_SKIN)
    s['name'], s['colors'], s['shape'] = name, colors, shape
    for k in SHAPE_KEYS:
        s[k] = SHAPES[shape][k]
    s['font'] = font
    s['group'] = group
    return s


# Ready-made combinations shown in the toolbar menu.
PRESET_SKINS = [
    # follow the palette calibre has applied (Palette Switcher, Look & feel)
    make_skin('Calibre colours, rounded', 'calibre', 'rounded', group='calibre'),
    make_skin('Calibre colours, soft', 'calibre', 'soft', group='calibre'),
    dict(make_skin('Calibre colours, grey windows', 'calibre', 'soft', group='calibre'),
         window_bg='grey'),
    dict(make_skin('Calibre colours, glass', 'calibre', 'glass', group='calibre'),
         window_bg='gradient'),
    # colour rooms: the skin brings its own colours
    make_skin('Walnut', 'walnut', 'rounded'),
    make_skin('Briar', 'briar', 'classic'),
    make_skin('Inkwell', 'inkwell', 'soft'),
    make_skin('Heather', 'heather', 'pill'),
    make_skin('Slate', 'slate', 'flat'),
    make_skin('Linen', 'linen', 'rounded'),
    make_skin('Porcelain', 'porcelain', 'compact'),
    make_skin('Meadow', 'meadow', 'soft'),
    dict(make_skin('Meadow grey', 'meadow', 'soft'), window_bg='grey'),
]


def preset_label(sk):
    """Name shown for a built-in skin: its own title, or 'Room · Shape'."""
    if sk.get('title'):
        return _(sk['title'])
    shape = shape_label(sk['shape'])
    if sk.get('window_bg') == 'grey':
        shape = _('%s, grey windows') % shape
    elif sk.get('window_bg') == 'gradient':
        shape = _('%s, gradient windows') % shape
    return '%s  ·  %s' % (room_label(sk['colors']), shape)


def normalize(skin):
    """Fill missing keys and clamp numbers, so old or imported skins work."""
    out = copy.deepcopy(DEFAULT_SKIN)
    if isinstance(skin, dict):
        for k in out:
            if k in skin:
                out[k] = skin[k]
    if out['colors'] == 'custom':
        cc = clean_custom_colors(out.get('custom_colors'))
        if cc is None:
            out['colors'] = 'calibre'
            out['custom_colors'] = {}
        else:
            out['custom_colors'] = cc
    elif out['colors'] not in ROOMS and out['colors'] != 'calibre':
        out['colors'] = 'calibre'
    if not isinstance(out.get('custom_name'), str):
        out['custom_name'] = ''
    if out.get('window_bg') not in ('room', 'grey', 'gradient'):
        out['window_bg'] = 'room'
    for k, (lo, hi) in LIMITS.items():
        try:
            out[k] = max(lo, min(hi, int(out[k])))
        except Exception:
            out[k] = DEFAULT_SKIN[k]
    if out['button_style'] not in dict(BUTTON_STYLES):
        out['button_style'] = 'outline'
    if out['toolbar_style'] not in dict(TOOLBAR_STYLES):
        out['toolbar_style'] = 'card'
    if out['tab_style'] not in dict(TAB_STYLES):
        out['tab_style'] = 'underline'
    if out['input_style'] not in dict(INPUT_STYLES):
        out['input_style'] = 'flat'
    if out['scroll_style'] not in dict(SCROLL_STYLES):
        out['scroll_style'] = 'modern'
    if not isinstance(out.get('font'), str):
        out['font'] = ''
    if out['accent'] and not _is_hex(out['accent']):
        out['accent'] = ''
    if not isinstance(out['extra_qss'], str):
        out['extra_qss'] = ''
    if not isinstance(out.get('bd_custom_css'), str):
        out['bd_custom_css'] = ''
    if not isinstance(out.get('bd_css_name'), str):
        out['bd_css_name'] = ''
    if not isinstance(out.get('cf_spine_status'), str):
        out['cf_spine_status'] = 'auto'
    if out['tb_style'] not in dict(TB_STYLES):
        out['tb_style'] = 'card'
    if out['bd_style'] not in dict(TB_STYLES):
        out['bd_style'] = 'card'
    # skins saved with 1.1-1.2 used booleans for these
    if isinstance(skin, dict):
        if 'tb_counts' not in skin and 'tb_inline_counts' in skin:
            out['tb_counts'] = 'inline' if skin['tb_inline_counts'] else 'right'
        if isinstance(skin.get('bd_shadow'), bool):
            out['bd_shadow'] = 'soft' if skin['bd_shadow'] else 'off'
        if 'bd_tag_style' not in skin and 'bd_tag_chips' in skin:
            out['bd_tag_style'] = 'soft' if skin['bd_tag_chips'] else 'plain'
        if 'cf_spotlight' not in skin and 'cf_effect' in skin:
            # 1.0-1.16 had a single "effect" choice
            eff = skin.get('cf_effect')
            out['cf_spotlight'] = 'off' if eff == 'none' else 'soft'
            out['cf_glow'] = 'accent' if eff == 'glow' else 'off'
        if 'bl_header' not in skin and 'bl_clean_header' in skin:
            out['bl_header'] = 'clean' if skin['bl_clean_header'] else 'calibre'
    for k, choices in VIEW_CHOICES.items():
        if out[k] not in dict(choices):
            out[k] = choices[0][0]
    if out['bl_style'] not in dict(TB_STYLES):
        out['bl_style'] = 'card'
    if not _is_hex(out.get('cf_glow_color') or ''):
        out['cf_glow_color'] = DEFAULT_SKIN['cf_glow_color']
    out.pop('cf_effect', None)
    for k in TB_BOOL_KEYS + BD_BOOL_KEYS + CF_BOOL_KEYS + BL_BOOL_KEYS:
        out[k] = bool(out[k])
    return out


def is_room(colors):
    """Colours owned by the skin (a room or a carried palette), as opposed
    to following calibre's live palette."""
    return colors in ROOMS or colors == 'custom'


TOKEN_KEYS = ('window', 'base', 'subtle', 'text', 'muted', 'border',
              'border_strong', 'accent', 'on_accent')


def clean_custom_colors(cc):
    if not isinstance(cc, dict):
        return None
    out = {}
    for k in TOKEN_KEYS:
        v = cc.get(k)
        if not _is_hex(v):
            return None
        out[k] = v.lower()
    if _is_hex(cc.get('backdrop')):
        out['backdrop'] = cc['backdrop'].lower()
    out['mode'] = 'dark' if luminance(out['window']) < 0.2 else 'light'
    return out


def tokens_from_palette_dict(d):
    """Turn a calibre palette dict ({'Window': '#...', 'Base': ...}) into the
    skin's colour tokens. Missing roles are derived from the others."""
    def col(*keys):
        for k in keys:
            v = d.get(k)
            if isinstance(v, str):
                v = v.strip()
                if _is_hex(v):
                    return v.lower()
                if len(v) == 9 and v.startswith('#') and _is_hex('#' + v[3:]):
                    return ('#' + v[3:]).lower()   # #AARRGGBB from Qt
        return None
    window = col('Window', 'Base')
    text = col('WindowText', 'Text')
    if window is None or text is None:
        return None
    base = col('Base') or window
    # as with the live palette: the palette's own accent, else its selection
    accent = col('Accent') or col('Highlight') or col('Link')
    if accent is None:
        accent = mix(window, text, 0.5)
    on_accent = col('HighlightedText') if accent == col('Highlight') else None
    if on_accent is None or contrast(on_accent, accent) < 3:
        on_accent = on_color(accent)
    t = dict(
        window=window, base=base,
        subtle=col('AlternateBase', 'Button') or mix(base, text, 0.07),
        text=text,
        muted=col('PlaceholderText') or mix(text, window, 0.35),
        border=mix(window, text, 0.14),
        border_strong=mix(window, text, 0.27),
        accent=accent,
        on_accent=on_accent,
    )
    return clean_custom_colors(t)


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def saturation(h):
    r, g, b = [x / 255.0 for x in _rgb(h)]
    mx, mn = max(r, g, b), min(r, g, b)
    if mx == mn:
        return 0.0
    light = (mx + mn) / 2
    return (mx - mn) / (2 - mx - mn) if light > 0.5 else (mx - mn) / (mx + mn)


def pick_accent(accent, highlight, link, window):
    """Choose the colour that gives a palette its character. Many palettes
    have no Accent and use a muted Highlight meant only as a selection
    background; in that case Link is the better accent.
    Returns (colour, came_from_highlight)."""
    if accent:
        return accent, False
    if highlight and contrast(highlight, window) >= 1.8 and saturation(highlight) >= 0.25:
        return highlight, True
    if link:
        return link, False
    return highlight, bool(highlight)


def user_palettes():
    """Palettes the user has: calibre's named light/dark palettes (where
    Preferences > Look & feel and palette plugins keep them) plus palette files
    imported into Calibre Skins. Returns [(id, label, tokens)]."""
    out = []
    try:
        from calibre.gui2 import gprefs
        for kind, key in (('light', 'light_palettes'), ('dark', 'dark_palettes')):
            pals = gprefs.get(key) or {}
            for name in sorted(pals, key=lambda x: x.lower()):
                t = tokens_from_palette_dict(pals[name] or {})
                if t is not None:
                    out.append(('calibre:%s:%s' % (kind, name), name, t))
    except Exception:
        pass
    try:
        from calibre_plugins.calibre_skins.config import prefs
        imp = prefs['imported_palettes'] or {}
        for name in sorted(imp, key=lambda x: x.lower()):
            t = clean_custom_colors(imp[name])
            if t is not None:
                out.append(('imported:%s' % name, name, t))
    except Exception:
        pass
    return out


_GENERIC_SEGMENTS = {'palette', 'palettes', 'colors', 'colours'}


def palette_part_label(path):
    """'dark / palette' -> 'dark'; empty when nothing meaningful is left."""
    parts = [p.strip() for p in (path or '').split('/')]
    parts = [p for p in parts if p and p.lower() not in _GENERIC_SEGMENTS]
    label = ' / '.join(parts)
    low = label.lower()
    if low == 'dark':
        return _('dark')
    if low == 'light':
        return _('light')
    return label


def find_palette_dicts(data, found=None, path=''):
    """Search any JSON structure for dicts that look like palettes (they
    have at least Window and WindowText/Text). Returns [(name, dict)]."""
    if found is None:
        found = []
    if isinstance(data, dict):
        keys = set(data)
        if 'Window' in keys and ('WindowText' in keys or 'Text' in keys):
            found.append((path, data))
        else:
            for k, v in data.items():
                find_palette_dicts(v, found, k if not path else path + ' / ' + str(k))
    elif isinstance(data, list):
        for i, v in enumerate(data):
            find_palette_dicts(v, found, '%s %d' % (path, i + 1) if path else str(i + 1))
    return found


# ------------------------------------------------------------------ colour math

def _is_hex(v):
    v = (v or '').strip()
    if not v.startswith('#') or len(v) != 7:
        return False
    try:
        int(v[1:], 16)
        return True
    except ValueError:
        return False


def _rgb(h):
    h = h.lstrip('#')
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _hex(r, g, b):
    return '#%02x%02x%02x' % tuple(max(0, min(255, int(round(x)))) for x in (r, g, b))


def mix(one, two, amount):
    """``amount`` of ``two`` blended into ``one``."""
    a, b = _rgb(one), _rgb(two)
    return _hex(*[x + (y - x) * amount for x, y in zip(a, b)])


def luminance(h):
    def ch(c):
        c /= 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = _rgb(h)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def on_color(h):
    """Readable text colour on top of ``h``."""
    return '#111111' if luminance(h) > 0.36 else '#ffffff'


def backdrop_color(t):
    """The grey used behind the panels when windows are 'grey': a little
    darker than the room for light rooms, a little lighter for dark ones, so
    the panels always stand out by about the same amount."""
    if t.get('backdrop'):
        return t['backdrop']
    if t['mode'] == 'dark':
        return mix(t['window'], '#808080', 0.20)
    return mix(mix(t['window'], '#8a8a8a', 0.22), '#808080', 0.05)


def _palette_defines_accent(dark):
    """True only if the palette the user chose sets its own Accent colour.
    calibre fills every colour a custom palette leaves out from its built-in
    palette, whose Accent is a green of its own; that green is not the
    user's choice, so then the palette's selection colour is the accent."""
    try:
        from calibre.gui2 import gprefs
        side = 'dark' if dark else 'light'
        name = gprefs.get('%s_palette_name' % side) or ''
        if not name:
            return False        # calibre's built-in palette: its selection colour
        pal = (gprefs.get('%s_palettes' % side) or {}).get(name) or {}
        v = pal.get('Accent')
        return isinstance(v, str) and bool(v.strip())
    except Exception:
        return False


def tokens_from_palette(pal):
    """Colour tokens from calibre's live palette (whatever Palette Switcher or
    Preferences > Look & feel > Adjust colours applied)."""
    from qt.core import QPalette
    R = QPalette.ColorRole

    def g(role):
        r = getattr(R, role, None)
        return pal.color(r).name() if r is not None else None
    window, base, text = g('Window'), g('Base'), g('WindowText')
    dark = luminance(window) < 0.2
    highlight = g('Highlight')
    # The palette the user chose decides: its Accent colour (Qt copies the
    # selection colour there when the palette has none), else its selection
    # colour. No automatic replacement; the user can still pick an own accent.
    acc = g('Accent') if _palette_defines_accent(dark) else None
    acc = acc or highlight
    on_accent = g('HighlightedText') if acc == highlight else None
    if on_accent is None or contrast(on_accent, acc) < 3:
        on_accent = on_color(acc)
    alt = g('AlternateBase')
    return dict(
        label='calibre', mode='dark' if dark else 'light',
        window=window, base=base,
        subtle=alt if alt and alt != base else mix(base, text, 0.07),
        text=text,
        muted=g('PlaceholderText') if g('PlaceholderText') not in (None, text) else mix(text, window, 0.35),
        border=mix(window, text, 0.14),
        border_strong=mix(window, text, 0.27),
        accent=acc,
        on_accent=on_accent,
        # calibre's own selection colour, kept for selected rows
        select=highlight or acc,
        # text inside views and documents (Book details, lists): a palette
        # may give it a colour of its own, apart from the window text
        doc_text=g('Text') or text,
        doc_link=g('Link'),
    )


def resolve_tokens(skin, current_palette=None):
    if skin['colors'] in ROOMS:
        t = dict(ROOMS[skin['colors']])
    elif skin['colors'] == 'custom' and skin.get('custom_colors'):
        t = dict(skin['custom_colors'])
        t['label'] = skin.get('custom_name') or 'custom'
    else:
        if current_palette is None:
            from qt.core import QApplication
            current_palette = QApplication.instance().palette()
        t = tokens_from_palette(current_palette)
    if skin.get('accent') and _is_hex(skin['accent']):
        t['accent'] = skin['accent']
        t['on_accent'] = on_color(skin['accent'])
    dark = t['mode'] == 'dark'
    t['faint'] = mix(t['text'], t['window'], 0.55)
    t['hover'] = mix(t['base'], t['accent'], 0.16 if dark else 0.10)
    t['pressed'] = mix(t['base'], t['accent'], 0.30 if dark else 0.22)
    t['accent_hover'] = mix(t['accent'], '#ffffff' if dark else '#000000', 0.12)
    t['accent_rgb'] = '%d,%d,%d' % _rgb(t['accent'])
    # selected rows: the palette's selection colour when the colours come
    # from calibre (it may differ from the accent), else the accent
    sel = t.get('select') if skin['colors'] == 'calibre' else None
    t['select'] = sel if sel and _is_hex(sel) else t['accent']
    t['select_rgb'] = '%d,%d,%d' % _rgb(t['select'])
    if not _is_hex(t.get('doc_text') or '') or skin['colors'] != 'calibre':
        t['doc_text'] = t['text']
    if not _is_hex(t.get('doc_link') or '') or skin['colors'] != 'calibre':
        t['doc_link'] = None
    t['raise_top'] = mix(t['base'], '#ffffff', 0.07 if dark else 0.6)
    t['raise_bottom'] = mix(t['subtle'], '#000000', 0.10 if dark else 0.04)
    t['edge_dark'] = mix(t['border_strong'], '#000000', 0.25)
    return t


def qpalette(t):
    from qt.core import QColor, QPalette
    R, G = QPalette.ColorRole, QPalette.ColorGroup
    pal = QPalette()
    C = QColor
    pal.setColor(R.Window, C(t['window']))
    pal.setColor(R.WindowText, C(t['text']))
    pal.setColor(R.Base, C(t['base']))
    pal.setColor(R.AlternateBase, C(mix(t['base'], t['subtle'], 0.6)))
    pal.setColor(R.Text, C(t['text']))
    pal.setColor(R.Button, C(t['subtle'] if t['mode'] == 'dark' else t['base']))
    pal.setColor(R.ButtonText, C(t['text']))
    pal.setColor(R.BrightText, C('#ffffff'))
    pal.setColor(R.ToolTipBase, C(t['base']))
    pal.setColor(R.ToolTipText, C(t['text']))
    pal.setColor(R.Highlight, C(t['accent']))
    pal.setColor(R.HighlightedText, C(t['on_accent']))
    pal.setColor(R.Link, C(t['accent_hover'] if t['mode'] == 'dark' else t['accent']))
    pal.setColor(R.LinkVisited, C(t['accent']))
    pal.setColor(R.PlaceholderText, C(t['faint']))
    pal.setColor(R.Light, C(t['raise_top']))
    pal.setColor(R.Midlight, C(t['subtle']))
    pal.setColor(R.Mid, C(t['border_strong']))
    pal.setColor(R.Dark, C(t['edge_dark']))
    pal.setColor(R.Shadow, C('#000000'))
    for role in (R.WindowText, R.Text, R.ButtonText):
        pal.setColor(G.Disabled, role, C(t['faint']))
    pal.setColor(G.Disabled, R.Highlight, C(t['border_strong']))
    return pal


# ------------------------------------------------------------------ glyphs

_GLYPHS = {
    'check': [(0.22, 0.53), (0.42, 0.72), (0.78, 0.31)],
    'dash': [(0.27, 0.5), (0.73, 0.5)],
    'down': [(0.26, 0.39), (0.5, 0.63), (0.74, 0.39)],
    'up': [(0.26, 0.61), (0.5, 0.37), (0.74, 0.61)],
    'right': [(0.39, 0.26), (0.63, 0.5), (0.39, 0.74)],
}


def _cache_dir():
    from calibre.utils.config import config_dir
    d = os.path.join(config_dir, 'plugins', 'calibre_skins_cache')
    os.makedirs(d, exist_ok=True)
    return d


def glyph(kind, color, size=12):
    """Draw a small glyph into a cached PNG (plus @2x) for ``image: url()``.

    Qt stylesheets lose the native arrows and check marks as soon as a
    control gets a border, so the skin brings its own, in its own colours.
    """
    try:
        from qt.core import QColor, QImage, QPainter, QPen, QPointF, Qt
        d = _cache_dir()
        stem = '%s_%s_%d' % (kind, color.lstrip('#'), size)
        path = os.path.join(d, stem + '.png')
        for scale, p in ((1, path), (2, os.path.join(d, stem + '@2x.png'))):
            if os.path.exists(p):
                continue
            px = size * scale
            img = QImage(px, px, QImage.Format.Format_ARGB32_Premultiplied)
            img.fill(Qt.GlobalColor.transparent)
            pa = QPainter(img)
            pa.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            col = QColor(color)
            if kind == 'vdots':
                # three dots, one above the other (toolbar overflow button)
                pa.setPen(Qt.PenStyle.NoPen)
                pa.setBrush(col)
                for fy in (0.24, 0.5, 0.76):
                    pa.drawEllipse(QPointF(px / 2.0, px * fy), px * 0.09, px * 0.09)
            elif kind == 'dot':
                pa.setPen(Qt.PenStyle.NoPen)
                pa.setBrush(col)
                pa.drawEllipse(QPointF(px / 2.0, px / 2.0), px * 0.23, px * 0.23)
            else:
                pen = QPen(col, max(1.4, px * 0.15))
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
                pa.setPen(pen)
                pts = [QPointF(x * px, y * px) for x, y in _GLYPHS[kind]]
                for a, b in zip(pts, pts[1:]):
                    pa.drawLine(a, b)
            pa.end()
            img.save(p, 'PNG')
        return path.replace('\\', '/')
    except Exception:
        return ''


def _tb_ext(t):
    """The button at the end of a toolbar too short for all its icons (the
    one that shows the rest). With the skin's padding Qt's own arrow was
    squeezed out of sight, so it gets no padding and its own three dots."""
    p = glyph('vdots', t['text'], 16)
    icon = ('qproperty-icon: url("%s");' % p) if p else ''
    return '''
QToolButton#qt_toolbar_ext_button {
    %s padding: 0px; margin: 0px; border: none; min-width: 14px;
    background: transparent; border-radius: %dpx;
}
QToolButton#qt_toolbar_ext_button:hover { background: %s; }
''' % (icon, 6, t.get('hover') or t.get('subtle', 'transparent'))


def _img(kind, color, size=12):
    p = glyph(kind, color, size)
    return ('image: url("%s");' % p) if p else ''


# ------------------------------------------------------------------ stylesheet

def build_qss(t, s):
    """Build the application stylesheet for tokens ``t`` and skin ``s``."""
    r = s['radius']
    b = s['border']
    v = dict(t)
    v.update(
        r=r,
        r_in=min(r, 10),
        r_menu=min(r, 10),
        r_item=max(0, min(r, 10) - 3),
        r_tab=min(r, 12),
        b=b,
        b_in=max(1, b),
        pv=s['pad_v'],
        ph=s['pad_h'],
        sb=s['scrollbar'],
        sb_r=max(0, min(r, s['scrollbar'] // 2 - 1)),
        img_check=_img('check', t['on_accent'], 12),
        img_dash=_img('dash', t['on_accent'], 12),
        img_dot=_img('dot', t['on_accent'], 12),
        img_menu_check=_img('check', t['text'], 12),
        img_down=_img('down', t['muted'], 12),
        img_up=_img('up', t['muted'], 12),
        img_down_small=_img('down', t['muted'], 10),
        img_up_small=_img('up', t['muted'], 10),
        img_right=_img('right', t['muted'], 12),
        img_tb_menu=_img('down', t['muted'], 10),
        tb_ext=_tb_ext(t),
        in_border=('2px inset %s' % t['subtle'] if s['input_style'] == 'sunken'
                   else '%dpx solid %s' % (max(1, b), t['border_strong'])),
        face=t['subtle'],
    )
    v.setdefault('doc_text', t['text'])
    v.update(glass_tokens(t))
    # scroll handles a little darker than the borders, so they are easy to find
    v['sb_handle'] = mix(t['border_strong'], t['muted'], 0.45)
    v['alt_base'] = mix(t['base'], t['subtle'], 0.6)
    parts = []
    if is_room(s['colors']):
        # Rooms paint through the stylesheet, never through QApplication's
        # palette: calibre's palette manager reverts any outside palette
        # change ("spontaneous palette change"), which caused a loop.
        parts.append(_ROOM_COLORS % v)
    parts += [_BASE % v, _BUTTONS[s['button_style']] % v,
              _TOOLBARS[s['toolbar_style']] % v, _TABS[s['tab_style']] % v]
    if s.get('window_bg') == 'grey':
        v['backdrop'] = backdrop_color(t)
        parts.append(_GREY_WINDOWS % v)
    elif s.get('window_bg') == 'gradient':
        v['grad_a'] = mix(t['window'], t['accent'], 0.20 if t['mode'] == 'light' else 0.16)
        v['grad_b'] = mix(t['window'], t['select'], 0.24 if t['mode'] == 'light' else 0.18)
        parts.append(_GRADIENT_WINDOWS % v)
    if s['button_style'] == 'glass':
        parts.append(_GLASS_CONTROLS % v)
    if s.get('dlg_round_lists', True):
        parts.append(_DIALOG_LISTS % v)
    if s['scroll_style'] == 'classic':
        parts.append(_CLASSIC_SCROLL % v)
    if s['input_style'] == 'sunken':
        v['img_check_dark'] = _img('check', t['text'], 12)
        v['img_dash_dark'] = _img('dash', t['text'], 12)
        v['img_dot_dark'] = _img('dot', t['text'], 12)
        parts.append(_SUNKEN_INDICATORS % v)
    family = resolve_font(s.get('font', ''))
    if family:
        parts.append(_FONT_RULE % family.replace('"', ''))
    extra = (s.get('extra_qss') or '').strip()
    if extra:
        parts.append('/* --- user QSS --- */\n' + extra)
    return MARK_BEGIN + '\n' + '\n'.join(parts) + '\n' + MARK_END


# Tables and trees inside dialogs (Get plugins, Preferences...): a rounded
# box with a little padding so the list stays inside the curve. The rounded
# selection is drawn by dialog_lists.py.
_DIALOG_LISTS = '''
QDialog QTableView, QDialog QTreeView {
    border: %(b_in)spx solid %(border_strong)s; border-radius: %(r_in)spx;
    padding: 3px;
}
'''


MARK_BEGIN = '/* >>> Calibre Skins >>> */'
MARK_END = '/* <<< Calibre Skins <<< */'


def strip_ours(qss):
    """Remove our block from a stylesheet, keeping whatever else is there."""
    qss = qss or ''
    while MARK_BEGIN in qss:
        a = qss.index(MARK_BEGIN)
        b = qss.find(MARK_END, a)
        b = len(qss) if b < 0 else b + len(MARK_END)
        qss = qss[:a] + qss[b:]
    return qss.strip()


_ROOM_COLORS = '''
/* room colours */
QMainWindow, QDialog, QDockWidget, QMessageBox, QStatusBar, QMenuBar {
    background-color: %(window)s; color: %(text)s;
}
QLabel, QCheckBox, QRadioButton, QGroupBox { color: %(text)s; }
QLabel { background: transparent; }
QAbstractItemView {
    background-color: %(base)s; alternate-background-color: %(alt_base)s;
    color: %(text)s;
    selection-background-color: %(accent)s; selection-color: %(on_accent)s;
}
QTableView, QTreeView { gridline-color: %(border)s; }
QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }
QTextBrowser { color: %(text)s; }
QTabWidget::pane { background: transparent; }
'''


_BASE = '''
QToolTip {
    background: %(base)s; color: %(text)s;
    border: 1px solid %(border_strong)s; border-radius: 4px; padding: 4px 7px;
}

/* menus */
QMenu {
    background: %(base)s; color: %(text)s;
    border: 1px solid %(border)s; border-radius: %(r_menu)spx; padding: 4px;
}
QMenu::item { padding: 5px 22px 5px 8px; border-radius: %(r_item)spx; margin: 1px 0; }
QMenu::item:selected { background: rgba(%(accent_rgb)s, 60); color: %(text)s; }
QMenu::item:disabled { color: %(faint)s; }
QMenu::icon { padding-left: 6px; }
QMenu::indicator { width: 14px; height: 14px; left: 4px; }
QMenu::indicator:checked { %(img_menu_check)s }
QMenu::indicator:unchecked { image: none; }
QMenu::separator { height: 1px; background: %(border)s; margin: 4px 8px; }
QMenu::right-arrow { %(img_right)s width: 10px; height: 10px; }
QMenuBar { background: transparent; }
QMenuBar::item { padding: 4px 10px; border-radius: %(r_item)spx; background: transparent; }
QMenuBar::item:selected { background: %(hover)s; }

/* scrollbars */
QScrollBar:vertical { background: transparent; width: %(sb)spx; margin: 0; }
QScrollBar:horizontal { background: transparent; height: %(sb)spx; margin: 0; }
QScrollBar::handle:vertical {
    background: %(sb_handle)s; min-height: 40px; border-radius: %(sb_r)spx; margin: 2px;
}
QScrollBar::handle:horizontal {
    background: %(sb_handle)s; min-width: 40px; border-radius: %(sb_r)spx; margin: 2px;
}
QScrollBar::handle:hover { background: %(faint)s; }
QScrollBar::handle:pressed { background: %(accent)s; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; border: none; background: none; }
QScrollBar::add-page, QScrollBar::sub-page { background: none; }

/* text inputs */
QLineEdit, QComboBox, QAbstractSpinBox, QTextEdit, QPlainTextEdit {
    background: %(base)s; color: %(text)s;
    border: %(in_border)s; border-radius: %(r_in)spx;
    padding: 3px 6px;
    selection-background-color: %(accent)s; selection-color: %(on_accent)s;
}
QLineEdit:hover, QComboBox:hover, QAbstractSpinBox:hover { border-color: %(faint)s; }
QLineEdit:focus, QComboBox:focus, QAbstractSpinBox:focus,
QTextEdit:focus, QPlainTextEdit:focus { border-color: %(accent)s; }
QLineEdit:disabled, QComboBox:disabled, QAbstractSpinBox:disabled {
    color: %(faint)s; background: %(subtle)s; border-color: %(border)s;
}
/* small lists inside dialogs: the formats box in Edit metadata and the like.
   Only QListWidget: combo-box and completer popups are QListViews, and the
   cover grid lives in the main window, so neither is touched. */
FormatList, QDialog QListWidget {
    background: %(base)s; color: %(text)s;
    border: %(b_in)spx solid %(border_strong)s; border-radius: %(r_in)spx;
    padding: 3px;
}
FormatList::item, QDialog QListWidget::item { border-radius: %(r_item)spx; padding: 2px; }
FormatList::item:hover, QDialog QListWidget::item:hover { background: %(hover)s; }
FormatList::item:selected, QDialog QListWidget::item:selected {
    background: rgba(%(accent_rgb)s, 70); color: %(text)s;
}
/* the book details panel and other read-only browsers stay frameless,
   in the palette's text colour (it can differ from the window text) */
QTextBrowser { border: none; padding: 0; background: transparent; color: %(doc_text)s; }
/* line edits living inside other controls must not draw a second frame */
QComboBox QLineEdit, QAbstractSpinBox QLineEdit {
    border: none; background: transparent; padding: 0; border-radius: 0;
}
/* cell editors in the book list and tag browser stay tight */
QAbstractItemView QLineEdit, QAbstractItemView QComboBox, QAbstractItemView QAbstractSpinBox {
    padding: 0 2px; border-radius: 0;
}
QComboBox::drop-down {
    subcontrol-origin: padding; subcontrol-position: center right;
    width: 20px; border: none; background: transparent;
}
QComboBox::down-arrow { %(img_down)s width: 10px; height: 10px; }
QComboBox QAbstractItemView {
    background: %(base)s; color: %(text)s; border: 1px solid %(border)s;
    selection-background-color: %(accent)s; selection-color: %(on_accent)s;
    outline: 0;
}
QAbstractSpinBox { padding-right: 18px; }
QAbstractSpinBox::up-button {
    subcontrol-origin: border; subcontrol-position: top right;
    width: 16px; border: none; background: transparent;
}
QAbstractSpinBox::down-button {
    subcontrol-origin: border; subcontrol-position: bottom right;
    width: 16px; border: none; background: transparent;
}
QAbstractSpinBox::up-button:hover, QAbstractSpinBox::down-button:hover { background: %(hover)s; }
QAbstractSpinBox::up-arrow { %(img_up_small)s width: 8px; height: 8px; }
QAbstractSpinBox::down-arrow { %(img_down_small)s width: 8px; height: 8px; }
QDateTimeEdit::drop-down {
    subcontrol-origin: padding; subcontrol-position: center right;
    width: 18px; border: none; background: transparent;
}
QDateTimeEdit::down-arrow { %(img_down)s width: 10px; height: 10px; }

/* check boxes and radio buttons */
QCheckBox, QRadioButton { spacing: 6px; }
QCheckBox::indicator, QRadioButton::indicator, QGroupBox::indicator {
    width: 14px; height: 14px;
    border: 1px solid %(border_strong)s; background: %(base)s;
}
QCheckBox::indicator, QGroupBox::indicator { border-radius: 4px; }
QRadioButton::indicator { border-radius: 8px; }
QCheckBox::indicator:hover, QRadioButton::indicator:hover { border-color: %(accent)s; }
QCheckBox::indicator:checked, QGroupBox::indicator:checked {
    background: %(accent)s; border-color: %(accent)s; %(img_check)s
}
QCheckBox::indicator:indeterminate {
    background: %(accent)s; border-color: %(accent)s; %(img_dash)s
}
QRadioButton::indicator:checked {
    background: %(accent)s; border-color: %(accent)s; %(img_dot)s
}
QCheckBox::indicator:disabled, QRadioButton::indicator:disabled {
    background: %(subtle)s; border-color: %(border)s;
}

/* column headers (book list) */
QHeaderView::section {
    background: %(base)s; color: %(muted)s;
    border: none; border-right: 1px solid %(border)s; border-bottom: 1px solid %(border)s;
    padding: 4px 6px;
}
QHeaderView::section:hover { background: %(hover)s; color: %(text)s; }
QHeaderView::up-arrow { %(img_up_small)s width: 9px; height: 9px; }
QHeaderView::down-arrow { %(img_down_small)s width: 9px; height: 9px; }

/* group boxes */
QGroupBox {
    border: 1px solid %(border)s; border-radius: %(r_in)spx;
    margin-top: 1.1em; padding-top: 6px;
}
QGroupBox::title {
    subcontrol-origin: margin; subcontrol-position: top left;
    left: 10px; padding: 0 4px; color: %(muted)s;
}

/* progress bars and sliders */
QProgressBar {
    background: %(subtle)s; color: %(text)s; text-align: center;
    border: 1px solid %(border)s; border-radius: %(r_in)spx; min-height: 12px;
}
QProgressBar::chunk { background: %(accent)s; border-radius: %(r_in)spx; }
/* the border adds to the size: 10 + 2 + 2 = a 14 px knob */
QSlider::groove:horizontal { height: 4px; background: %(border_strong)s; border-radius: 2px; }
QSlider::sub-page:horizontal { background: %(accent)s; border-radius: 2px; }
QSlider::handle:horizontal {
    width: 10px; height: 10px; margin: -5px 0; border-radius: 7px;
    background: %(base)s; border: 2px solid %(accent)s;
}
QSlider::groove:vertical { width: 4px; background: %(border_strong)s; border-radius: 2px; }
QSlider::add-page:vertical { background: %(accent)s; border-radius: 2px; }
QSlider::handle:vertical {
    width: 10px; height: 10px; margin: 0 -5px; border-radius: 7px;
    background: %(base)s; border: 2px solid %(accent)s;
}

/* splitters and status bar */
QSplitter::handle { background: transparent; }
QSplitter::handle:hover { background: rgba(%(accent_rgb)s, 45); }
QSplitter::handle:pressed { background: rgba(%(accent_rgb)s, 90); }
QStatusBar { border-top: 1px solid %(border)s; }
QStatusBar::item { border: none; }
'''

def glass_tokens(t):
    """Colours for the glass look, all taken from the skin's tokens (that is,
    from the user's palette): a translucent body lit from the top, a bright
    rim fading downwards and a glow at the foot, tinted with the accent."""
    light = t['mode'] == 'light'
    # solid version of the pane for the toolbar: when a crowded toolbar is
    # unfolded (the three dots) or dragged off, it floats over the window and
    # a translucent background would let what is behind show through
    solid = dict(gl_bar_t=mix(t['window'], '#ffffff', 0.45 if light else 0.07),
                 gl_bar_b=mix(t['window'], t['accent'], 0.07 if light else 0.10))
    acc = '%d,%d,%d' % _rgb(t['accent'])
    sel = '%d,%d,%d' % _rgb(t['select'])
    base = '%d,%d,%d' % _rgb(t['base'])
    edge = '%d,%d,%d' % _rgb(mix(t['border_strong'], t['accent'], 0.25))
    if light:
        return dict(
            gl_top='rgba(255,255,255,200)', gl_bot='rgba(%s,40)' % acc,
            gl_mid='rgba(%s,150)' % base, gl_glow='rgba(255,255,255,245)',
            gl_rim_t='rgba(255,255,255,250)', gl_rim_b='rgba(%s,200)' % edge,
            gl_hover='rgba(255,255,255,235)', gl_press='rgba(%s,70)' % acc,
            gl_pane_t='rgba(255,255,255,120)', gl_pane_b='rgba(%s,60)' % base,
            gl_in_t='rgba(%s,55)' % edge, gl_in_b='rgba(255,255,255,170)',
            gl_sel_t='rgba(%s,150)' % sel, gl_sel_b='rgba(%s,90)' % sel,
            **solid)
    return dict(
        gl_top='rgba(255,255,255,46)', gl_bot='rgba(%s,34)' % acc,
        gl_mid='rgba(255,255,255,16)', gl_glow='rgba(255,255,255,90)',
        gl_rim_t='rgba(255,255,255,120)', gl_rim_b='rgba(255,255,255,28)',
        gl_hover='rgba(255,255,255,70)', gl_press='rgba(%s,70)' % acc,
        gl_pane_t='rgba(255,255,255,22)', gl_pane_b='rgba(255,255,255,6)',
        gl_in_t='rgba(0,0,0,60)', gl_in_b='rgba(255,255,255,20)',
        gl_sel_t='rgba(%s,140)' % sel, gl_sel_b='rgba(%s,80)' % sel,
        **solid)


# A body lit from the top with a glow at the foot: a radial gradient whose
# centre sits just below the bottom edge.
_GLASS_BODY = ('qradialgradient(cx:0.5, cy:1.25, radius:1.05, fx:0.5, fy:1.02, '
               'stop:0 %(gl_glow)s, stop:0.30 %(gl_bot)s, stop:0.62 %(gl_mid)s, stop:1 %(gl_top)s)')
_GLASS_BODY_HOVER = ('qradialgradient(cx:0.5, cy:1.25, radius:1.05, fx:0.5, fy:1.02, '
                     'stop:0 %(gl_glow)s, stop:0.30 %(gl_bot)s, stop:0.62 %(gl_mid)s, stop:1 %(gl_hover)s)')
_GLASS_PRESSED = ('qlineargradient(x1:0, y1:0, x2:0, y2:1, '
                  'stop:0 %(gl_press)s, stop:1 %(gl_top)s)')
_GLASS_RIM = ('qlineargradient(x1:0, y1:0, x2:0, y2:1, '
              'stop:0 %(gl_rim_t)s, stop:1 %(gl_rim_b)s)')
_GLASS_PANE = ('qlineargradient(x1:0, y1:0, x2:0, y2:1, '
               'stop:0 %(gl_pane_t)s, stop:1 %(gl_pane_b)s)')
_GLASS_INSET = ('qlineargradient(x1:0, y1:0, x2:0, y2:1, '
                'stop:0 %(gl_in_t)s, stop:1 %(gl_in_b)s)')
_GLASS_SEL = ('qlineargradient(x1:0, y1:0, x2:0, y2:1, '
              'stop:0 %(gl_sel_t)s, stop:1 %(gl_sel_b)s)')

_GLASS_CONTROLS = ('''
/* ---- glass ---- */
QTabBar::tab:selected, QToolButton:checked {
    background: BODY; border: 1px solid; border-color: RIM;
}
QTabBar::tab:hover:!selected { background: PANE; }
QTabWidget::pane, QGroupBox {
    background: PANE; border: 1px solid; border-color: RIM;
}
QLineEdit, QComboBox, QAbstractSpinBox {
    background: INSET; border: 1px solid; border-color: RIM;
}
QLineEdit:focus, QComboBox:focus, QAbstractSpinBox:focus { border-color: %(accent)s; }
QComboBox QAbstractItemView { background: %(base)s; }
QCheckBox::indicator:unchecked, QRadioButton::indicator:unchecked {
    background: BODY; border: 1px solid; border-color: RIM;
}
QSlider::groove:horizontal, QSlider::groove:vertical {
    background: INSET; border: 1px solid; border-color: RIM;
}
QSlider::groove:horizontal { height: 8px; border-radius: 5px; }
QSlider::groove:vertical { width: 8px; border-radius: 5px; }
QSlider::sub-page:horizontal { background: SEL; border-radius: 5px; }
QSlider::add-page:vertical { background: SEL; border-radius: 5px; }
QSlider::handle:horizontal, QSlider::handle:vertical {
    background: BODY; border: 1px solid; border-color: RIM;
}
QSlider::handle:horizontal { width: 26px; height: 16px; margin: -5px 0; border-radius: 9px; }
QSlider::handle:vertical { width: 16px; height: 26px; margin: 0 -5px; border-radius: 9px; }
QSlider::handle:hover { background: BODY_HOVER; }
QProgressBar { background: INSET; border: 1px solid; border-color: RIM; }
QProgressBar::chunk { background: SEL; border-radius: %(r_in)spx; }
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {
    background: BODY; border: 1px solid; border-color: RIM;
}
QMenu { background: %(base)s; border: 1px solid; border-color: RIM; }
''').replace('BODY_HOVER', _GLASS_BODY_HOVER).replace('BODY', _GLASS_BODY).replace(
    'RIM', _GLASS_RIM).replace('PANE', _GLASS_PANE).replace('INSET', _GLASS_INSET).replace(
    'SEL', _GLASS_SEL)

_GRADIENT_WINDOWS = '''
/* windows with a soft gradient in the palette's colours, so glass shows */
QMainWindow, QDialog {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 %(grad_a)s, stop:1 %(grad_b)s);
}
QStatusBar { background: transparent; }
'''


_BTN_COMMON = '''
QPushButton { padding: %(pv)spx %(ph)spx; border-radius: %(r)spx; min-height: 1.2em; }
QPushButton:default, QPushButton[default="true"] {
    background: %(accent)s; color: %(on_accent)s; border: %(b)spx solid %(accent)s;
}
QPushButton:default:hover { background: %(accent_hover)s; border-color: %(accent_hover)s; }
QPushButton:disabled { color: %(faint)s; }
QPushButton::menu-indicator {
    %(img_down_small)s width: 10px; height: 10px;
    subcontrol-origin: padding; subcontrol-position: center right; right: 6px;
}
QPushButton:flat { background: transparent; border-color: transparent; }
QPushButton:flat:hover { background: %(hover)s; }
'''

_BUTTONS = {
    'outline': '''
QPushButton {
    background: %(base)s; color: %(text)s; border: %(b)spx solid %(border_strong)s;
}
QPushButton:hover { background: %(hover)s; border-color: %(accent)s; }
QPushButton:pressed, QPushButton:checked { background: %(pressed)s; }
QPushButton:focus { border-color: %(accent)s; }
''' + _BTN_COMMON,
    'filled': '''
QPushButton {
    background: %(subtle)s; color: %(text)s; border: %(b)spx solid %(subtle)s;
}
QPushButton:hover { background: %(hover)s; border-color: %(hover)s; }
QPushButton:pressed, QPushButton:checked { background: %(pressed)s; border-color: %(pressed)s; }
QPushButton:focus { border-color: %(accent)s; }
''' + _BTN_COMMON,
    'flat': '''
QPushButton {
    background: transparent; color: %(text)s; border: %(b)spx solid transparent;
}
QPushButton:hover { background: %(hover)s; }
QPushButton:pressed, QPushButton:checked { background: %(pressed)s; }
QPushButton:focus { border-color: %(accent)s; }
''' + _BTN_COMMON,
    'raised': '''
QPushButton {
    color: %(text)s;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 %(raise_top)s, stop:1 %(raise_bottom)s);
    border: %(b)spx solid %(border_strong)s; border-bottom-color: %(edge_dark)s;
}
QPushButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 %(raise_top)s, stop:1 %(hover)s);
    border-color: %(accent)s;
}
QPushButton:pressed, QPushButton:checked {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 %(raise_bottom)s, stop:1 %(raise_top)s);
}
QPushButton:focus { border-color: %(accent)s; }
''' + _BTN_COMMON,
}

_BUTTONS['glass'] = ('''
QPushButton {
    color: %(text)s; background: BODY;
    border: %(b_in)spx solid; border-color: RIM;
}
QPushButton:hover { background: BODY_HOVER; border-color: %(accent)s; }
QPushButton:pressed, QPushButton:checked { background: PRESSED; }
QPushButton:focus { border-color: %(accent)s; }
''' + _BTN_COMMON + '''
QPushButton:default, QPushButton[default="true"] {
    color: %(on_accent)s; border: %(b_in)spx solid; border-color: RIM;
    background: qradialgradient(cx:0.5, cy:1.25, radius:1.05, fx:0.5, fy:1.02,
                stop:0 %(gl_glow)s, stop:0.35 %(accent)s, stop:1 %(accent_hover)s);
}
''').replace('BODY_HOVER', _GLASS_BODY_HOVER).replace('BODY', _GLASS_BODY).replace(
    'RIM', _GLASS_RIM).replace('PRESSED', _GLASS_PRESSED)

_BUTTONS['bevel'] = '''
QPushButton {
    color: %(text)s; background: %(face)s;
    border: %(b)spx outset %(face)s; border-radius: 0;
}
QPushButton:hover { background: %(face)s; }
QPushButton:pressed, QPushButton:checked {
    border-style: inset; padding-top: %(pv)spx; padding-left: %(ph)spx;
}
QPushButton:focus { outline: 1px dotted %(text)s; }
''' + _BTN_COMMON + '''
QPushButton:default, QPushButton[default="true"] {
    color: %(text)s; background: %(face)s;
    border: %(b)spx outset %(face)s; font-weight: bold;
}
QPushButton:default:hover { background: %(face)s; border-color: %(face)s; }
'''

_GREY_WINDOWS = '''
/* grey windows: the panels keep the room colour and stand out */
QMainWindow, QDialog, QStatusBar { background-color: %(backdrop)s; }
QDialog QTabWidget::pane {
    background: %(base)s; border: 1px solid %(border)s; border-radius: %(r_in)spx;
}
QDialog QGroupBox { background: %(base)s; }
QDialog QScrollArea, QDialog QScrollArea > QWidget > QWidget { background: transparent; }
'''

_CLASSIC_SCROLL = '''
/* classic scrollbars: grey track, handle in relief */
QScrollBar:vertical, QScrollBar:horizontal { background: %(subtle)s; }
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {
    background: %(face)s; border: 2px outset %(face)s; border-radius: 0; margin: 0;
}
QScrollBar::handle:hover { background: %(face)s; }
QScrollBar::handle:pressed { background: %(face)s; border-style: inset; }
'''

_SUNKEN_INDICATORS = '''
/* retro check boxes and radio buttons: white, sunken, dark mark */
QCheckBox::indicator, QRadioButton::indicator, QGroupBox::indicator {
    background: %(base)s; border: 2px inset %(face)s;
}
QCheckBox::indicator { border-radius: 0; }
QCheckBox::indicator:checked, QGroupBox::indicator:checked {
    background: %(base)s; border: 2px inset %(face)s; %(img_check_dark)s
}
QCheckBox::indicator:indeterminate {
    background: %(base)s; border: 2px inset %(face)s; %(img_dash_dark)s
}
QRadioButton::indicator:checked {
    background: %(base)s; border: 2px inset %(face)s; %(img_dot_dark)s
}
'''

# Applied to controls and labels only: item views (book list, cover grid,
# Tag browser) keep calibre's own fonts and the rating star fonts.
_FONT_RULE = '''
QPushButton, QToolButton, QLabel, QLineEdit, QComboBox, QAbstractSpinBox,
QTabBar, QMenu, QMenuBar, QCheckBox, QRadioButton, QGroupBox, QHeaderView,
QStatusBar, QToolTip { font-family: "%s"; }
'''


def resolve_font(spec):
    """First installed family of a comma separated list, or ''."""
    names = [x.strip().strip('"\'') for x in (spec or '').split(',') if x.strip()]
    if not names:
        return ''
    try:
        from qt.core import QFontDatabase
        installed = {f.lower(): f for f in QFontDatabase.families()}
    except Exception:
        return ''
    for n in names:
        if n.lower() in installed:
            return installed[n.lower()]
    return ''


_TB_COMMON = '''
QToolBar { border: none; spacing: 2px; padding: 2px; }
QToolBar::separator { background: %(border)s; width: 1px; height: 1px; margin: 4px; }
QToolButton {
    background: transparent; color: %(text)s;
    border: 1px solid transparent; border-radius: %(r_in)spx; padding: 3px;
}
QToolButton:hover { background: %(hover)s; border-color: %(border)s; }
QToolButton:pressed, QToolButton:checked { background: %(pressed)s; }
QToolButton:focus { border-color: %(accent)s; }
QToolButton:disabled { color: %(faint)s; }
QToolButton[popupMode="1"] { padding-right: 14px; }
QToolButton::menu-button {
    border: none; width: 14px;
    border-top-right-radius: %(r_in)spx; border-bottom-right-radius: %(r_in)spx;
}
QToolButton::menu-button:hover { background: %(pressed)s; }
QToolButton::menu-arrow { %(img_tb_menu)s width: 9px; height: 9px; }
/* buttons whose whole face opens a menu (InstantPopup / DelayedPopup):
   keep the arrow centred on the right, next to the text, not dropped
   into the bottom-right corner */
QToolButton[popupMode="2"] { padding-right: 16px; }
QToolButton::menu-indicator {
    %(img_tb_menu)s width: 9px; height: 9px;
    subcontrol-origin: padding; subcontrol-position: center right; right: 4px;
}
%(tb_ext)s
'''

_TOOLBARS = {
    'plain': 'QToolBar { background: transparent; }' + _TB_COMMON,
    'card': ('QToolBar { background: %(base)s; border-bottom: 1px solid %(border)s; }'
             + _TB_COMMON),
    'tinted': 'QToolBar { background: %(subtle)s; }' + _TB_COMMON,
    'glass': ('QToolBar { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, '
              'stop:0 %(gl_bar_t)s, stop:1 %(gl_bar_b)s); border-bottom: 1px solid %(gl_rim_t)s; }'
              + _TB_COMMON + '''
QToolButton:hover { background: BODY; border: 1px solid; border-color: RIM; }
QToolButton:pressed, QToolButton:checked { background: PRESSED; border: 1px solid; border-color: RIM; }
QToolButton#qt_toolbar_ext_button:hover { border: none; }
''').replace('BODY', _GLASS_BODY).replace('RIM', _GLASS_RIM).replace(
        'PANE', _GLASS_PANE).replace('PRESSED', _GLASS_PRESSED),
}

_TABS = {
    'underline': '''
QTabWidget::pane { border: 1px solid %(border)s; border-radius: %(r_in)spx; top: -1px; }
QTabBar::tab {
    background: transparent; color: %(muted)s;
    border: none; border-bottom: 2px solid transparent;
    padding: 6px 12px; margin-right: 2px;
}
QTabBar::tab:hover { color: %(text)s; border-bottom-color: %(border_strong)s; }
QTabBar::tab:selected { color: %(text)s; border-bottom-color: %(accent)s; }
QTabBar::tab:disabled { color: %(faint)s; }
''',
    'pill': '''
QTabWidget::pane { border: 1px solid %(border)s; border-radius: %(r_in)spx; top: 4px; padding-top: 4px; }
QTabBar::tab {
    background: transparent; color: %(muted)s; border: none;
    border-radius: %(r_tab)spx; padding: 5px 14px; margin: 2px 2px 2px 0;
}
QTabBar::tab:hover { background: %(hover)s; color: %(text)s; }
QTabBar::tab:selected { background: rgba(%(accent_rgb)s, 55); color: %(text)s; }
QTabBar::tab:disabled { color: %(faint)s; }
''',
    'classic': '''
QTabWidget::pane { border: 1px solid %(border_strong)s; border-radius: %(r_in)spx; top: -1px; background: %(base)s; }
QTabBar::tab {
    background: %(subtle)s; color: %(muted)s;
    border: 1px solid %(border_strong)s; border-bottom: none;
    border-top-left-radius: %(r_in)spx; border-top-right-radius: %(r_in)spx;
    padding: 5px 12px; margin-right: -1px; margin-top: 3px;
}
QTabBar::tab:hover { color: %(text)s; background: %(hover)s; }
QTabBar::tab:selected { background: %(base)s; color: %(text)s; margin-top: 0; border-top: 2px solid %(accent)s; }
QTabBar::tab:disabled { color: %(faint)s; }
''',
}


# ------------------------------------------------------------------ engine

class SkinEngine(object):
    """Applies and removes skins on the running QApplication.

    Only the application *stylesheet* is touched, never the palette: calibre's
    palette manager reverts outside palette changes, so colour rooms are drawn
    by the stylesheet too. Our block is wrapped in markers, so whatever
    stylesheet calibre or other plugins set stays untouched around it.
    """

    def __init__(self):
        self.original_palette = None   # kept for the editor; never set by us
        self.skin = None
        self.tokens = None
        self.follow_palette = True
        self._timer = None
        self._watched = None
        self._filter = None
        self._reapplies = 0
        self.gui = None

    # -- public

    def apply(self, skin, follow_palette=True):
        from qt.core import QApplication
        app = QApplication.instance()
        if app is None:
            return
        skin = normalize(skin)
        self.follow_palette = follow_palette
        tokens = resolve_tokens(skin, app.palette())
        self.skin, self.tokens = skin, tokens
        self._set_sheet(build_qss(tokens, skin))
        self._ensure_timer()
        self._apply_views()

    def remove(self):
        from qt.core import QApplication
        app = QApplication.instance()
        self.skin = self.tokens = None
        self._remove_views()
        if app is not None:
            cur = app.styleSheet() or ''
            if MARK_BEGIN in cur:
                app.setStyleSheet(strip_ours(cur))

    @property
    def active(self):
        return self.skin is not None

    def generated_qss(self, skin):
        skin = normalize(skin)
        return build_qss(resolve_tokens(skin), skin)

    def host_is_dark(self):
        """Is calibre itself in dark mode?"""
        from qt.core import QApplication, QPalette
        pal = QApplication.instance().palette()
        return pal.color(QPalette.ColorRole.Window).lightness() < 128

    def watch(self, gui):
        """Remember calibre's main window and listen to calibre's own
        ``palette_changed`` signal: calibre rewrites the application
        stylesheet on every palette change, then emits it."""
        self.gui = gui
        if self._filter:
            return
        from qt.core import QApplication, Qt
        self._ensure_timer()
        sig = getattr(QApplication.instance(), 'palette_changed', None)
        if sig is not None:
            sig.connect(self._kick, type=Qt.ConnectionType.QueuedConnection)
            self._filter = True

    def _apply_views(self):
        if self.skin is None:
            return
        try:
            from calibre_plugins.calibre_skins import patches
            patches.apply(min(self.skin['radius'], 10))
        except Exception:
            import traceback
            traceback.print_exc()
        if self.gui is None:
            return
        try:
            self._apply_window_palette()
        except Exception:
            import traceback
            traceback.print_exc()
        try:
            from calibre_plugins.calibre_skins.tb_skin import tb_skin
            tb_skin.apply(self.gui, self.tokens, self.skin)
        except Exception:
            import traceback
            traceback.print_exc()
        try:
            from calibre_plugins.calibre_skins.bd_skin import bd_skin
            bd_skin.apply(self.gui, self.tokens, self.skin)
        except Exception:
            import traceback
            traceback.print_exc()
        try:
            from calibre_plugins.calibre_skins.cf_skin import cf_skin
            cf_skin.apply(self.gui, self.tokens, self.skin)
        except Exception:
            import traceback
            traceback.print_exc()
        try:
            from calibre_plugins.calibre_skins.bl_skin import bl_skin
            bl_skin.apply(self.gui, self.tokens, self.skin)
        except Exception:
            import traceback
            traceback.print_exc()
        try:
            from calibre_plugins.calibre_skins.scroll_jump import scroll_jump
            scroll_jump.apply(self.gui)
        except Exception:
            import traceback
            traceback.print_exc()
        try:
            from calibre_plugins.calibre_skins.dialog_lists import dialog_lists
            dialog_lists.apply(self.gui, self.tokens, bool(self.skin.get('dlg_round_lists', True)))
        except Exception:
            import traceback
            traceback.print_exc()

    def _remove_views(self):
        try:
            from calibre_plugins.calibre_skins import patches
            patches.remove()
        except Exception:
            import traceback
            traceback.print_exc()
        try:
            self._restore_window_palette()
        except Exception:
            import traceback
            traceback.print_exc()
        try:
            from calibre_plugins.calibre_skins.tb_skin import tb_skin
            tb_skin.remove()
        except Exception:
            import traceback
            traceback.print_exc()
        try:
            from calibre_plugins.calibre_skins.bd_skin import bd_skin
            bd_skin.remove()
        except Exception:
            import traceback
            traceback.print_exc()
        try:
            from calibre_plugins.calibre_skins.cf_skin import cf_skin
            cf_skin.remove()
        except Exception:
            import traceback
            traceback.print_exc()
        try:
            from calibre_plugins.calibre_skins.bl_skin import bl_skin
            bl_skin.remove()
        except Exception:
            import traceback
            traceback.print_exc()
        try:
            from calibre_plugins.calibre_skins.scroll_jump import scroll_jump
            scroll_jump.remove()
        except Exception:
            import traceback
            traceback.print_exc()
        try:
            from calibre_plugins.calibre_skins.dialog_lists import dialog_lists
            dialog_lists.remove()
        except Exception:
            import traceback
            traceback.print_exc()

    # -- window palette
    # calibre's palette manager reverts changes to the *application* palette
    # only. A palette set on the main window is left alone and is inherited by
    # everything inside it, including widgets calibre paints by hand with the
    # palette (the splitter handles between panels, the status bar...).

    def _apply_window_palette(self):
        gui = self.gui
        if not is_room(self.skin['colors']):
            self._restore_window_palette()
            return
        from qt.core import Qt
        if not getattr(self, '_win_pal_owned', False):
            self._win_pal_had_own = gui.testAttribute(Qt.WidgetAttribute.WA_SetPalette)
            from qt.core import QPalette
            self._win_pal_saved = QPalette(gui.palette())
        pal = qpalette(self.tokens)
        # links keep the colour of the palette the user chose in calibre:
        # calibre and other plugins may paint text with it (the synopsis in
        # the Book details, for example), and the accent would flatten it
        from qt.core import QApplication, QPalette
        app_pal = QApplication.instance().palette()
        for role in (QPalette.ColorRole.Link, QPalette.ColorRole.LinkVisited):
            pal.setColor(role, app_pal.color(role))
        gui.setPalette(pal)
        self._win_pal_owned = True

    def _restore_window_palette(self):
        if not getattr(self, '_win_pal_owned', False) or self.gui is None:
            return
        from qt.core import QPalette
        if getattr(self, '_win_pal_had_own', False):
            self.gui.setPalette(self._win_pal_saved)
        else:
            # an empty palette makes the window inherit the application's again
            self.gui.setPalette(QPalette())
        self._win_pal_owned = False

    # -- internals

    def _set_sheet(self, ours):
        from qt.core import QApplication
        app = QApplication.instance()
        base = strip_ours(app.styleSheet())
        app.setStyleSheet((base + '\n' + ours).strip() if base else ours)

    def _ensure_timer(self):
        if self._timer is not None:
            return
        from qt.core import QTimer
        self._timer = QTimer()
        self._timer.setSingleShot(True)
        self._timer.setInterval(400)
        self._timer.timeout.connect(self._check)
        # A second timer forgets the re-apply counter after a quiet period.
        self._calm = QTimer()
        self._calm.setSingleShot(True)
        self._calm.setInterval(5000)
        self._calm.timeout.connect(self._reset_counter)

    def _reset_counter(self):
        self._reapplies = 0

    def _kick(self):
        if self.active and self._timer is not None:
            self._timer.start()

    def _check(self):
        if not self.active:
            return
        from qt.core import QApplication
        app = QApplication.instance()
        sheet_lost = MARK_BEGIN not in (app.styleSheet() or '')
        rebuild = False
        if not is_room(self.skin['colors']) and self.follow_palette:
            new = resolve_tokens(self.skin, app.palette())
            if new != self.tokens:
                self.tokens = new
                rebuild = True
        if not (sheet_lost or rebuild):
            return
        # Safety net: never fight anybody in a loop.
        self._reapplies += 1
        self._calm.start()
        if self._reapplies > 5:
            print('Calibre Skins: stylesheet keeps being replaced, giving up for now')
            return
        self._set_sheet(build_qss(self.tokens, self.skin))
        if rebuild:
            self._apply_views()


engine = SkinEngine()
