#!/usr/bin/env python
# -*- coding: utf-8 -*-
# Motor de dibujo de portadas. Todo se dibuja con QPainter y en medidas
# relativas al ancho/alto, así la vista previa y la portada final coinciden.

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

try:
    load_translations()
except NameError:
    pass

import math
import os
import random
import zlib

from qt.core import (
    Qt, QImage, QPainter, QColor, QFont, QFontMetricsF, QFontDatabase,
    QPainterPath, QLinearGradient, QRadialGradient, QBrush, QPen, QRectF,
    QPointF, QPolygonF, QBuffer, QByteArray, QIODevice)

# --------------------------------------------------------------------------
# Catálogo de estilos, paletas y estampados
# --------------------------------------------------------------------------

STYLES = [
    ('clothbound', _('Classic cloth')),
    ('trimband', _('Three bands (classic paperback)')),
    ('modern', _('Minimalist modern')),
    ('monarch', _('Monarchs')),
    ('collector', _('Golden collector')),
    ('band', _('Band over the artwork')),
    ('editorial', _('Publisher style with side strip')),
    ('stamp', _('Stamp over the cover')),
    ('framed', _('Framed artwork')),
    ('custom', _('My templates')),
]
STYLE_NAMES = dict(STYLES)

STYLE_HELP = {
    'clothbound': _('Cloth cover with a repeating metallic-foil pattern and the title on a label.'),
    'trimband': _('Coloured bands at the top and bottom with the title on the white band, like '
                  '1940s paperbacks.'),
    'modern': _('Solid colour, left-aligned sans-serif type and plenty of white space.'),
    'monarch': _('Cream background, a round medallion with the current cover in sepia and a '
                 'large serif title.'),
    'collector': _('Dark cover with a double gold frame, ornaments and the current cover engraved '
                   'in gold.'),
    'band': _('The current cover full-bleed, with the title and author on a translucent dark band.'),
    'editorial': _('The current cover full-bleed, with a vertical spine strip, a top band and the '
                   'author and title at the top left.'),
    'framed': _('Pale background, author and a thin rule at the top, a large italic title with an optional '
                'subtitle, the current cover framed in the lower half and the collection at the foot.'),
    'stamp': _("The original cover untouched, with your group's marks on top: a diagonal corner "
               'ribbon with text and a seal or your own logo (PNG). Click on the preview to move the '
               'seal on this book; right-click returns it to its position.'),
    'custom': _('Your own designs: a background image (PNG/JPG) with zones for the title, '
                'author, series, a free text and the current cover. Create or edit templates '
                'with the buttons.'),
}

FOILS = {
    'dorado': ['#6f5219', '#e9cf85', '#a47b2c', '#f7e6a8', '#8a6623'],
    'plata': ['#7c8289', '#eef1f4', '#9ea4ab', '#ffffff', '#757b82'],
    'cobre': ['#6e3618', '#e8a679', '#9d532a', '#f3c6a3', '#7f411d'],
    'bronce': ['#5a4320', '#c9a46a', '#7c5d2e', '#dfc08a', '#614824'],
}
FOIL_NAMES = [('dorado', _('Gold')), ('plata', _('Silver')), ('cobre', _('Copper')),
              ('bronce', _('Bronze')), ('color', _('Solid colour (chosen below)'))]

PATTERNS = [
    ('diamonds', _('Diamonds')), ('dots', _('Dots')), ('leaves', _('Leaves')),
    ('stars', _('Stars')), ('scales', _('Scales')), ('fans', _('Art deco fans')),
    ('flowers', _('Flowers')), ('waves', _('Waves')), ('crosses', _('Crosses')),
    ('lattice', _('Lattice')), ('none', _('No pattern')),
]
LABELS = [('rect', _('Rectangle')), ('oval', _('Oval')), ('band', _('Full band'))]
PATTERN_SIZES = [('small', _('Small')), ('medium', _('Medium')), ('large', _('Large'))]

# Paletas: nombre -> valores que se sobrescriben en las opciones del estilo
PRESETS = {
    'clothbound': [
        (_('Sage green and gold'), {'bg': '#6f8a6a', 'foil': 'dorado'}),
        (_('Terracotta and gold'), {'bg': '#a9532f', 'foil': 'dorado'}),
        (_('Petrol blue and gold'), {'bg': '#24525e', 'foil': 'dorado'}),
        (_('Burgundy and gold'), {'bg': '#6b1f2a', 'foil': 'dorado'}),
        (_('Mustard and black'), {'bg': '#c79a35', 'foil': 'color', 'fg': '#1d1a16'}),
        (_('Dusty pink and gold'), {'bg': '#c98b8b', 'foil': 'dorado'}),
        (_('Lavender and silver'), {'bg': '#7f739c', 'foil': 'plata'}),
        (_('Slate grey and copper'), {'bg': '#4b5258', 'foil': 'cobre'}),
        (_('Bottle green and gold'), {'bg': '#1f4a35', 'foil': 'dorado'}),
        (_('Sky blue and silver'), {'bg': '#7fa6bf', 'foil': 'plata'}),
        (_('Black and gold'), {'bg': '#1c1c1e', 'foil': 'dorado'}),
        (_('Coral and cream'), {'bg': '#dd7a62', 'foil': 'color', 'fg': '#f6ecd6'}),
    ],
    'trimband': [
        (_('Orange (fiction)'), {'bg': '#f07f22'}),
        (_('Green (crime)'), {'bg': '#14855a'}),
        (_('Cherry (travel and adventure)'), {'bg': '#b7194a'}),
        (_('Dark blue (biography)'), {'bg': '#1f3f80'}),
        (_('Red (drama)'), {'bg': '#d52b1e'}),
        (_('Purple (essays)'), {'bg': '#6b3b8f'}),
        (_('Grey (world affairs)'), {'bg': '#7b7d80'}),
        (_('Yellow (miscellaneous)'), {'bg': '#f2c12e'}),
        (_('Sky blue (classics)'), {'bg': '#3e9ad6'}),
        (_('Black'), {'bg': '#232323'}),
    ],
    'modern': [
        (_('Sand'), {'bg': '#e8dcc6', 'fg': '#1d1d1b'}),
        (_('Mint green'), {'bg': '#bfd9c6', 'fg': '#1d1d1b'}),
        (_('Pale pink'), {'bg': '#f0c9c2', 'fg': '#1d1d1b'}),
        (_('Sky blue'), {'bg': '#b9d3e6', 'fg': '#1d1d1b'}),
        (_('Yellow'), {'bg': '#f3d55b', 'fg': '#1d1d1b'}),
        (_('Lilac'), {'bg': '#cbbfe0', 'fg': '#1d1d1b'}),
        (_('Light grey'), {'bg': '#d9d9d6', 'fg': '#1d1d1b'}),
        (_('Night blue'), {'bg': '#1d2b45', 'fg': '#f3efe6'}),
        (_('Dark green'), {'bg': '#23402f', 'fg': '#f3efe6'}),
        (_('Black'), {'bg': '#161616', 'fg': '#f3efe6'}),
    ],
    'monarch': [
        (_('Cream and red'), {'bg': '#f3ecdc', 'accent': '#a8232b'}),
        (_('Cream and royal blue'), {'bg': '#f3ecdc', 'accent': '#1f3a7a'}),
        (_('Cream and green'), {'bg': '#f3ecdc', 'accent': '#1f5c3d'}),
        (_('Cream and purple'), {'bg': '#f3ecdc', 'accent': '#5b2a6e'}),
        (_('Black and white'), {'bg': '#fbfaf7', 'accent': '#1c1c1c'}),
        (_('Parchment and old gold'), {'bg': '#ece0c4', 'accent': '#8a6623'}),
    ],
    'band': [
        (_('Translucent black'), {'accent': '#000000', 'opacity': 65, 'fg': '#ffffff'}),
        (_('Soft black'), {'accent': '#000000', 'opacity': 45, 'fg': '#ffffff'}),
        (_('Translucent white'), {'accent': '#ffffff', 'opacity': 70, 'fg': '#1a1a1a'}),
        (_('Night blue'), {'accent': '#14213d', 'opacity': 75, 'fg': '#f5f1e6'}),
        (_('Burgundy'), {'accent': '#4a0f1a', 'opacity': 75, 'fg': '#f5f1e6'}),
        (_('Forest green'), {'accent': '#1b3326', 'opacity': 75, 'fg': '#f1e7c9'}),
    ],
    'editorial': [
        (_('Black strip, white text'), {'accent': '#111111', 'fg': '#ffffff', 'fg2': '#e8c547'}),
        (_('Red and white'), {'accent': '#b3141c', 'fg': '#ffffff', 'fg2': '#ffffff'}),
        (_('Blue and cream'), {'accent': '#14294d', 'fg': '#f5efe0', 'fg2': '#e8c547'}),
        (_('Black and white'), {'accent': '#f4f1ea', 'fg': '#111111', 'fg2': '#111111'}),
        (_('Green and gold'), {'accent': '#173a2b', 'fg': '#f5efe0', 'fg2': '#d4af5f'}),
    ],
    'framed': [
        (_('Pale pink'), {'bg': '#ecdcd8', 'fg': '#1a1a1a'}),
        (_('Yellow'), {'bg': '#f2c84b', 'fg': '#1a1a1a'}),
        (_('Cream'), {'bg': '#efe6d2', 'fg': '#1a1a1a'}),
        (_('Sea green'), {'bg': '#cfe3d9', 'fg': '#1a1a1a'}),
        (_('Pale blue'), {'bg': '#d6e4ee', 'fg': '#1a1a1a'}),
        (_('Pearl grey'), {'bg': '#e4e2de', 'fg': '#1a1a1a'}),
        (_('Black'), {'bg': '#1d1d1d', 'fg': '#f3efe6'}),
    ],
    'stamp': [
        (_('Blue ribbon'), {'accent': '#2f6fd6', 'fg': '#ffffff', 'fg2': '#ffffff'}),
        (_('Red ribbon'), {'accent': '#c62828', 'fg': '#ffffff', 'fg2': '#ffffff'}),
        (_('Green ribbon'), {'accent': '#2e7d32', 'fg': '#ffffff', 'fg2': '#ffffff'}),
        (_('Black ribbon'), {'accent': '#1b1b1b', 'fg': '#ffffff', 'fg2': '#ffffff'}),
        (_('Gold ribbon'), {'accent': '#c9a23f', 'fg': '#1b1b1b', 'fg2': '#f3e6b5'}),
    ],
    'collector': [
        (_('Burgundy and gold'), {'bg': '#5a1a24', 'foil': 'dorado'}),
        (_('Navy and gold'), {'bg': '#1b2843', 'foil': 'dorado'}),
        (_('Forest green and gold'), {'bg': '#1d3a2b', 'foil': 'dorado'}),
        (_('Black and gold'), {'bg': '#161618', 'foil': 'dorado'}),
        (_('Midnight blue and silver'), {'bg': '#141d33', 'foil': 'plata'}),
        (_('Plum and gold'), {'bg': '#3d1b3a', 'foil': 'dorado'}),
        (_('Leather brown and copper'), {'bg': '#4a2c1c', 'foil': 'cobre'}),
        (_('Emerald and gold'), {'bg': '#0f4a3f', 'foil': 'dorado'}),
    ],
}


def _first_family(candidates, fallback):
    try:
        fams = set(QFontDatabase.families())
    except Exception:
        return fallback
    for c in candidates:
        if c in fams:
            return c
    return fallback


def default_fonts():
    serif = _first_family(['EB Garamond', 'Cormorant Garamond', 'Libre Baskerville', 'Garamond',
                           'Georgia', 'Linux Libertine O', 'Liberation Serif', 'DejaVu Serif',
                           'Times New Roman'], 'Serif')
    sans = _first_family(['Gill Sans MT', 'Gill Sans', 'Lato', 'Open Sans', 'Ubuntu', 'Noto Sans',
                          'Liberation Sans', 'DejaVu Sans', 'Arial'], 'Sans Serif')
    return serif, sans


def default_options():
    serif, sans = default_fonts()
    common = {'serif': serif, 'sans': sans, 'show_series': True, 'collection': _('CLASSICS')}
    d = {
        'clothbound': dict(common, bg='#24525e', fg='#e9cf85', foil='dorado', pattern='diamonds',
                           pattern_size='medium', label='rect', uppercase=True),
        'trimband': dict(common, bg='#f07f22', uppercase=False),
        'modern': dict(common, bg='#e8dcc6', fg='#1d1d1b', collection=_('MODERN'), uppercase=False),
        'monarch': dict(common, bg='#f3ecdc', accent='#a8232b', use_image=True, uppercase=False),
        'collector': dict(common, bg='#5a1a24', fg='#e9cf85', foil='dorado', use_image=True,
                          uppercase=True),
        'band': dict(common, bg='#2b2b2b', accent='#000000', fg='#ffffff', opacity=65, band_pos='bottom',
                     uppercase=True),
        'editorial': dict(common, bg='#2a3036', accent='#111111', fg='#ffffff', fg2='#e8c547',
                          collection=_('Fiction'), top_text=_('LIBRARY'), author_first=True, uppercase=False),
        'framed': dict(common, bg='#ecdcd8', fg='#1a1a1a', subtitle='', collection=_('Fiction'),
                       italic_title=True, uppercase=False, show_series=False),
        'stamp': dict(common, bg='#2a3036', accent='#2f6fd6', fg='#ffffff', fg2='#ffffff',
                      marks='both', ribbon_text=_('My library'), ribbon_pos='auto', seal_text=_('EX LIBRIS'),
                      seal_pos='auto', auto_color=False,
                      logo_path='', logo_size=14),
        'custom': {'template': ''},
    }
    return d


def vary_options(style, opts, meta):
    ''' Para lotes: elige paleta (y estampado en Tela clásica) según el título. '''
    key = (meta.get('title') or '') + '|' + (meta.get('authors') or '')
    hv = zlib.crc32(key.encode('utf-8'))
    o = dict(opts)
    presets = PRESETS.get(style) or []
    if presets:
        o.update(presets[hv % len(presets)][1])
    if style == 'clothbound':
        pats = [p for p, _unused in PATTERNS if p != 'none']
        o['pattern'] = pats[(hv // 7) % len(pats)]
    return o


# --------------------------------------------------------------------------
# Utilidades de dibujo
# --------------------------------------------------------------------------

def qc(s, alpha=None):
    c = QColor(s)
    if alpha is not None:
        c.setAlpha(int(alpha))
    return c


def is_dark(color):
    c = QColor(color)
    return (0.299 * c.red() + 0.587 * c.green() + 0.114 * c.blue()) < 140


def mkfont(family, px, bold=False, italic=False, spacing=0, weight=None):
    f = QFont(family)
    f.setPixelSize(max(1, int(round(px))))
    if weight is not None:
        f.setWeight(weight)
    else:
        f.setBold(bold)
    f.setItalic(italic)
    if spacing:
        f.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 100 + spacing)
    f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    f.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    return f


def wrap_lines(text, font, max_w):
    fm = QFontMetricsF(font)
    lines, cur = [], ''
    for word in text.split():
        t = (cur + ' ' + word).strip()
        if not cur or fm.horizontalAdvance(t) <= max_w:
            cur = t
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def _fits(lines, font, max_w):
    fm = QFontMetricsF(font)
    return all(fm.horizontalAdvance(ln) <= max_w + 0.5 for ln in lines)


def balance_lines(text, font, max_w):
    ''' Reparte las palabras para que los renglones queden parejos. '''
    lines = wrap_lines(text, font, max_w)
    n = len(lines)
    if n < 2:
        return lines
    lo, hi, best = max_w * 0.25, max_w, lines
    for _unused in range(14):
        mid = (lo + hi) / 2
        cand = wrap_lines(text, font, mid)
        if len(cand) <= n and _fits(cand, font, mid):
            best, hi = cand, mid
        else:
            lo = mid
    return best


def fit_text(text, family, max_w, max_h, max_px, min_px, line_gap=1.12, max_lines=None,
             bold=False, italic=False, spacing=0, weight=None, balance=True):
    ''' Busca el tamaño más grande con el que el texto entra en la caja. '''
    px = max_px
    while True:
        f = mkfont(family, px, bold=bold, italic=italic, spacing=spacing, weight=weight)
        lines = wrap_lines(text, f, max_w)
        h = len(lines) * px * line_gap
        ok = _fits(lines, f, max_w) and h <= max_h and (max_lines is None or len(lines) <= max_lines)
        if ok or px <= min_px:
            if balance:
                lines = balance_lines(text, f, max_w)
            return f, lines, px
        px = max(min_px, px * 0.93)


def text_block_height(font, lines, line_gap):
    fm = QFontMetricsF(font)
    px = font.pixelSize()
    if not lines:
        return 0
    return (len(lines) - 1) * px * line_gap + fm.ascent() + fm.descent()


def draw_lines(p, font, lines, rect, brush, align='center', valign='top', line_gap=1.12,
               shadow=None, highlight=None):
    ''' Dibuja renglones como trazos (permite rellenos degradados tipo metal).
    Devuelve el borde inferior del bloque. '''
    if not lines:
        return rect.top()
    fm = QFontMetricsF(font)
    px = font.pixelSize()
    block_h = text_block_height(font, lines, line_gap)
    if valign == 'center':
        top = rect.top() + (rect.height() - block_h) / 2
    elif valign == 'bottom':
        top = rect.bottom() - block_h
    else:
        top = rect.top()
    path = QPainterPath()
    for i, ln in enumerate(lines):
        w = fm.horizontalAdvance(ln)
        if align == 'left':
            x = rect.left()
        elif align == 'right':
            x = rect.right() - w
        else:
            x = rect.left() + (rect.width() - w) / 2
        path.addText(QPointF(x, top + fm.ascent() + i * px * line_gap), font, ln)
    p.save()
    p.setPen(Qt.PenStyle.NoPen)
    if shadow is not None:
        color, dx, dy = shadow
        p.fillPath(path.translated(dx, dy), QBrush(color))
    if highlight is not None:
        color, dx, dy = highlight
        p.fillPath(path.translated(dx, dy), QBrush(color))
    p.fillPath(path, brush if isinstance(brush, QBrush) else QBrush(brush))
    p.restore()
    return top + block_h


def foil_brush(foil, w, h, color=None):
    stops = FOILS.get(foil)
    if not stops:
        return QBrush(qc(color or '#e9cf85'))
    g = QLinearGradient(0, 0, w, h)
    n = len(stops) - 1
    for i, s in enumerate(stops):
        g.setColorAt(i / n, qc(s))
    return QBrush(g)


def foil_pen(brush, width):
    pen = QPen(brush, width)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return pen


def series_text(meta):
    s = meta.get('series')
    if not s:
        return ''
    idx = meta.get('series_index')
    if idx is None:
        return s
    try:
        fi = float(idx)
        num = str(int(fi)) if fi == int(fi) else ('%g' % fi)
    except Exception:
        num = str(idx)
    return _('%s no. %s') % (s, num)


def series_number(meta):
    if not meta.get('series'):
        return ''
    idx = meta.get('series_index')
    try:
        fi = float(idx)
        return str(int(fi)) if fi == int(fi) else ('%g' % fi)
    except Exception:
        return ''


def up(text, flag):
    return text.upper() if flag else text


def texture(p, rect, color, seed, strength=1.0):
    ''' Trama de tela: hilos finos horizontales y verticales + viñeta. '''
    w, h = rect.width(), rect.height()
    p.fillRect(rect, qc(color))
    rnd = random.Random(seed)
    step = max(2.0, w / 380.0)
    lw = step * 0.55
    dark = is_dark(color)
    p.save()
    y = rect.top()
    while y < rect.bottom():
        a = rnd.randint(4, 16) * strength
        c = QColor(255, 255, 255, int(a * (0.7 if dark else 1))) if rnd.random() < 0.5 else QColor(0, 0, 0, int(a))
        p.setPen(QPen(c, lw))
        p.drawLine(QPointF(rect.left(), y), QPointF(rect.right(), y))
        y += step
    x = rect.left()
    while x < rect.right():
        a = rnd.randint(3, 13) * strength
        c = QColor(255, 255, 255, int(a * (0.7 if dark else 1))) if rnd.random() < 0.5 else QColor(0, 0, 0, int(a))
        p.setPen(QPen(c, lw))
        p.drawLine(QPointF(x, rect.top()), QPointF(x, rect.bottom()))
        x += step
    # motas sueltas
    p.setPen(Qt.PenStyle.NoPen)
    for _unused in range(int(w * h / 900)):
        p.setBrush(QColor(0, 0, 0, rnd.randint(6, 22)) if rnd.random() < 0.6 else QColor(255, 255, 255, rnd.randint(5, 15)))
        r = rnd.uniform(0.4, 1.3) * step
        p.drawEllipse(QPointF(rnd.uniform(rect.left(), rect.right()), rnd.uniform(rect.top(), rect.bottom())), r, r * 0.6)
    p.restore()


def vignette(p, w, h, strength=70):
    g = QRadialGradient(QPointF(w * 0.45, h * 0.4), max(w, h) * 0.85)
    g.setColorAt(0.0, QColor(255, 255, 255, 18))
    g.setColorAt(0.55, QColor(0, 0, 0, 0))
    g.setColorAt(1.0, QColor(0, 0, 0, strength))
    p.fillRect(QRectF(0, 0, w, h), QBrush(g))


def paper(p, w, h, color='#f6f1e3', seed=1):
    p.fillRect(QRectF(0, 0, w, h), qc(color))
    rnd = random.Random(seed)
    p.save()
    p.setPen(Qt.PenStyle.NoPen)
    for _unused in range(int(w * h / 1500)):
        p.setBrush(QColor(120, 90, 40, rnd.randint(4, 12)))
        r = rnd.uniform(0.5, 1.6) * w / 600
        p.drawEllipse(QPointF(rnd.uniform(0, w), rnd.uniform(0, h)), r, r)
    p.restore()


def load_image(data):
    if not data:
        return None
    img = QImage()
    if not img.loadFromData(data) or img.isNull():
        return None
    return img


def crop_fill(img, w, h):
    w, h = max(1, int(w)), max(1, int(h))
    s = img.scaled(w, h, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                   Qt.TransformationMode.SmoothTransformation)
    x = max(0, (s.width() - w) // 2)
    y = max(0, (s.height() - h) // 5)  # algo más arriba del centro: suele estar la cara/figura
    return s.copy(x, y, w, h)


def toned_image(img, w, h, tone_brush, bg, mode='screen', contrast=1.0):
    ''' Imagen en escala de grises teñida: 'screen' = grabado claro sobre fondo
    oscuro (oro sobre tela); 'multiply' = sepia sobre papel. '''
    g = crop_fill(img, w, h).convertToFormat(QImage.Format.Format_Grayscale8)
    g = g.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
    rect = QRectF(0, 0, g.width(), g.height())
    tp = QPainter(g)
    if contrast != 1.0:
        # realce simple: aclarar luces / oscurecer sombras
        tp.setCompositionMode(QPainter.CompositionMode.CompositionMode_Overlay)
        tp.fillRect(rect, QColor(128, 128, 128, int(min(255, 90 * contrast))))
    tp.setCompositionMode(QPainter.CompositionMode.CompositionMode_Multiply)
    tp.fillRect(rect, tone_brush)
    tp.end()
    out = QImage(g.width(), g.height(), QImage.Format.Format_ARGB32_Premultiplied)
    out.fill(qc(bg))
    op = QPainter(out)
    op.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen if mode == 'screen'
                          else QPainter.CompositionMode.CompositionMode_Multiply)
    op.drawImage(0, 0, g)
    op.end()
    return out


def star_polygon(cx, cy, r_out, r_in, points=5, rot=-90):
    pts = []
    for i in range(points * 2):
        r = r_out if i % 2 == 0 else r_in
        a = math.radians(rot + i * 180.0 / points)
        pts.append(QPointF(cx + r * math.cos(a), cy + r * math.sin(a)))
    return QPolygonF(pts)


# --------------------------------------------------------------------------
# Estampados (Tela clásica)
# --------------------------------------------------------------------------

def _m_dots(p, cx, cy, t, brush, pen):
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(brush)
    p.drawEllipse(QPointF(cx, cy), t * 0.12, t * 0.12)


def _m_diamonds(p, cx, cy, t, brush, pen):
    r = t * 0.3
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPolygon(QPolygonF([QPointF(cx, cy - r), QPointF(cx + r, cy), QPointF(cx, cy + r), QPointF(cx - r, cy)]))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(brush)
    r2 = t * 0.08
    p.drawPolygon(QPolygonF([QPointF(cx, cy - r2), QPointF(cx + r2, cy), QPointF(cx, cy + r2), QPointF(cx - r2, cy)]))


def _m_leaves(p, cx, cy, t, brush, pen, row=0, col=0):
    p.save()
    p.translate(cx, cy)
    p.rotate(40 if (row + col) % 2 == 0 else -40)
    leaf = QPainterPath()
    leaf.moveTo(0, -t * 0.3)
    leaf.quadTo(t * 0.17, 0, 0, t * 0.3)
    leaf.quadTo(-t * 0.17, 0, 0, -t * 0.3)
    p.setPen(Qt.PenStyle.NoPen)
    p.fillPath(leaf, brush)
    p.restore()


def _m_stars(p, cx, cy, t, brush, pen):
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(brush)
    p.drawPolygon(star_polygon(cx, cy, t * 0.2, t * 0.08))


def _m_flowers(p, cx, cy, t, brush, pen):
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(brush)
    for ang in (0, 45, 90, 135):
        p.save()
        p.translate(cx, cy)
        p.rotate(ang)
        p.drawEllipse(QRectF(-t * 0.07, -t * 0.27, t * 0.14, t * 0.54))
        p.restore()


def _m_crosses(p, cx, cy, t, brush, pen):
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(brush)
    a, b = t * 0.22, t * 0.06
    p.drawRect(QRectF(cx - a, cy - b, 2 * a, 2 * b))
    p.drawRect(QRectF(cx - b, cy - a, 2 * b, 2 * a))


def _m_fans(p, cx, cy, t, brush, pen):
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    base = cy + t * 0.25
    for k in (0.45, 0.32, 0.19):
        r = t * k
        p.drawArc(QRectF(cx - r, base - r, 2 * r, 2 * r), 0, 180 * 16)
    for ang in range(15, 180, 30):
        a = math.radians(ang)
        r = t * 0.45
        p.drawLine(QPointF(cx + t * 0.19 * math.cos(a), base - t * 0.19 * math.sin(a)),
                   QPointF(cx + r * math.cos(a), base - r * math.sin(a)))


def _m_scales(p, cx, cy, t, brush, pen):
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    r = t * 0.5
    p.drawArc(QRectF(cx - r, cy - r, 2 * r, 2 * r), 180 * 16, 180 * 16)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(brush)
    p.drawEllipse(QPointF(cx, cy + r * 0.55), t * 0.05, t * 0.05)


MOTIFS = {
    # nombre: (función, paso vertical relativo, desplazar filas impares)
    'dots': (_m_dots, 0.5, True),
    'diamonds': (_m_diamonds, 0.5, True),
    'leaves': (_m_leaves, 0.6, True),
    'stars': (_m_stars, 0.55, True),
    'flowers': (_m_flowers, 0.6, True),
    'crosses': (_m_crosses, 0.5, True),
    'fans': (_m_fans, 0.5, True),
    'scales': (_m_scales, 0.5, True),
}


def draw_pattern(p, w, h, name, t, brush):
    pen = foil_pen(brush, max(1.0, t * 0.045))
    if name == 'none':
        return
    if name == 'waves':
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        y, row = -t, 0
        while y < h + t:
            path = QPainterPath()
            x = -t
            off = (t / 2) if row % 2 else 0
            path.moveTo(x, y)
            steps = 24
            while x < w + t:
                for i in range(1, steps + 1):
                    xx = x + t * i / steps
                    path.lineTo(xx, y + math.sin((xx + off) / t * 2 * math.pi) * t * 0.16)
                x += t
            p.drawPath(path)
            y += t * 0.42
            row += 1
        return
    if name == 'lattice':
        p.setPen(pen)
        d = -h
        while d < w + h:
            p.drawLine(QPointF(d, 0), QPointF(d + h, h))
            p.drawLine(QPointF(d + h, 0), QPointF(d, h))
            d += t * 0.8
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(brush)
        # puntos en los cruces
        step = t * 0.8
        row = 0
        y = 0.0
        while y < h + step:
            x = (step / 2) if row % 2 else 0.0
            while x < w + step:
                p.drawEllipse(QPointF(x, y), t * 0.06, t * 0.06)
                x += step
            y += step / 2
            row += 1
        return
    func, vstep, shift = MOTIFS.get(name, MOTIFS['diamonds'])
    y, row = -t, 0
    while y < h + t:
        x, col = -t + ((t / 2) if (shift and row % 2) else 0), 0
        while x < w + t:
            if func is _m_leaves:
                func(p, x, y, t, brush, pen, row, col)
            else:
                func(p, x, y, t, brush, pen)
            x += t
            col += 1
        y += t * vstep
        row += 1


# --------------------------------------------------------------------------
# Estilos
# --------------------------------------------------------------------------

def draw_clothbound(p, w, h, meta, o):
    seed = zlib.crc32((meta.get('title') or '').encode('utf-8'))
    full = QRectF(0, 0, w, h)
    texture(p, full, o['bg'], seed)
    brush = foil_brush(o.get('foil'), w, h, o.get('fg'))
    t = w * {'small': 0.075, 'medium': 0.105, 'large': 0.145}.get(o.get('pattern_size'), 0.105)

    # estampado con un leve relieve (sombra debajo)
    p.save()
    p.translate(w * 0.002, w * 0.003)
    draw_pattern(p, w, h, o.get('pattern', 'diamonds'), t, QBrush(QColor(0, 0, 0, 70)))
    p.restore()
    draw_pattern(p, w, h, o.get('pattern', 'diamonds'), t, brush)

    # etiqueta sin estampado
    shape = o.get('label', 'rect')
    if shape == 'band':
        lab = QRectF(0, h * 0.11, w, h * 0.27)
    elif shape == 'oval':
        lab = QRectF(w * 0.1, h * 0.085, w * 0.8, h * 0.32)
    else:
        lab = QRectF(w * 0.14, h * 0.1, w * 0.72, h * 0.28)
    clip = QPainterPath()
    if shape == 'oval':
        clip.addEllipse(lab)
    else:
        clip.addRect(lab)
    p.save()
    p.setClipPath(clip)
    texture(p, full, o['bg'], seed)
    p.restore()
    vignette(p, w, h, 60)

    lw = w * 0.006
    p.save()
    p.setBrush(Qt.BrushStyle.NoBrush)
    if shape == 'band':
        for yy in (lab.top() + lw, lab.bottom() - lw):
            p.setPen(foil_pen(brush, lw))
            p.drawLine(QPointF(0, yy), QPointF(w, yy))
        for yy in (lab.top() + lw * 3.5, lab.bottom() - lw * 3.5):
            p.setPen(foil_pen(brush, lw * 0.35))
            p.drawLine(QPointF(0, yy), QPointF(w, yy))
        inner = lab.adjusted(w * 0.1, lw * 7, -w * 0.1, -lw * 7)
    elif shape == 'oval':
        p.setPen(foil_pen(brush, lw))
        p.drawEllipse(lab.adjusted(lw, lw, -lw, -lw))
        p.setPen(foil_pen(brush, lw * 0.35))
        p.drawEllipse(lab.adjusted(lw * 4, lw * 4, -lw * 4, -lw * 4))
        inner = lab.adjusted(lab.width() * 0.17, lab.height() * 0.16, -lab.width() * 0.17, -lab.height() * 0.16)
    else:
        p.setPen(foil_pen(brush, lw))
        p.drawRect(lab.adjusted(lw, lw, -lw, -lw))
        p.setPen(foil_pen(brush, lw * 0.35))
        p.drawRect(lab.adjusted(lw * 4, lw * 4, -lw * 4, -lw * 4))
        inner = lab.adjusted(w * 0.06, lw * 9, -w * 0.06, -lw * 9)
    p.restore()

    _label_text(p, w, h, meta, o, inner, brush)


def _label_text(p, w, h, meta, o, inner, brush):
    uc = o.get('uppercase', True)
    shadow = (QColor(0, 0, 0, 90), w * 0.0015, w * 0.002)
    ser = series_text(meta) if o.get('show_series') else ''
    ser_px = w * 0.026
    author = up(meta.get('authors') or '', True)
    a_font, a_lines, _unused = fit_text(author, o['serif'], inner.width(), inner.height() * 0.22,
                                  w * 0.036, w * 0.02, spacing=14, max_lines=2)
    a_h = text_block_height(a_font, a_lines, 1.15)
    s_h = ser_px * 1.6 if ser else 0
    orn = w * 0.035
    title_h = inner.height() - a_h - s_h - orn * 1.6
    t_font, t_lines, t_px = fit_text(up(meta.get('title') or '', uc), o['serif'], inner.width(),
                                     title_h, w * 0.085, w * 0.03, line_gap=1.08, spacing=4 if uc else 0)
    t_h = text_block_height(t_font, t_lines, 1.08)
    total = s_h + t_h + orn * 1.6 + a_h
    y = inner.top() + (inner.height() - total) / 2
    if ser:
        sf = mkfont(o['serif'], ser_px, italic=True, spacing=4)
        draw_lines(p, sf, [ser], QRectF(inner.left(), y, inner.width(), s_h), brush, shadow=shadow)
        y += s_h
    y = draw_lines(p, t_font, t_lines, QRectF(inner.left(), y, inner.width(), t_h), brush,
                   line_gap=1.08, shadow=shadow)
    # ornamento: rombo entre líneas
    cy = y + orn * 0.8
    cx = inner.center().x()
    p.save()
    p.setPen(foil_pen(brush, w * 0.0025))
    p.drawLine(QPointF(cx - w * 0.09, cy), QPointF(cx - w * 0.02, cy))
    p.drawLine(QPointF(cx + w * 0.02, cy), QPointF(cx + w * 0.09, cy))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(brush)
    r = w * 0.011
    p.drawPolygon(QPolygonF([QPointF(cx, cy - r), QPointF(cx + r, cy), QPointF(cx, cy + r), QPointF(cx - r, cy)]))
    p.restore()
    y += orn * 1.6
    draw_lines(p, a_font, a_lines, QRectF(inner.left(), y, inner.width(), a_h), brush,
               line_gap=1.15, shadow=shadow)


def draw_trimband(p, w, h, meta, o):
    color = qc(o['bg'])
    paper(p, w, h, '#f7f2e4', seed=3)
    top_h, bot_y = h * 0.315, h * 0.685
    p.fillRect(QRectF(0, 0, w, top_h), color)
    p.fillRect(QRectF(0, bot_y, w, h - bot_y), color)
    # filete blanco fino dentro de las bandas, como en los originales
    white = QColor('#f7f2e4')
    lw = w * 0.004
    p.setPen(QPen(white, lw))
    p.drawLine(QPointF(0, top_h - h * 0.012), QPointF(w, top_h - h * 0.012))
    p.drawLine(QPointF(0, bot_y + h * 0.012), QPointF(w, bot_y + h * 0.012))

    # cartela superior con el texto de colección
    coll = (o.get('collection') or '').strip()
    if coll:
        cf = mkfont(o['sans'], w * 0.04, bold=True, spacing=22)
        fm = QFontMetricsF(cf)
        cw = min(w * 0.8, fm.horizontalAdvance(coll) + w * 0.12)
        cart = QRectF((w - cw) / 2, h * 0.1, cw, h * 0.075)
        p.setPen(QPen(white, w * 0.005))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(cart, cart.height() * 0.5, cart.height() * 0.5)
        f2, l2, _unused = fit_text(coll, o['sans'], cart.width() - w * 0.08, cart.height() * 0.6,
                             w * 0.04, w * 0.018, bold=True, spacing=22, max_lines=1, balance=False)
        draw_lines(p, f2, l2, cart, QBrush(white), valign='center')

    # óvalo inferior con un librito
    ov = QRectF(w / 2 - w * 0.085, bot_y + (h - bot_y) * 0.42, w * 0.17, h * 0.095)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(white)
    p.drawEllipse(ov)
    _book_icon(p, ov.center().x(), ov.center().y(), ov.height() * 0.62, color)

    # franja central
    mid = QRectF(w * 0.1, top_h + h * 0.03, w * 0.8, bot_y - top_h - h * 0.06)
    ink = QColor('#1e1c1a')
    uc = o.get('uppercase', False)
    ser = series_text(meta) if o.get('show_series') else ''
    s_px = w * 0.03
    s_h = s_px * 1.9 if ser else 0
    a_font, a_lines, _unused = fit_text(meta.get('authors') or '', o['sans'], mid.width(), mid.height() * 0.2,
                                  w * 0.05, w * 0.024, max_lines=2)
    a_h = text_block_height(a_font, a_lines, 1.12)
    gap = h * 0.045
    t_font, t_lines, _unused = fit_text(up(meta.get('title') or '', uc), o['sans'], mid.width(),
                                  mid.height() - a_h - s_h - gap, w * 0.085, w * 0.032,
                                  line_gap=1.08, bold=True)
    t_h = text_block_height(t_font, t_lines, 1.08)
    total = s_h + t_h + gap + a_h
    y = mid.top() + (mid.height() - total) / 2
    if ser:
        sf = mkfont(o['sans'], s_px, spacing=12)
        draw_lines(p, sf, [ser.upper()], QRectF(mid.left(), y, mid.width(), s_h), QBrush(color))
        y += s_h
    y = draw_lines(p, t_font, t_lines, QRectF(mid.left(), y, mid.width(), t_h), QBrush(ink), line_gap=1.08)
    p.setPen(QPen(color, w * 0.005))
    p.drawLine(QPointF(w * 0.42, y + gap / 2), QPointF(w * 0.58, y + gap / 2))
    draw_lines(p, a_font, a_lines, QRectF(mid.left(), y + gap, mid.width(), a_h), QBrush(ink), line_gap=1.12)


def _book_icon(p, cx, cy, size, color):
    ''' Librito abierto genérico. '''
    s = size
    p.save()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(color)
    left = QPainterPath()
    left.moveTo(cx, cy - s * 0.32)
    left.cubicTo(cx - s * 0.2, cy - s * 0.45, cx - s * 0.45, cy - s * 0.42, cx - s * 0.62, cy - s * 0.34)
    left.lineTo(cx - s * 0.62, cy + s * 0.38)
    left.cubicTo(cx - s * 0.45, cy + s * 0.3, cx - s * 0.2, cy + s * 0.3, cx, cy + s * 0.42)
    left.closeSubpath()
    p.drawPath(left)
    right = QPainterPath()
    right.moveTo(cx, cy - s * 0.32)
    right.cubicTo(cx + s * 0.2, cy - s * 0.45, cx + s * 0.45, cy - s * 0.42, cx + s * 0.62, cy - s * 0.34)
    right.lineTo(cx + s * 0.62, cy + s * 0.38)
    right.cubicTo(cx + s * 0.45, cy + s * 0.3, cx + s * 0.2, cy + s * 0.3, cx, cy + s * 0.42)
    right.closeSubpath()
    p.drawPath(right)
    p.setPen(QPen(QColor('#f7f2e4'), s * 0.06))
    p.drawLine(QPointF(cx, cy - s * 0.3), QPointF(cx, cy + s * 0.4))
    p.restore()


def draw_modern(p, w, h, meta, o):
    bg, ink = qc(o['bg']), qc(o.get('fg') or '#1d1d1b')
    p.fillRect(QRectF(0, 0, w, h), bg)
    paper(p, w, h, o['bg'], seed=5)
    m = w * 0.1
    box = QRectF(m, h * 0.09, w - 2 * m, h * 0.62)
    uc = o.get('uppercase', False)
    a_font, a_lines, _unused = fit_text(meta.get('authors') or '', o['sans'], box.width(), h * 0.1,
                                  w * 0.055, w * 0.03, max_lines=2, balance=False)
    y = draw_lines(p, a_font, a_lines, QRectF(box.left(), box.top(), box.width(), h * 0.1),
                   QBrush(ink), align='left', line_gap=1.12)
    y += h * 0.025
    t_font, t_lines, _unused = fit_text(up(meta.get('title') or '', uc), o['sans'], box.width(),
                                  box.bottom() - y, w * 0.11, w * 0.04, line_gap=1.04,
                                  weight=QFont.Weight.DemiBold, balance=False)
    draw_lines(p, t_font, t_lines, QRectF(box.left(), y, box.width(), box.bottom() - y),
               QBrush(ink), align='left', line_gap=1.04)
    # pie: colección + número
    foot_y = h - m
    p.setPen(QPen(ink, w * 0.003))
    p.drawLine(QPointF(m, foot_y - h * 0.06), QPointF(w - m, foot_y - h * 0.06))
    coll = (o.get('collection') or '').strip()
    small = mkfont(o['sans'], w * 0.028, spacing=18)
    if coll:
        draw_lines(p, small, [coll.upper()], QRectF(m, foot_y - h * 0.045, w * 0.6, h * 0.05),
                   QBrush(ink), align='left')
    num = series_number(meta) if o.get('show_series') else ''
    if num:
        nf = mkfont(o['sans'], w * 0.07, weight=QFont.Weight.Light)
        draw_lines(p, nf, [num.zfill(2)], QRectF(w * 0.5, foot_y - h * 0.055, w * 0.5 - m, h * 0.06),
                   QBrush(ink), align='right', valign='bottom')
    ser = meta.get('series') if o.get('show_series') else ''
    if ser:
        sf = mkfont(o['sans'], w * 0.026, italic=True)
        draw_lines(p, sf, [ser], QRectF(m, foot_y - h * 0.105, w - 2 * m, h * 0.04),
                   QBrush(ink), align='left')


def draw_monarch(p, w, h, meta, o):
    paper(p, w, h, o['bg'], seed=7)
    accent = qc(o['accent'])
    ink = QColor('#1d1b19')
    # marco fino
    p.setPen(QPen(accent, w * 0.003))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRect(QRectF(w * 0.045, w * 0.045, w * 0.91, h - w * 0.09))

    d = w * 0.5
    circ = QRectF((w - d) / 2, h * 0.085, d, d)
    img = cached_image(meta.get('cover')) if o.get('use_image') else None
    if img is not None:
        toned = toned_image(img, d, d, QBrush(QColor('#e3cfa8')), o['bg'], mode='multiply', contrast=0.6)
        clip = QPainterPath()
        clip.addEllipse(circ)
        p.save()
        p.setClipPath(clip)
        p.drawImage(circ, toned)
        p.restore()
    else:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(accent)
        p.drawEllipse(circ)
        letter = (meta.get('title') or '?').strip()[:1].upper()
        lf = mkfont(o['serif'], d * 0.55)
        draw_lines(p, lf, [letter], circ, QBrush(qc(o['bg'])), valign='center')
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(accent, w * 0.008))
    p.drawEllipse(circ)
    p.setPen(QPen(accent, w * 0.0025))
    p.drawEllipse(circ.adjusted(-w * 0.018, -w * 0.018, w * 0.018, w * 0.018))

    box = QRectF(w * 0.1, circ.bottom() + h * 0.045, w * 0.8, h * 0.88 - circ.bottom() - h * 0.045)
    uc = o.get('uppercase', False)
    a_font, a_lines, _unused = fit_text((meta.get('authors') or '').upper(), o['sans'], box.width(),
                                  h * 0.07, w * 0.034, w * 0.02, spacing=18, max_lines=2)
    a_h = text_block_height(a_font, a_lines, 1.2)
    gap = h * 0.05
    t_font, t_lines, _unused = fit_text(up(meta.get('title') or '', uc), o['serif'], box.width(),
                                  box.height() - a_h - gap, w * 0.12, w * 0.04, line_gap=1.04)
    t_h = text_block_height(t_font, t_lines, 1.04)
    y = box.top() + (box.height() - (t_h + gap + a_h)) / 2
    y = draw_lines(p, t_font, t_lines, QRectF(box.left(), y, box.width(), t_h), QBrush(ink), line_gap=1.04)
    p.setPen(QPen(accent, w * 0.005))
    p.drawLine(QPointF(w * 0.44, y + gap / 2), QPointF(w * 0.56, y + gap / 2))
    draw_lines(p, a_font, a_lines, QRectF(box.left(), y + gap, box.width(), a_h), QBrush(accent), line_gap=1.2)

    foot = []
    coll = (o.get('collection') or '').strip()
    if coll:
        foot.append(coll.upper())
    ser = series_text(meta) if o.get('show_series') else ''
    if ser:
        foot.append(ser.upper())
    if foot:
        ff = mkfont(o['sans'], w * 0.022, spacing=16)
        txt = '  ·  '.join(foot)
        ff2, l2, _unused = fit_text(txt, o['sans'], w * 0.8, h * 0.03, w * 0.022, w * 0.014, spacing=16,
                              max_lines=1, balance=False)
        draw_lines(p, ff2, l2, QRectF(w * 0.1, h * 0.905, w * 0.8, h * 0.04), QBrush(ink), valign='center')


def draw_collector(p, w, h, meta, o):
    seed = zlib.crc32((meta.get('title') or 'x').encode('utf-8'))
    texture(p, QRectF(0, 0, w, h), o['bg'], seed, strength=0.8)
    vignette(p, w, h, 90)
    brush = foil_brush(o.get('foil'), w, h, o.get('fg'))
    shadow = (QColor(0, 0, 0, 120), w * 0.0015, w * 0.0025)

    # doble marco
    p.setBrush(Qt.BrushStyle.NoBrush)
    outer = QRectF(w * 0.05, w * 0.05, w * 0.9, h - w * 0.1)
    inner = outer.adjusted(w * 0.025, w * 0.025, -w * 0.025, -w * 0.025)
    p.setPen(foil_pen(brush, w * 0.007))
    p.drawRect(outer)
    p.setPen(foil_pen(brush, w * 0.0025))
    p.drawRect(inner)
    # ornamentos en las esquinas
    for cx, cy, sx, sy in ((inner.left(), inner.top(), 1, 1), (inner.right(), inner.top(), -1, 1),
                           (inner.left(), inner.bottom(), 1, -1), (inner.right(), inner.bottom(), -1, -1)):
        _corner(p, cx, cy, sx, sy, w * 0.07, brush)
    # rombitos en el centro de los lados
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(brush)
    r = w * 0.012
    for cx, cy in ((w / 2, outer.top()), (w / 2, outer.bottom()), (outer.left(), h / 2), (outer.right(), h / 2)):
        p.drawPolygon(QPolygonF([QPointF(cx, cy - r), QPointF(cx + r, cy), QPointF(cx, cy + r), QPointF(cx - r, cy)]))

    uc = o.get('uppercase', True)
    tbox = QRectF(w * 0.16, h * 0.095, w * 0.68, h * 0.2)
    t_font, t_lines, _unused = fit_text(up(meta.get('title') or '', uc), o['serif'], tbox.width(), tbox.height(),
                                  w * 0.085, w * 0.03, line_gap=1.08, spacing=6 if uc else 0)
    draw_lines(p, t_font, t_lines, tbox, brush, valign='center', line_gap=1.08, shadow=shadow)

    # medallón ovalado
    ov = QRectF(w * 0.2, h * 0.33, w * 0.6, h * 0.44)
    img = cached_image(meta.get('cover')) if o.get('use_image') else None
    clip = QPainterPath()
    clip.addEllipse(ov)
    if img is not None:
        tone = foil_brush(o.get('foil'), ov.width(), ov.height(), o.get('fg'))
        engraved = toned_image(img, ov.width(), ov.height(), tone, o['bg'], mode='screen', contrast=1.0)
        p.save()
        p.setClipPath(clip)
        p.drawImage(ov, engraved)
        p.restore()
    else:
        _rosette(p, ov.center().x(), ov.center().y(), ov.width() * 0.36, brush)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(foil_pen(brush, w * 0.008))
    p.drawEllipse(ov)
    p.setPen(foil_pen(brush, w * 0.0025))
    p.drawEllipse(ov.adjusted(-w * 0.02, -w * 0.02, w * 0.02, w * 0.02))

    ser = series_text(meta) if o.get('show_series') else ''
    abox = QRectF(w * 0.16, h * 0.80, w * 0.68, h * 0.1)
    if ser:
        sf2, sl, _unused = fit_text(ser, o['serif'], abox.width(), h * 0.03, w * 0.028, w * 0.016, italic=True,
                              max_lines=1, balance=False)
        draw_lines(p, sf2, sl, QRectF(abox.left(), h * 0.79, abox.width(), h * 0.03), brush,
                   valign='center', shadow=shadow)
        abox = QRectF(w * 0.16, h * 0.825, w * 0.68, h * 0.08)
    a_font, a_lines, _unused = fit_text((meta.get('authors') or '').upper(), o['serif'], abox.width(),
                                  abox.height(), w * 0.042, w * 0.022, spacing=16, max_lines=2)
    draw_lines(p, a_font, a_lines, abox, brush, valign='center', line_gap=1.15, shadow=shadow)


def _corner(p, x, y, sx, sy, s, brush):
    p.save()
    p.translate(x, y)
    p.scale(sx, sy)
    p.setPen(foil_pen(brush, s * 0.04))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawArc(QRectF(-s * 0.5, -s * 0.5, s, s), 270 * 16, 90 * 16)
    p.drawArc(QRectF(-s * 0.25, -s * 0.25, s * 0.5, s * 0.5), 270 * 16, 90 * 16)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(brush)
    p.drawEllipse(QPointF(s * 0.16, s * 0.16), s * 0.07, s * 0.07)
    leaf = QPainterPath()
    leaf.moveTo(s * 0.5, s * 0.05)
    leaf.quadTo(s * 0.7, s * 0.0, s * 0.85, s * 0.05)
    leaf.quadTo(s * 0.7, s * 0.1, s * 0.5, s * 0.05)
    p.drawPath(leaf)
    leaf2 = QPainterPath()
    leaf2.moveTo(s * 0.05, s * 0.5)
    leaf2.quadTo(s * 0.0, s * 0.7, s * 0.05, s * 0.85)
    leaf2.quadTo(s * 0.1, s * 0.7, s * 0.05, s * 0.5)
    p.drawPath(leaf2)
    p.restore()


def _rosette(p, cx, cy, r, brush):
    p.save()
    p.setPen(foil_pen(brush, r * 0.025))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawEllipse(QPointF(cx, cy), r, r)
    p.drawEllipse(QPointF(cx, cy), r * 0.32, r * 0.32)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(brush)
    for i in range(12):
        p.save()
        p.translate(cx, cy)
        p.rotate(i * 30)
        petal = QPainterPath()
        petal.moveTo(0, -r * 0.36)
        petal.quadTo(r * 0.14, -r * 0.62, 0, -r * 0.92)
        petal.quadTo(-r * 0.14, -r * 0.62, 0, -r * 0.36)
        p.drawPath(petal)
        p.restore()
    p.drawPolygon(star_polygon(cx, cy, r * 0.24, r * 0.1, points=8))
    p.restore()


def _image_or_fallback(p, w, h, meta, color):
    data = meta.get('cover')
    img = cached_image(data)
    if img is not None:
        p.drawImage(QRectF(0, 0, w, h), cached_derived(data, 'crop', w, h, lambda: crop_fill(img, w, h)))
        return True
    g = QLinearGradient(0, 0, w * 0.4, h)
    base = qc(color)
    g.setColorAt(0, base.lighter(135))
    g.setColorAt(1, base.darker(160))
    p.fillRect(QRectF(0, 0, w, h), QBrush(g))
    return False


def draw_band(p, w, h, meta, o):
    _image_or_fallback(p, w, h, meta, o.get('bg') or '#2b2b2b')
    ink = qc(o.get('fg') or '#ffffff')
    uc = o.get('uppercase', True)
    inner_w = w * 0.84
    t_font, t_lines, _unused = fit_text(up(meta.get('title') or '', uc), o['sans'], inner_w, h * 0.16,
                                  w * 0.085, w * 0.035, line_gap=1.05, weight=QFont.Weight.Bold, max_lines=3)
    a_font, a_lines, _unused = fit_text((meta.get('authors') or '').upper(), o['sans'], inner_w, h * 0.05,
                                  w * 0.034, w * 0.02, spacing=8, weight=QFont.Weight.DemiBold, max_lines=2)
    ser = series_text(meta) if o.get('show_series') else ''
    s_font = mkfont(o['sans'], w * 0.026, italic=True)
    t_h = text_block_height(t_font, t_lines, 1.05)
    a_h = text_block_height(a_font, a_lines, 1.15)
    s_h = (w * 0.026 * 1.6) if ser else 0
    gap = h * 0.018
    pad = h * 0.035
    band_h = max(h * 0.15, t_h + gap + a_h + s_h + 2 * pad)
    pos = o.get('band_pos', 'bottom')
    if pos == 'top':
        y0 = h * 0.05
    elif pos == 'center':
        y0 = (h - band_h) / 2
    else:
        y0 = h * 0.95 - band_h
    band = QRectF(w * 0.04, y0, w * 0.92, band_h)
    c = qc(o.get('accent') or '#000000', 255 * max(0, min(100, int(o.get('opacity', 65)))) / 100)
    p.fillRect(band, c)
    y = band.top() + (band.height() - (s_h + t_h + gap + a_h)) / 2
    if ser:
        draw_lines(p, s_font, [ser], QRectF(band.left(), y, band.width(), s_h), QBrush(ink))
        y += s_h
    y = draw_lines(p, t_font, t_lines, QRectF((w - inner_w) / 2, y, inner_w, t_h), QBrush(ink), line_gap=1.05)
    draw_lines(p, a_font, a_lines, QRectF((w - inner_w) / 2, y + gap, inner_w, a_h), QBrush(ink), line_gap=1.15)


def draw_editorial(p, w, h, meta, o):
    _image_or_fallback(p, w, h, meta, o.get('bg') or '#2a3036')
    strip = qc(o.get('accent') or '#111111')
    ink = qc(o.get('fg') or '#ffffff')
    ink2 = qc(o.get('fg2') or o.get('fg') or '#ffffff')
    sw, th = w * 0.075, h * 0.06
    # leve oscurecido arriba para que el texto se lea sobre cualquier imagen
    g = QLinearGradient(0, th, 0, h * 0.45)
    g.setColorAt(0, QColor(0, 0, 0, 0 if is_dark(o.get('fg') or '#ffffff') else 110))
    g.setColorAt(1, QColor(0, 0, 0, 0))
    p.fillRect(QRectF(0, th, w, h * 0.4), QBrush(g))
    p.fillRect(QRectF(0, 0, w, th), strip)
    p.fillRect(QRectF(0, 0, sw, h), strip)
    top = (o.get('top_text') or '').strip()
    if top:
        tf, tl, _unused = fit_text(top.upper(), o['sans'], w * 0.6, th * 0.5, th * 0.42, th * 0.2,
                             weight=QFont.Weight.DemiBold, spacing=14, max_lines=1, balance=False)
        draw_lines(p, tf, tl, QRectF(sw + w * 0.035, 0, w * 0.6, th), QBrush(ink), align='left', valign='center')
    coll = (o.get('collection') or '').strip()
    if coll:
        p.save()
        p.translate(sw / 2, h - h * 0.03)
        p.rotate(-90)
        cf, cl, _unused = fit_text(coll, o['serif'], h * 0.5, sw * 0.7, sw * 0.48, sw * 0.18,
                             max_lines=1, balance=False)
        draw_lines(p, cf, cl, QRectF(0, -sw / 2, h * 0.5, sw), QBrush(ink2), align='left', valign='center')
        p.restore()
    x0 = sw + w * 0.05
    box_w = w - x0 - w * 0.06
    uc = o.get('uppercase', False)
    shadow = (QColor(0, 0, 0, 120), w * 0.002, w * 0.003) if not is_dark(o.get('fg') or '#ffffff') else None
    a_font, a_lines, _unused = fit_text(meta.get('authors') or '', o['serif'], box_w, h * 0.13, w * 0.085, w * 0.04,
                                  line_gap=1.05, balance=False, max_lines=2)
    t_font, t_lines, _unused = fit_text(up(meta.get('title') or '', uc), o['serif'], box_w, h * 0.15, w * 0.068,
                                  w * 0.032, line_gap=1.08, balance=False, max_lines=3)
    blocks = [(a_font, a_lines, 1.05), (t_font, t_lines, 1.08)]
    if not o.get('author_first', True):
        blocks.reverse()
    y = th + h * 0.035
    for f, lines, lg in blocks:
        if not lines:
            continue
        hh = text_block_height(f, lines, lg)
        y = draw_lines(p, f, lines, QRectF(x0, y, box_w, hh), QBrush(ink), align='left', line_gap=lg,
                       shadow=shadow) + h * 0.012
    ser = series_text(meta) if o.get('show_series') else ''
    if ser:
        sf = mkfont(o['serif'], w * 0.03, italic=True)
        draw_lines(p, sf, [ser], QRectF(x0, y + h * 0.005, box_w, w * 0.05), QBrush(ink), align='left',
                   shadow=shadow)


def draw_framed(p, w, h, meta, o):
    ''' Fondo pálido, autor arriba con filete, título grande (cursiva), subtítulo,
    ilustración enmarcada en la mitad de abajo y la colección al pie. '''
    bg = o.get('bg') or '#ecdcd8'
    paper(p, w, h, bg, seed=11)
    ink = qc(o.get('fg') or '#1a1a1a')
    m = w * 0.09
    inner = w - 2 * m
    # autor
    a_font, a_lines, _unused = fit_text((meta.get('authors') or '').upper(), o['sans'], inner, h * 0.045,
                                        w * 0.04, w * 0.022, spacing=10, max_lines=1, balance=False)
    y = draw_lines(p, a_font, a_lines, QRectF(m, h * 0.065, inner, h * 0.05), QBrush(ink), valign='center')
    rule_y = h * 0.125
    p.setPen(QPen(ink, max(1.0, w * 0.0022)))
    p.drawLine(QPointF(m, rule_y), QPointF(w - m, rule_y))
    # título
    uc = o.get('uppercase', False)
    t_font, t_lines, _unused = fit_text(up(meta.get('title') or '', uc), o['serif'], inner, h * 0.19, w * 0.105,
                                        w * 0.04, line_gap=1.08, bold=True, italic=bool(o.get('italic_title', True)))
    t_h = text_block_height(t_font, t_lines, 1.08)
    sub = format_text(o.get('subtitle') or '', meta).strip()
    ser = series_text(meta) if o.get('show_series') else ''
    s_px = w * 0.03
    extra = [x for x in (sub, ser) if x]
    block = t_h + len(extra) * s_px * 1.7
    y = rule_y + h * 0.025 + max(0, (h * 0.27 - block) / 2)
    y = draw_lines(p, t_font, t_lines, QRectF(m, y, inner, t_h), QBrush(ink), line_gap=1.08)
    for txt in extra:
        sf, sl, _unused = fit_text(txt, o['sans'], inner, s_px * 1.5, s_px, s_px * 0.6, max_lines=1, balance=False)
        y = draw_lines(p, sf, sl, QRectF(m, y + s_px * 0.5, inner, s_px * 1.3), QBrush(ink), valign='center')
    # ilustración
    box = QRectF(m, h * 0.455, inner, h * 0.335)
    data = meta.get('cover')
    img = cached_image(data)
    if img is not None:
        p.drawImage(box, cached_derived(data, 'framed', box.width(), box.height(),
                                        lambda: crop_fill(img, box.width(), box.height())))
    else:
        c = qc(bg).darker(118)
        p.fillRect(box, c)
        _rosette(p, box.center().x(), box.center().y(), box.height() * 0.3, QBrush(qc(bg).darker(140)))
    # pie: emblema sencillo y colección
    coll = (o.get('collection') or '').strip()
    cy = h * 0.865
    r = w * 0.022
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(ink)
    p.drawPolygon(QPolygonF([QPointF(w / 2, cy - r), QPointF(w / 2 + r, cy + r * 0.8),
                             QPointF(w / 2 - r, cy + r * 0.8)]))
    if coll:
        cf, cl, _unused = fit_text(coll, o['sans'], inner, h * 0.03, w * 0.03, w * 0.018, max_lines=1,
                                   balance=False)
        draw_lines(p, cf, cl, QRectF(m, cy + r * 1.4, inner, h * 0.04), QBrush(ink), valign='center')


def round_corners(img, radius_frac, background=None, spine_frac=0.25):
    ''' Recorta la portada con esquinas redondeadas (las del lomo, a la izquierda, más chicas).
    background=None deja el fondo transparente; si no, lo rellena con ese color. '''
    w, h = img.width(), img.height()
    rr = max(1.0, w * radius_frac)
    rl = max(0.5, rr * spine_frac)
    out = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    out.fill(QColor(0, 0, 0, 0) if background is None else qc(background))
    path = QPainterPath()
    path.moveTo(rl, 0)
    path.lineTo(w - rr, 0)
    path.arcTo(QRectF(w - 2 * rr, 0, 2 * rr, 2 * rr), 90, -90)
    path.lineTo(w, h - rr)
    path.arcTo(QRectF(w - 2 * rr, h - 2 * rr, 2 * rr, 2 * rr), 0, -90)
    path.lineTo(rl, h)
    path.arcTo(QRectF(0, h - 2 * rl, 2 * rl, 2 * rl), 270, -90)
    path.lineTo(0, rl)
    path.arcTo(QRectF(0, 0, 2 * rl, 2 * rl), 180, -90)
    path.closeSubpath()
    p = QPainter(out)
    p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
    p.setClipPath(path)
    p.drawImage(0, 0, img)
    p.end()
    return out


RIBBON_A1, RIBBON_BW = 0.17, 0.095
CORNERS = {
    # esquina: (función que lleva coordenadas de la esquina inferior derecha a esta esquina, ángulo del texto)
    'br': (lambda w, h, x, y: (x, y), -45),
    'bl': (lambda w, h, x, y: (w - x, y), 45),
    'tr': (lambda w, h, x, y: (x, h - y), 45),
    'tl': (lambda w, h, x, y: (w - x, h - y), -45),
}


def _ribbon(p, w, h, text, pos, color, ink, sans):
    f, angle = CORNERS.get(pos, CORNERS['br'])
    a1, bw = w * RIBBON_A1, w * RIBBON_BW
    a2 = a1 + bw * math.sqrt(2)
    pts = [QPointF(*f(w, h, x, y)) for x, y in ((w - a2, h), (w - a1, h), (w, h - a1), (w, h - a2))]
    p.save()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(0, 0, 0, 90))
    p.drawPolygon(QPolygonF([QPointF(pt.x() + w * 0.004, pt.y() + w * 0.006) for pt in pts]))
    p.setBrush(qc(color))
    p.drawPolygon(QPolygonF(pts))
    # filetes claros en los bordes de la cinta
    p.setPen(QPen(QColor(255, 255, 255, 70), max(1.0, w * 0.002)))
    for (x0, y0), (x1, y1) in (((w - a2 + w * 0.006, h), (w, h - a2 + w * 0.006)),
                               ((w - a1 - w * 0.006, h), (w, h - a1 - w * 0.006))):
        p.drawLine(QPointF(*f(w, h, x0, y0)), QPointF(*f(w, h, x1, y1)))
    am = (a1 + a2) / 2
    cx, cy = f(w, h, w - am / 2, h - am / 2)
    p.translate(cx, cy)
    p.rotate(angle)
    span = am * math.sqrt(2) * 0.72
    tf, tl, _unused = fit_text(text, sans, span, bw * 0.62, bw * 0.5, bw * 0.22, weight=QFont.Weight.DemiBold,
                               max_lines=1, balance=False)
    draw_lines(p, tf, tl, QRectF(-span / 2, -bw / 2, span, bw), QBrush(qc(ink)), valign='center')
    p.restore()


SEAL_POS = {'bc': (0.5, 0.9), 'bl': (0.14, 0.9), 'br': (0.86, 0.9), 'tc': (0.5, 0.1), 'tr': (0.86, 0.1),
            'tl': (0.14, 0.1)}
_LOGO_DATA = {}


def _logo_image(path):
    # Guarda los bytes por ruta para que cached_image no vuelva a decodificar en cada vista previa
    try:
        mtime = os.path.getmtime(path)
    except OSError:
        return None
    entry = _LOGO_DATA.get(path)
    if entry is None or entry[0] != mtime:
        try:
            with open(path, 'rb') as fh:
                entry = (mtime, fh.read())
        except OSError:
            return None
        _LOGO_DATA[path] = entry
    return cached_image(entry[1])


AUTO_SPOTS = [(0.5, 0.9), (0.15, 0.9), (0.85, 0.9), (0.5, 0.1), (0.15, 0.1), (0.85, 0.1),
              (0.15, 0.76), (0.85, 0.76), (0.5, 0.78)]
CORNER_ORDER = ['br', 'bl', 'tr', 'tl']


def luminance_grid(img, gw, gh):
    ''' Imagen reducida a una grilla de grises (mismo recorte que la portada). '''
    try:
        g = crop_fill(img, gw, gh).convertToFormat(QImage.Format.Format_Grayscale8)
        bpl, rows, cols = g.bytesPerLine(), g.height(), g.width()
        ptr = g.constBits()
        try:
            ptr.setsize(bpl * rows)
            raw = bytes(ptr)
        except AttributeError:
            raw = ptr.asstring(bpl * rows)
        if len(raw) < bpl * rows or cols < 2 or rows < 2:
            return None
        return [[raw[y * bpl + x] for x in range(cols)] for y in range(rows)]
    except Exception:
        return None


def region_stats(grid, fx0, fy0, fx1, fy1):
    ''' Detalle y brillo medio de una zona (en fracciones de la portada). El detalle es el promedio
    del 25 % de celdas con más bordes: así las letras finas no se diluyen en el resto de la zona. '''
    gh, gw = len(grid), len(grid[0])
    x0 = min(gw - 2, max(0, int(fx0 * gw)))
    x1 = min(gw - 1, max(x0 + 1, int(round(fx1 * gw))))
    y0 = min(gh - 2, max(0, int(fy0 * gh)))
    y1 = min(gh - 1, max(y0 + 1, int(round(fy1 * gh))))
    vals, lum = [], 0
    for y in range(y0, y1):
        row, nxt = grid[y], grid[y + 1]
        for x in range(x0, x1):
            v = row[x]
            vals.append(abs(v - row[x + 1]) + abs(v - nxt[x]))
            lum += v
    if not vals:
        return 0.0, 128.0
    vals.sort(reverse=True)
    top = vals[:max(1, len(vals) // 4)]
    return sum(top) / len(top), lum / len(vals)


def corner_box(pos, w, h):
    s = (RIBBON_A1 + RIBBON_BW * math.sqrt(2)) * w
    fx, fy = s / w, s / h
    return {'br': (1 - fx, 1 - fy, 1, 1), 'bl': (0, 1 - fy, fx, 1),
            'tr': (1 - fx, 0, 1, fy), 'tl': (0, 0, fx, fy)}[pos]


def best_corner(grid, w, h):
    best, best_score = 'br', None
    for i, pos in enumerate(CORNER_ORDER):
        score = region_stats(grid, *corner_box(pos, w, h))[0] + i * 2.0   # leve preferencia por abajo a la derecha
        if best_score is None or score < best_score:
            best, best_score = pos, score
    return best


def tinted(img, color):
    out = QImage(img.width(), img.height(), QImage.Format.Format_ARGB32_Premultiplied)
    out.fill(QColor(0, 0, 0, 0))
    tp = QPainter(out)
    tp.drawImage(0, 0, img)
    tp.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    tp.fillRect(QRectF(0, 0, img.width(), img.height()), qc(color))
    tp.end()
    return out


def _seal(p, w, h, o, cx, cy, ink, tint):
    path = (o.get('logo_path') or '').strip()
    logo = _logo_image(path) if path else None
    if logo is not None and logo.width() > 0:
        if tint:
            logo = tinted(logo, ink)
        lw = w * float(o.get('logo_size') or 14) / 100
        lh = lw * logo.height() / logo.width()
        p.drawImage(QRectF(cx - lw / 2, cy - lh / 2, lw, lh), logo)
        return
    text = (o.get('seal_text') or '').strip()
    if not text:
        return
    r = w * float(o.get('logo_size') or 14) / 200
    ink = qc(ink)
    dark_ink = is_dark(ink.name())
    shadow_col = QColor(255, 255, 255, 90) if dark_ink else QColor(0, 0, 0, 90)
    p.save()
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(shadow_col, r * 0.11))
    p.drawEllipse(QPointF(cx + r * 0.04, cy + r * 0.06), r, r)
    p.setPen(QPen(ink, r * 0.09))
    p.drawEllipse(QPointF(cx, cy), r, r)
    p.setPen(QPen(ink, r * 0.03))
    p.drawEllipse(QPointF(cx, cy), r * 0.8, r * 0.8)
    p.restore()
    tf, tl, _unused = fit_text(text, o['sans'], r * 1.25, r * 0.9, r * 0.75, r * 0.25,
                               weight=QFont.Weight.Bold, max_lines=2)
    sc = QColor(255, 255, 255, 100) if dark_ink else QColor(0, 0, 0, 110)
    draw_lines(p, tf, tl, QRectF(cx - r, cy - r, 2 * r, 2 * r), QBrush(ink), valign='center',
               shadow=(sc, r * 0.04, r * 0.06))


def render_exlibris(o, width=1200, height=1800):
    ''' Hoja ex libris: fondo blanco, el sello grande al centro y la cinta en su esquina. '''
    w, h = float(width), float(height)
    img = QImage(int(width), int(height), QImage.Format.Format_RGB32)
    img.fill(QColor('#ffffff'))
    p = QPainter(img)
    try:
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing |
                         QPainter.RenderHint.SmoothPixmapTransform)
        marks = o.get('marks', 'both')
        seal_ink = o.get('fg2') or '#1b1b1b'
        light = not is_dark(seal_ink)
        if light:                      # un sello blanco no se vería sobre la hoja blanca
            seal_ink = '#1b1b1b'
        if marks in ('seal', 'both'):
            big = dict(o, logo_size=min(60, float(o.get('logo_size') or 14) * 2.6))
            _seal(p, w, h, big, w / 2, h * 0.44, seal_ink, light)
        text = (o.get('ribbon_text') or '').strip()
        if text and marks in ('ribbon', 'both'):
            pos = o.get('ribbon_pos', 'br')
            _ribbon(p, w, h, text, 'br' if pos == 'auto' else pos, o.get('accent') or '#2f6fd6',
                    o.get('fg') or '#ffffff', o['sans'])
    finally:
        p.end()
    return img


def draw_stamp(p, w, h, meta, o):
    img = cached_image(meta.get('cover'))
    if not _image_or_fallback(p, w, h, meta, o.get('bg') or '#2a3036'):
        box = QRectF(w * 0.1, h * 0.2, w * 0.8, h * 0.45)
        tf, tl, _unused = fit_text(meta.get('title') or '', o['serif'], box.width(), box.height() * 0.65,
                                   w * 0.1, w * 0.04, line_gap=1.05)
        y = draw_lines(p, tf, tl, box, QBrush(QColor('#ffffff')), line_gap=1.05)
        af, al, _unused = fit_text((meta.get('authors') or '').upper(), o['sans'], box.width(), h * 0.06,
                                   w * 0.04, w * 0.02, spacing=12, max_lines=2)
        draw_lines(p, af, al, QRectF(box.left(), y + h * 0.04, box.width(), h * 0.08), QBrush(QColor('#ffffff')))
        img = None
    rpos, spos = o.get('ribbon_pos', 'br'), o.get('seal_pos', 'bc')
    auto_color = bool(o.get('auto_color'))
    grid = None
    if img is not None and (rpos == 'auto' or spos == 'auto' or auto_color):
        gh = max(32, int(round(64 * h / w)))
        grid = cached_derived(meta.get('cover'), 'grid', 64, gh, lambda: luminance_grid(img, 64, gh))
    marks = o.get('marks', 'both')
    ribbon_text = (o.get('ribbon_text') or '').strip() if marks in ('ribbon', 'both') else ''
    seal_on = marks in ('seal', 'both')
    if rpos == 'auto':
        rpos = best_corner(grid, w, h) if grid else 'br'

    # posición del sello: clic del usuario en este libro > automática > fija
    r = float(o.get('logo_size') or 14) / 200          # radio, en fracción del ancho
    rfy = r * w / h
    if meta.get('seal_xy'):
        sx, sy = meta['seal_xy']
    elif spos == 'auto' and grid:
        cbox = corner_box(rpos, w, h) if ribbon_text else None
        best, best_score = AUTO_SPOTS[0], None
        for i, (fx, fy) in enumerate(AUTO_SPOTS):
            if cbox and (cbox[0] - r <= fx <= cbox[2] + r) and (cbox[1] - rfy <= fy <= cbox[3] + rfy):
                continue   # no encimar el sello con la cinta
            score = region_stats(grid, fx - r * 1.5, fy - rfy * 1.5, fx + r * 1.5, fy + rfy * 1.5)[0] + i * 1.5
            if best_score is None or score < best_score:
                best, best_score = (fx, fy), score
        sx, sy = best
    else:
        sx, sy = SEAL_POS.get(spos, SEAL_POS['bc'])
    sx = min(1 - r, max(r, sx))
    sy = min(1 - rfy, max(rfy, sy))
    ink = o.get('fg2') or '#ffffff'
    tint = False
    if auto_color and grid:
        lum = region_stats(grid, sx - r, sy - rfy, sx + r, sy + rfy)[1]
        ink, tint = ('#1b1b1b' if lum > 150 else '#ffffff'), True
    if seal_on:
        _seal(p, w, h, o, sx * w, sy * h, ink, tint)
    if ribbon_text:
        _ribbon(p, w, h, ribbon_text, rpos, o.get('accent') or '#2f6fd6', o.get('fg') or '#ffffff', o['sans'])


# Efecto tapa dura: bandas de degradado (posición relativa al ancho, paradas RGBA).
# Dibujo propio: borde del lomo, brillo, bisagra (canal) y sombra suave.
HINGE_BANDS = [
    (0.000, 0.014, [(0.0, (0, 0, 0, 120)), (1.0, (0, 0, 0, 0))]),
    (0.010, 0.030, [(0.0, (255, 255, 255, 0)), (0.5, (255, 255, 255, 42)), (1.0, (255, 255, 255, 0))]),
    (0.026, 0.044, [(0.0, (0, 0, 0, 0)), (1.0, (0, 0, 0, 60))]),
    (0.044, 0.058, [(0.0, (0, 0, 0, 60)), (0.45, (0, 0, 0, 105)), (1.0, (0, 0, 0, 25))]),
    (0.054, 0.074, [(0.0, (255, 255, 255, 0)), (0.45, (255, 255, 255, 50)), (1.0, (255, 255, 255, 0))]),
    (0.072, 0.135, [(0.0, (0, 0, 0, 42)), (1.0, (0, 0, 0, 0))]),
    (0.990, 1.000, [(0.0, (0, 0, 0, 0)), (1.0, (0, 0, 0, 90))]),
]
EDGE_BANDS = [  # arriba y abajo (posición relativa al alto)
    (0.000, 0.006, [(0.0, (0, 0, 0, 70)), (1.0, (0, 0, 0, 0))]),
    (0.994, 1.000, [(0.0, (0, 0, 0, 0)), (1.0, (0, 0, 0, 70))]),
]
HC_STRENGTH = {'soft': 0.6, 'normal': 1.0, 'strong': 1.5}


def draw_hardcover(p, w, h, strength='normal', rtl=False):
    k = HC_STRENGTH.get(strength, 1.0)
    p.save()
    if rtl:
        p.translate(w, 0)
        p.scale(-1, 1)
    for x0, x1, stops in HINGE_BANDS:
        g = QLinearGradient(x0 * w, 0, x1 * w, 0)
        for pos, (r, gg, b, a) in stops:
            g.setColorAt(pos, QColor(r, gg, b, int(min(255, a * k))))
        p.fillRect(QRectF(x0 * w, 0, (x1 - x0) * w + 0.5, h), QBrush(g))
    for y0, y1, stops in EDGE_BANDS:
        g = QLinearGradient(0, y0 * h, 0, y1 * h)
        for pos, (r, gg, b, a) in stops:
            g.setColorAt(pos, QColor(r, gg, b, int(min(255, a * k))))
        p.fillRect(QRectF(0, y0 * h, w, (y1 - y0) * h + 0.5), QBrush(g))
    # brillo diagonal muy leve
    g = QLinearGradient(0, 0, w, h)
    g.setColorAt(0.0, QColor(255, 255, 255, 0))
    g.setColorAt(0.35, QColor(255, 255, 255, int(16 * k)))
    g.setColorAt(0.6, QColor(255, 255, 255, 0))
    p.fillRect(QRectF(0, 0, w, h), QBrush(g))
    p.restore()


_IMG_CACHE = {}
_DERIVED = {}


def cached_image(data):
    ''' Decodifica una sola vez cada imagen (se guarda junto con sus bytes para no confundirlas). '''
    if not data:
        return None
    key = (id(data), len(data))
    entry = _IMG_CACHE.get(key)
    if entry is None or entry[0] is not data:
        if len(_IMG_CACHE) > 16:
            _IMG_CACHE.clear()
            _DERIVED.clear()
        entry = (data, load_image(data))
        _IMG_CACHE[key] = entry
    return entry[1]


def cached_derived(data, kind, w, h, make):
    ''' Resultados calculados a partir de una imagen (recortes, grillas), guardados por tamaño. '''
    key = (id(data), len(data), kind, int(w), int(h))
    entry = _DERIVED.get(key)
    if entry is None or entry[0] is not data:
        if len(_DERIVED) > 40:
            _DERIVED.clear()
        entry = (data, make())
        _DERIVED[key] = entry
    return entry[1]


def _fit_draw(p, img, target, mode):
    ''' Dibuja img en target: 'crop' recorta para llenar, 'stretch' estira, 'fit' encaja entera. '''
    iw, ih = img.width(), img.height()
    if iw <= 0 or ih <= 0:
        return
    if mode == 'stretch':
        p.drawImage(target, img)
        return
    sc = (max if mode == 'crop' else min)(target.width() / iw, target.height() / ih)
    dw, dh = iw * sc, ih * sc
    p.drawImage(QRectF(target.left() + (target.width() - dw) / 2, target.top() + (target.height() - dh) / 2,
                       dw, dh), img)


SPANISH_FIELDS = {'{titulo}': '{title}', '{autor}': '{authors}', '{serie}': '{series}',
                  '{numero}': '{series_index}'}


def format_text(value, meta):
    ''' Textos libres: acepta {titulo}/{autor}/{serie}/{numero} y, dentro de calibre,
    todo el lenguaje de plantillas de calibre ({tags}, {#columna}, {publisher}…). '''
    for es, en in SPANISH_FIELDS.items():
        value = value.replace(es, en)
    if '{' not in value:
        return value
    fmt = meta.get('format')
    if callable(fmt):
        try:
            return fmt(value)
        except Exception:
            pass
    simple = {'{title}': meta.get('title') or '', '{authors}': meta.get('authors') or '',
              '{author}': meta.get('authors') or '', '{series}': meta.get('series') or '',
              '{series_index}': series_number(meta)}
    for k, v in simple.items():
        value = value.replace(k, v)
    return value


def _custom_text(zone_key, z, meta):
    if zone_key == 'title':
        return meta.get('title') or ''
    if zone_key == 'author':
        return meta.get('authors') or ''
    if zone_key == 'series':
        if not meta.get('series'):
            return ''
        return format_text(z['value'], meta) if z.get('value') else series_text(meta)
    return format_text(z.get('value') or '', meta)


def draw_custom(p, w, h, meta, o):
    tpl = o.get('_tpl')
    serif, sans = default_fonts()
    if not tpl:
        paper(p, w, h, '#efefef')
        f = mkfont(sans, w * 0.04)
        draw_lines(p, f, [_('No templates.'), _('Use “New…” to create one.')],
                   QRectF(w * 0.08, 0, w * 0.84, h), QBrush(QColor('#555555')), valign='center', line_gap=1.5)
        return
    p.fillRect(QRectF(0, 0, w, h), qc(tpl.get('bg') or '#ffffff'))
    zones = tpl.get('zones') or {}
    cz = zones.get('cover') or {}

    def zrect(z):
        x, y, zw, zh = (list(z.get('rect') or [0, 0, 1, 1]) + [0, 0, 1, 1])[:4]
        return QRectF(x * w, y * h, zw * w, zh * h)

    bg = cached_image(tpl.get('_image_data'))
    from_tpl = cz.get('source') == 'image'

    def draw_cover_zone():
        r = zrect(cz)
        img = bg if from_tpl else cached_image(meta.get('cover'))
        if img is None or r.width() < 2 or r.height() < 2:
            return
        tone = cz.get('tone', 'sepia')
        if from_tpl:
            path = QPainterPath()
            if cz.get('shape') == 'oval':
                path.addEllipse(r)
            else:
                path.addRect(r)
            p.save()
            p.setClipPath(path)
            _fit_draw(p, img, r, 'fit')
            p.restore()
            return
        if tone == 'sepia':
            pic = toned_image(img, r.width(), r.height(), QBrush(QColor('#e3cfa8')), '#ffffff',
                              mode='multiply', contrast=0.5)
        elif tone == 'gray':
            pic = toned_image(img, r.width(), r.height(), QBrush(QColor('#ffffff')), '#ffffff', mode='multiply')
        else:
            pic = crop_fill(img, r.width(), r.height())
        path = QPainterPath()
        if cz.get('shape') == 'oval':
            path.addEllipse(r)
        else:
            path.addRect(r)
        p.save()
        p.setClipPath(path)
        p.drawImage(r, pic)
        p.restore()
        if cz.get('border'):
            p.save()
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(qc(cz['border']), max(1.0, w * float(cz.get('border_width') or 0.6) / 100)))
            p.drawPath(path)
            p.restore()

    cover_on = cz.get('enabled') and (bg is not None if from_tpl else meta.get('cover'))
    if cover_on and cz.get('below'):
        draw_cover_zone()
    if bg is not None and tpl.get('image_as_bg', True):
        _fit_draw(p, bg, QRectF(0, 0, w, h), tpl.get('fit', 'crop'))
    if cover_on and not cz.get('below'):
        draw_cover_zone()
    fw = float(tpl.get('frame_width') or 0) * w
    if fw > 0:
        p.save()
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(qc(tpl.get('frame_color') or '#000000'), fw))
        p.drawRect(QRectF(fw / 2, fw / 2, w - fw, h - fw))
        p.restore()

    for key in ('series', 'title', 'author', 'text'):
        z = zones.get(key) or {}
        if not z.get('enabled'):
            continue
        text = _custom_text(key, z, meta)
        if not text.strip():
            continue
        if z.get('uppercase'):
            text = text.upper()
        r = zrect(z)
        family = z.get('font') or (serif if key in ('title', 'series') else sans)
        max_px = max(4.0, w * float(z.get('size') or 5) / 100)
        f, lines, _unused = fit_text(text, family, r.width(), r.height(), max_px, max(4.0, max_px * 0.35),
                               line_gap=1.12, bold=bool(z.get('bold')), italic=bool(z.get('italic')),
                               spacing=int(z.get('spacing') or 0))
        shadow = (QColor(0, 0, 0, 110), w * 0.002, w * 0.0025) if z.get('shadow') else None
        draw_lines(p, f, lines, r, QBrush(qc(z.get('color') or '#000000')), align=z.get('align', 'center'),
                   valign=z.get('valign', 'center'), line_gap=1.12, shadow=shadow)


RENDERERS = {
    'clothbound': draw_clothbound,
    'trimband': draw_trimband,
    'modern': draw_modern,
    'monarch': draw_monarch,
    'collector': draw_collector,
    'band': draw_band,
    'editorial': draw_editorial,
    'stamp': draw_stamp,
    'framed': draw_framed,
    'custom': draw_custom,
}


def render_cover(style, meta, opts, width, height, finish=None):
    width, height = int(width), int(height)
    img = QImage(width, height, QImage.Format.Format_RGB32)
    img.fill(QColor('white'))
    p = QPainter(img)
    try:
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing |
                         QPainter.RenderHint.SmoothPixmapTransform)
        RENDERERS.get(style, draw_clothbound)(p, float(width), float(height), meta, opts)
        if finish and finish.get('hardcover'):
            draw_hardcover(p, float(width), float(height), finish.get('strength', 'normal'),
                           bool(finish.get('rtl')))
    finally:
        p.end()
    return img


def image_to_png(img):
    ba = QByteArray()
    buf = QBuffer(ba)
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, 'PNG')
    buf.close()
    return bytes(ba.data())


def image_to_jpeg(img, quality=94):
    ba = QByteArray()
    buf = QBuffer(ba)
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, 'JPEG', quality)
    buf.close()
    return bytes(ba.data())
