#!/usr/bin/env python
# -*- coding: utf-8 -*-
# Presentación como libro 3D: toma la portada ya generada y la convierte en un
# libro de tapa dura en perspectiva, con el motor de "3D Cover" (book3d.py).

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

from io import BytesIO

from calibre_plugins.cover_styles.book3d import render_book, classic_spine_texture

SPINES = ['classic', 'title', 'stretch', 'plain']


def grid_background_color():
    ''' Color de fondo de la cuadrícula de portadas de calibre (tema actual). '''
    try:
        from calibre.gui2 import resolve_grid_color, is_dark_theme
        c = resolve_grid_color(for_dark=is_dark_theme())
        return tuple(int(x) for x in c[:3])
    except Exception:
        pass
    try:
        from calibre.gui2 import gprefs
        c = gprefs.get('cover_grid_color', None)
        if c:
            return tuple(int(x) for x in c[:3])
    except Exception:
        pass
    return (80, 80, 80)


def _font_loader(bold=True):
    from PIL import ImageFont
    name = 'LiberationSerif-Bold.ttf' if bold else 'LiberationSerif-Regular.ttf'
    candidates = []
    try:
        import builtins
        candidates.append(builtins.P('fonts/liberation/' + name))
    except Exception:
        pass
    candidates += [name, 'DejaVuSerif-Bold.ttf' if bold else 'DejaVuSerif.ttf',
                   'georgiab.ttf' if bold else 'georgia.ttf', 'timesbd.ttf' if bold else 'times.ttf',
                   '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf']

    def load(size):
        for c in candidates:
            try:
                return ImageFont.truetype(c, int(size))
            except Exception:
                continue
        try:
            return ImageFont.load_default(int(size))
        except TypeError:
            return ImageFont.load_default()
    return load


def _edge_color(cover_rgb):
    ''' Color medio del borde izquierdo de la portada: buen color para la tela del lomo. '''
    from PIL import Image
    strip = cover_rgb.crop((0, 0, max(2, cover_rgb.width // 20), cover_rgb.height))
    return strip.resize((1, 1), Image.BOX).getpixel((0, 0))[:3]


def _darker(c, k):
    return tuple(max(0, min(255, round(v * k))) for v in c[:3])


def _title_spine(sw, h, base, title, author, load):
    ''' Lomo liso con el título arriba y el autor abajo, escritos de arriba hacia abajo. '''
    from PIL import Image, ImageDraw
    tex = Image.new('RGB', (h, sw), tuple(base))   # horizontal; al final se gira
    d = ImageDraw.Draw(tex)
    lum = 0.299 * base[0] + 0.587 * base[1] + 0.114 * base[2]
    ink = (245, 240, 228) if lum < 140 else (25, 22, 20)
    pad = round(h * 0.05)

    def fit(text, max_len, size, min_size):
        size = max(min_size, int(size))
        font = load(size)
        while d.textlength(text, font=font) > max_len and size > min_size:
            size = max(min_size, int(size * 0.92))
            font = load(size)
        while text and d.textlength(text, font=font) > max_len:
            text = text[:-2].rstrip() + '…' if len(text) > 2 else ''
        return text, font
    t_text, t_font = fit((title or '').strip(), h * 0.62 - pad, sw * 0.42, max(6, sw * 0.18))
    a_text, a_font = fit((author or '').strip(), h * 0.30 - pad, sw * 0.30, max(6, sw * 0.15))
    if t_text:
        d.text((pad, sw / 2), t_text, font=t_font, fill=ink, anchor='lm')
    if a_text:
        d.text((h - pad, sw / 2), a_text, font=a_font, fill=ink, anchor='rm')
    return tex.rotate(-90, expand=True)


def _stretch_spine(cover_rgb, sw, h, rtl):
    ''' La franja del borde de la portada, estirada: la ilustración sigue por el lomo. '''
    from PIL import Image
    strip = max(2, cover_rgb.width // 25)
    box = (cover_rgb.width - strip, 0, cover_rgb.width, cover_rgb.height) if rtl else (0, 0, strip, cover_rgb.height)
    tex = cover_rgb.crop(box).resize((sw, h), Image.BICUBIC)
    if not rtl:
        tex = tex.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return tex


def make_book3d(cover_png, meta, opts):
    ''' cover_png: portada plana (PNG). Devuelve (bytes PNG, tiene_transparencia). '''
    from PIL import Image
    cover = Image.open(BytesIO(cover_png)).convert('RGBA')
    W, H = cover.size
    rgb = cover.convert('RGB')
    base = tuple(opts.get('spine_color') or ()) or _darker(_edge_color(rgb), 0.85)
    T = max(0.05, min(0.5, float(opts.get('thickness', 20)) / 100.0))
    sw = max(8, round(W * T))
    rtl = bool(opts.get('rtl'))
    spine = opts.get('spine', 'classic')
    title, author = meta.get('title') or '', meta.get('authors') or ''
    if spine == 'classic':
        tex = classic_spine_texture(sw, H, base, title, author, _font_loader(True))
    elif spine == 'title':
        tex = _title_spine(sw, H, base, title, author, _font_loader(True))
    elif spine == 'stretch':
        tex = _stretch_spine(rgb, sw, H, rtl)
    else:
        tex = Image.new('RGB', (sw, H), base)
    shadow = bool(opts.get('shadow', True))
    canvas = render_book(cover, tex, base, rtl=rtl, yaw=max(0.0, min(float(opts.get('angle', 30)), 60.0)),
                         pitch=max(0.0, min(float(opts.get('top', 20)), 40.0)) * 0.9, thickness=T,
                         shadow=shadow)
    # recorte ajustado al libro y su sombra
    alpha = canvas.split()[3].point(lambda a: 255 if a > 6 else 0)
    bbox = alpha.getbbox()
    if bbox:
        pad = max(2, round(W * (0.02 if shadow else 0.004)))
        bbox = (max(0, bbox[0] - pad), max(0, bbox[1] - pad),
                min(canvas.width, bbox[2] + pad), min(canvas.height, bbox[3] + pad))
        canvas = canvas.crop(bbox)
    bg = opts.get('background', 'grid')
    transparent = bg == 'transparent'
    if not transparent:
        col = grid_background_color() if bg == 'grid' else tuple(opts.get('background_color') or (255, 255, 255))
        back = Image.new('RGBA', canvas.size, tuple(col[:3]) + (255,))
        canvas = Image.alpha_composite(back, canvas).convert('RGB')
    buf = BytesIO()
    canvas.save(buf, format='PNG')
    return buf.getvalue(), transparent


def png_has_alpha(data):
    return data[:8] == b'\x89PNG\r\n\x1a\n' and len(data) > 25 and data[25] in (4, 6)


def set_cover_keep_alpha(db, bid, data):
    ''' Guarda la portada; si es un PNG con transparencia, lo escribe tal cual en
    cover.jpg (calibre reconoce el formato por el contenido), para que el fondo
    quede transparente en el panel de detalles. '''
    db.set_cover({bid: data})
    if not png_has_alpha(data):
        return
    import os
    with db.write_lock:
        path = db._field_for('path', bid)
        try:
            db.backend.set_cover(bid, path, data, no_processing=True)
        except TypeError:
            with open(os.path.join(db.backend.library_path, path, 'cover.jpg'), 'wb') as f:
                f.write(data)
        for cc in getattr(db, 'cover_caches', ()):
            try:
                cc.invalidate({bid: data})
            except Exception:
                pass
