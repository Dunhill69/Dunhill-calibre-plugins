# Tomado del complemento "3D Cover", del mismo autor (Dunhill).
"""Libro de tapa dura «realista»: el libro se modela en 3D (cartones, lomo
redondeado como medio cilindro y bloque de hojas con el corte delantero
cóncavo) y se proyecta en perspectiva. Así el lomo termina en un arco
arriba y abajo, y el canto superior muestra las hojas metidas entre los
cartones, como en un libro real."""

import math

from PIL import Image, ImageChops, ImageDraw, ImageFilter


# ---------------------------------------------------------------- geometría

class Camera:
    """Giro sobre el eje vertical (yaw, muestra el lomo), inclinación hacia
    abajo (pitch, muestra el canto superior) y perspectiva."""

    def __init__(self, yaw_deg, pitch_deg, focal, center, rtl=False):
        self.cy, self.sy = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
        self.cp, self.sp = math.cos(math.radians(pitch_deg)), math.sin(math.radians(pitch_deg))
        self.f = focal
        self.c = center
        self.mirror = -1 if rtl else 1

    def rot(self, p):
        x, y, z = p[0] - self.c[0], p[1] - self.c[1], p[2] - self.c[2]
        x *= self.mirror
        # yaw: el lado izquierdo (lomo, x < 0) gira hacia el observador
        x, z = x * self.cy + z * self.sy, -x * self.sy + z * self.cy
        # pitch: la cara de arriba (y = 0, y crece hacia abajo) mira al observador
        y, z = y * self.cp + z * self.sp, -y * self.sp + z * self.cp
        return x, y, z

    def proj(self, p):
        x, y, z = self.rot(p)
        k = self.f / (self.f - z)
        return x * k, y * k

    def normal(self, n):
        x, y, z = n
        x *= self.mirror
        x, z = x * self.cy + z * self.sy, -x * self.sy + z * self.cy
        y, z = y * self.cp + z * self.sp, -y * self.sp + z * self.cp
        return x, y, z


def _coeffs(dst, src):
    """Coeficientes de PIL para una transformación de perspectiva dst -> src."""
    m = []
    for (x, y), (u, v) in zip(dst, src):
        m.append([x, y, 1, 0, 0, 0, -u * x, -u * y, u])
        m.append([0, 0, 0, x, y, 1, -v * x, -v * y, v])
    n = 8
    for i in range(n):
        piv = max(range(i, n), key=lambda r: abs(m[r][i]))
        m[i], m[piv] = m[piv], m[i]
        if abs(m[i][i]) < 1e-12:
            return None
        d = m[i][i]
        m[i] = [v / d for v in m[i]]
        for r in range(n):
            if r != i and m[r][i]:
                c = m[r][i]
                m[r] = [a - c * b for a, b in zip(m[r], m[i])]
    return [m[r][n] for r in range(n)]


def _paste_quad(canvas, tex, quad, src_box=None, overlap=False):
    """Pega `tex` (o la parte src_box) deformada sobre el cuadrilátero `quad`
    (TL, TR, BR, BL en coordenadas del lienzo). Solo trabaja en el recuadro
    que ocupa, para que sea rápido aunque se llame muchas veces."""
    xs = [p[0] for p in quad]
    ys = [p[1] for p in quad]
    x0, y0 = max(0, int(math.floor(min(xs))) - 1), max(0, int(math.floor(min(ys))) - 1)
    x1, y1 = min(canvas.width, int(math.ceil(max(xs))) + 1), min(canvas.height, int(math.ceil(max(ys))) + 1)
    if x1 <= x0 or y1 <= y0:
        return
    if src_box is None:
        src_box = (0, 0, tex.width, tex.height)
    sx0, sy0, sx1, sy1 = src_box
    src = [(sx0, sy0), (sx1, sy0), (sx1, sy1), (sx0, sy1)]
    dst = [(x - x0, y - y0) for x, y in quad]
    k = _coeffs(dst, src)
    if k is None:
        return
    size = (x1 - x0, y1 - y0)
    part = tex.transform(size, Image.Transform.PERSPECTIVE, k, Image.BICUBIC)
    # máscara exacta del polígono (con suavizado) para que las franjas no dejen rendijas
    ss = 4
    m = Image.new('L', (size[0] * ss, size[1] * ss), 0)
    ImageDraw.Draw(m).polygon([(x * ss, y * ss) for x, y in dst], fill=255,
                              outline=255 if overlap else None, width=ss if overlap else 1)
    m = m.resize(size, Image.LANCZOS)
    if part.mode == 'RGBA':
        m = ImageChops.multiply(m, part.split()[3])
    region = canvas.crop((x0, y0, x1, y1))
    region.paste(part.convert('RGBA'), (0, 0), m)
    canvas.paste(region, (x0, y0))


def _poly(canvas, pts, fill, ss=4):
    """Polígono relleno con bordes suavizados."""
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, y0 = max(0, int(min(xs)) - 2), max(0, int(min(ys)) - 2)
    x1, y1 = min(canvas.width, int(max(xs)) + 3), min(canvas.height, int(max(ys)) + 3)
    if x1 <= x0 or y1 <= y0:
        return
    w, h = x1 - x0, y1 - y0
    m = Image.new('L', (w * ss, h * ss), 0)
    ImageDraw.Draw(m).polygon([((x - x0) * ss, (y - y0) * ss) for x, y in pts], fill=255)
    m = m.resize((w, h), Image.LANCZOS)
    col = Image.new('RGBA', (w, h), tuple(fill[:3]) + (255,))
    region = canvas.crop((x0, y0, x1, y1))
    region.paste(col, (0, 0), m)
    canvas.paste(region, (x0, y0))


def _mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _scale(c, k, add=0):
    return tuple(max(0, min(255, round(v * k + add))) for v in c[:3])


# ------------------------------------------------------------- lomo clásico

GOLD = (196, 160, 92)
GOLD_DARK = (120, 92, 44)


def classic_spine_texture(sw, h, base, title='', author='', fonts=None):
    """Lomo clásico, de arriba a abajo: nervios en relieve con filetes
    dorados, y el título y el autor en dorado entre los nervios.
    x = 0 es el borde junto a la contratapa, x = sw el de la portada."""
    tex = Image.new('RGB', (sw, h), tuple(base[:3]))
    d = ImageDraw.Draw(tex)
    # Bandas: 5 nervios repartidos como en una encuadernación clásica
    pos = [0.075, 0.24, 0.40, 0.56, 0.72, 0.885]
    band_h = max(3, round(h * 0.016))
    light = _scale(base, 1.55, 25)
    dark = _scale(base, 0.45)
    gw = max(1, round(h * 0.0018))
    for p in pos:
        yc = round(h * p)
        y0, y1 = yc - band_h // 2, yc + band_h // 2
        # relieve: luz arriba, sombra abajo
        for y in range(y0, y1 + 1):
            t = (y - y0) / max(1, y1 - y0)
            col = _mix(light, dark, t) if t > 0.15 else light
            d.line([(0, y), (sw, y)], fill=col)
        d.line([(0, y0 - 1), (sw, y0 - 1)], fill=dark)
        # filetes dorados a ambos lados del nervio
        for off in (-(band_h // 2) - 3 * gw, band_h // 2 + 3 * gw):
            d.line([(0, yc + off), (sw, yc + off)], fill=GOLD, width=gw)
    # Florones (rombos) en los entrenervios sin texto
    def fleuron(yc):
        r = max(2, round(sw * 0.10))
        cx = sw / 2
        d.polygon([(cx, yc - r), (cx + r * 0.6, yc), (cx, yc + r), (cx - r * 0.6, yc)], fill=GOLD)
        d.ellipse([cx - r * 0.18, yc - r * 0.18, cx + r * 0.18, yc + r * 0.18], fill=GOLD_DARK)

    # Tejuelo (etiqueta) del título entre el 1.er y el 2.º nervio
    lab0, lab1 = round(h * pos[0]) + band_h, round(h * pos[1]) - band_h
    label = _scale(base, 0.62)
    d.rectangle([round(sw * 0.08), lab0 + 2, round(sw * 0.92), lab1 - 2], fill=label)
    d.rectangle([round(sw * 0.08), lab0 + 2, round(sw * 0.92), lab1 - 2], outline=GOLD, width=gw)

    def write_block(text, y0, y1, max_lines, size_k):
        if not text or not fonts:
            return False
        words = text.split()
        maxw = sw * 0.78
        for size in range(max(6, int(sw * size_k)), 5, -1):
            font = fonts(size)
            lines, cur = [], ''
            for w_ in words:
                t = (cur + ' ' + w_).strip()
                if d.textlength(t, font=font) <= maxw or not cur:
                    cur = t
                else:
                    lines.append(cur)
                    cur = w_
            if cur:
                lines.append(cur)
            lh = size * 1.15
            if len(lines) <= max_lines and lh * len(lines) <= (y1 - y0) * 0.9 and \
                    all(d.textlength(l_, font=font) <= maxw for l_ in lines):
                yy = (y0 + y1) / 2 - lh * len(lines) / 2 + lh / 2
                for l_ in lines:
                    d.text((sw / 2, yy), l_, font=font, fill=GOLD, anchor='mm')
                    yy += lh
                return True
        return False

    if not write_block((title or '').upper(), lab0, lab1, 4, 0.20):
        fleuron((lab0 + lab1) / 2)
    a0, a1 = round(h * pos[1]) + band_h, round(h * pos[2]) - band_h
    if not write_block(author or '', a0, a1, 3, 0.17):
        fleuron((a0 + a1) / 2)
    for i in range(2, len(pos) - 1):
        fleuron(h * (pos[i] + pos[i + 1]) / 2)
    # filetes de cabeza y pie
    for y in (round(h * 0.025), round(h * 0.975)):
        d.line([(0, y), (sw, y)], fill=GOLD, width=gw)
    return tex


# ------------------------------------------------------------------ render

PAGE_FRONT = (242, 236, 220)   # crema suave, junto a la portada
PAGE_BACK = (222, 214, 196)    # un poco más tostado hacia atrás


def render_book(cover, spine_tex, base_col, *, rtl=False, yaw=24.0, pitch=12.0,
                thickness=0.16, shadow=True, scale=1.0):
    """cover: portada plana RGBA ya procesada (W x H). spine_tex: textura
    del lomo (cualquier ancho x H), con x = 0 junto a la contratapa.
    thickness: grosor del libro respecto del ancho de la portada.
    Los libros RTL se dibujan como uno común con la portada y el lomo
    espejados, y al final se espeja la imagen entera: así el lomo queda a
    la derecha, girado hacia la cámara, y todo se lee bien."""
    if rtl:
        flip = Image.Transpose.FLIP_LEFT_RIGHT
        out = render_book(cover.transpose(flip), spine_tex.transpose(flip), base_col, rtl=False,
                          yaw=yaw, pitch=pitch, thickness=thickness, shadow=shadow, scale=scale)
        return out.transpose(flip)
    W, H = cover.size
    T = max(4.0, W * thickness)             # grosor total
    tb = max(2.0, W * 0.02)                 # grosor de cada cartón (~2,5 mm en un libro de 13 cm)
    sq = max(2.0, W * 0.022)                # ceja: lo que el cartón sobresale de las hojas
    bulge = T * 0.30                        # cuánto abomba el lomo
    concave = bulge * 0.85                  # cuánto se hunde el corte delantero de las hojas
    focal = H * 4.5
    cam = Camera(yaw, pitch, focal, (W / 2, H / 2, -T / 2), rtl)
    # Luz: desde arriba, de frente y algo hacia el lado del lomo
    L = (-0.45, -0.55, 0.70)
    ln = math.sqrt(sum(v * v for v in L))
    L = tuple(v / ln for v in L)

    def shade(n):
        nx, ny, nz = n
        dif = max(0.0, nx * L[0] + ny * L[1] + nz * L[2])
        # reflejo especular suave (vista en +z de cámara)
        hx, hy, hz = L[0], L[1], L[2] + 1
        hl = math.sqrt(hx * hx + hy * hy + hz * hz)
        rn = cam.normal(n)
        spec = max(0.0, (rn[0] * hx + rn[1] * hy + rn[2] * hz) / hl) ** 30
        return 0.38 + 0.70 * dif, spec

    # Lomo: medio cilindro achatado, phi = 0 junto a la portada, pi junto a la contratapa
    def spine_pt(phi, y, inset=0.0):
        return (-(bulge - inset) * math.sin(phi), y, -T / 2 + (T / 2 - inset) * math.cos(phi))

    def spine_normal(phi):
        # normal de la elipse x = -b sin, z = c cos
        nx, nz = -T / 2 * math.sin(phi), bulge * math.cos(phi)
        n = math.hypot(nx, nz) or 1
        return (nx / n, 0.0, nz / n)

    # --- puntos proyectados para calcular el lienzo
    pts3 = [(0, 0, 0), (W, 0, 0), (W, H, 0), (0, H, 0), (W, 0, -T), (0, 0, -T), (0, H, -T)]
    pts3 += [spine_pt(math.pi * i / 16, y) for i in range(17) for y in (0, H)]
    pr = [cam.proj(p) for p in pts3]
    margin = W * 0.12
    minx, miny = min(p[0] for p in pr), min(p[1] for p in pr)
    maxx, maxy = max(p[0] for p in pr), max(p[1] for p in pr)
    cw = int(math.ceil((maxx - minx) * scale + 2 * margin))
    ch = int(math.ceil((maxy - miny) * scale + 2 * margin))

    def P(p):
        x, y = cam.proj(p)
        return ((x - minx) * scale + margin, (y - miny) * scale + margin)

    canvas = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))

    # --- sombra en el piso (proyección de la base del libro)
    if shadow:
        sh = Image.new('L', (cw, ch), 0)
        base_pts = [P((W, H, 0)), P((W, H, -T)), P((0, H, -T))] + \
                   [P(spine_pt(math.pi * (1 - i / 16), H)) for i in range(17)] + [P((0, H, 0))]
        off = (W * 0.03 * scale * (-1 if rtl else 1), H * 0.012 * scale)
        foot = [(x + off[0], y + off[1]) for x, y in base_pts]
        # la sombra se alarga hacia atrás y abajo
        face = [P((0, H * 0.2, -T)), P((W, H * 0.2, -T))]
        ImageDraw.Draw(sh).polygon(foot + [(face[1][0] + off[0], face[1][1] + off[1])], fill=70)
        ImageDraw.Draw(sh).polygon([P((0, H * 0.15, 0)), P((W, H * 0.15, 0)), P((W, H, 0)), P((0, H, 0))], fill=40)
        sh = sh.filter(ImageFilter.GaussianBlur(W * 0.035 * scale))
        black = Image.new('RGBA', (cw, ch), (0, 0, 0, 255))
        canvas = Image.composite(black, canvas, sh)
        canvas.putalpha(sh)

    base_col = tuple(base_col[:3])
    board_edge = _scale(base_col, 0.80)
    cover_rgb = cover.convert('RGB')
    edge_col = cover_rgb.crop((0, 0, W, max(2, H // 50))).resize((1, 1), Image.BOX).getpixel((0, 0))

    N = 72   # franjas del lomo

    # --- canto superior (y = 0), de atrás hacia adelante. Se dibuja en una
    # capa al triple de tamaño y se reduce una sola vez: sin rendijas entre franjas.
    SS = 3
    top_layer = Image.new('RGBA', (cw * SS, ch * SS), (0, 0, 0, 0))
    tdraw = ImageDraw.Draw(top_layer)
    # Lo semitransparente (sombras y líneas de hojas) va en otra capa que se
    # mezcla después: dibujado directo sobre una capa RGBA reemplazaría el
    # píxel en vez de mezclarlo y dejaría las hojas semitransparentes.
    shade_layer = Image.new('RGBA', top_layer.size, (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shade_layer)
    final_canvas = canvas

    def _poly(_c, pts, fill):
        tdraw.polygon([(x * SS, y * SS) for x, y in pts], fill=tuple(fill[:3]) + (255,))

    # 1) contratapa: canto de cartón de punta a punta
    back_top = [P((0, 0, -T)), P((W, 0, -T)), P((W, 0, -T + tb)), P((0, 0, -T + tb))]
    _poly(canvas, back_top, _scale(base_col, 0.70))   # cartón trasero: color de la tela (del lomo), en sombra
    # 2) pared interna del cartón trasero: entre el final de las hojas y el
    #    borde de los cartones se ve su cara de adentro, del color de la tela
    #    y en sombra. Lo demás de esta cara lo tapan las hojas y la portada.
    wall = [P((0, 0, -T + tb)), P((W, 0, -T + tb)), P((W, H, -T + tb)), P((0, H, -T + tb))]
    _poly(canvas, wall, _scale(base_col, 0.55))
    # 2b) interior de la cabeza del lomo (lo que queda entre la tela del lomo
    #     y las hojas, que están un poco más abajo): en sombra, para que no
    #     se vea el fondo por la esquina
    hollow = [P(spine_pt(math.pi * i / 24, 0)) for i in range(25)]
    hollow += [P(spine_pt(math.pi * (24 - i) / 24, sq * 0.6)) for i in range(25)]
    _poly(canvas, hollow, _scale(base_col, 0.45))
    _poly(canvas, [P((0, 0, -T)), P((0, 0, 0)), P((0, sq * 0.6, 0)), P((0, sq * 0.6, -T))], _scale(base_col, 0.45))
    # 3) bloque de hojas, metido (y = sq) con corte delantero cóncavo y
    #    el lado del lomo siguiendo la curva interior del lomo
    z0, z1 = -T + tb, -tb
    yb = sq * 0.6
    M = 24
    fore = []
    spine_side = []
    for i in range(M + 1):
        t = i / M
        z = z0 + (z1 - z0) * t
        # curva del corte: 0 en los bordes, máximo en el medio
        s = math.sin(math.pi * t)
        fore.append((W - sq - concave * s, yb, z))
        phi = math.acos(max(-1, min(1, (z + T / 2) / (T / 2 - tb))))
        spine_side.append((-(bulge - tb) * math.sin(phi), yb, z))
    # degradé del papel: más claro adelante; líneas de hojas finas
    # base de una sola pieza: así entre las franjas del degradé no quedan rendijas
    _poly(canvas, [P(p_) for p_ in spine_side] + [P(p_) for p_ in reversed(fore)], _mix(PAGE_BACK, PAGE_FRONT, 0.5))
    steps = 36
    for i in range(steps):
        ta, tb_ = i / steps, (i + 1) / steps
        ia, ib = round(ta * M), max(round(ta * M) + 1, round(tb_ * M))
        ib = min(ib, M)
        quad = [P(spine_side[ia]), P(fore[ia]), P(fore[ib]), P(spine_side[ib])]
        t = 1 - (ta + tb_) / 2         # 1 junto a la portada
        col = _mix(PAGE_BACK, PAGE_FRONT, t)
        _poly(canvas, quad, col)
    # sombra que hacen los cartones sobre las hojas, junto a cada uno
    for zz, k in ((z0, 1), (z1, -1)):
        for j in range(6):
            a_, b_ = T * 0.012 * j, T * 0.012 * (j + 1)
            band = [P((0, yb, zz + k * a_)), P((W - sq, yb, zz + k * a_)),
                    P((W - sq, yb, zz + k * b_)), P((0, yb, zz + k * b_))]
            sdraw.polygon([(x * SS, y * SS) for x, y in band], fill=(0, 0, 0, round(70 * (1 - j / 6))))
    # líneas finas de las hojas: siguen el corte, paralelas a la portada
    for i in range(1, 14):
        t = i / 14
        z = z0 + (z1 - z0) * t
        ii = round(t * M)
        a_, b_ = P(spine_side[ii]), P(fore[ii])
        sdraw.line([(a_[0] * SS, a_[1] * SS), (b_[0] * SS, b_[1] * SS)], fill=(150, 140, 120, 38), width=SS)
    top_layer = Image.alpha_composite(top_layer, shade_layer)
    tdraw = ImageDraw.Draw(top_layer)
    # 4) cabeza del lomo: el arco de tela entre los dos cartones
    outer = [P(spine_pt(math.pi * i / N, 0)) for i in range(N + 1)]
    inner = [P(spine_pt(math.pi * (N - i) / N, 0, inset=tb * 1.2)) for i in range(N + 1)]
    _poly(canvas, outer + inner, _scale(base_col, 0.85))
    # 5) cartón delantero: su canto
    front_top = [P((0, 0, -tb)), P((W, 0, -tb)), P((W, 0, 0)), P((0, 0, 0))]
    _poly(canvas, front_top, _scale(base_col, 1.0))   # cartón delantero: color de la tela
    canvas = Image.alpha_composite(final_canvas, top_layer.resize((cw, ch), Image.LANCZOS))

    # --- lomo, en franjas (de atrás hacia la portada). Solo se ve la parte
    # del cilindro que mira a la cámara: la textura se reparte sobre esa parte,
    # así el título del lomo se lee entero; lo que queda oculto va liso.
    stex = spine_tex.convert('RGB')
    sw = stex.width
    phi_vis = math.pi
    for j in range(181):
        ph = math.pi * j / 180
        if cam.normal(spine_normal(ph))[2] < 0.02:
            phi_vis = ph
            break
    plain = Image.new('RGB', (5, H), base_col)
    # posición en pantalla (a media altura) de cada ángulo del lomo: la
    # textura se reparte en proporción a lo que se ve, no al ángulo
    def sx(ph):
        return P(spine_pt(ph, H / 2))[0]
    x_edge, x_front = sx(phi_vis), sx(0.0)
    span = (x_front - x_edge) or 1.0

    def u_of(ph):
        return max(0.0, min(1.0, (sx(min(ph, phi_vis)) - x_edge) / span))
    for i in range(N):
        pa, pb = math.pi * (N - i) / N, math.pi * (N - i - 1) / N   # de contratapa a portada
        quad = [P(spine_pt(pa, 0)), P(spine_pt(pb, 0)), P(spine_pt(pb, H)), P(spine_pt(pa, H))]
        if pb >= phi_vis:
            strip, box = plain, (2, 0, 3, H)
        else:
            # u: 0 en el borde visible del fondo, 1 junto a la portada
            ua, ub = u_of(pa), u_of(pb)
            if rtl:
                ua, ub = 1 - ub, 1 - ua
            u0, u1 = sw * ua, sw * ub
            # se recorta con un margen de 2 px: al deformar, el borde de la
            # franja toma color del lomo y no del negro de afuera
            c0 = min(int(u0), sw - 1)
            c1 = max(c0 + 1, min(sw, int(math.ceil(u1))))
            p0, p1 = max(0, c0 - 2), min(sw, c1 + 2)
            strip, box = stex.crop((p0, 0, p1, H)), (c0 - p0, 0, c1 - p0, H)
        lum, spec = shade(spine_normal((pa + pb) / 2))
        strip = Image.eval(strip, lambda v, k=lum, s=spec: max(0, min(255, round(v * k + 255 * 0.35 * s))))
        if rtl:
            quad = [quad[1], quad[0], quad[3], quad[2]]
        _paste_quad(canvas, strip, quad, src_box=box, overlap=True)

    # --- portada (plano z = 0)
    quad = [P((0, 0, 0)), P((W, 0, 0)), P((W, H, 0)), P((0, H, 0))]
    lum, _unused = shade((0.0, 0.0, 1.0))
    lum = min(1.0, 0.25 + lum * 0.8)
    cov = cover.copy()
    if lum < 0.999:
        r, g, b, a = cov.split()
        r, g, b = (ch_.point(lambda v, k=lum: round(v * k)) for ch_ in (r, g, b))
        cov = Image.merge('RGBA', (r, g, b, a))
    if rtl:
        quad = [P((W, 0, 0)), P((0, 0, 0)), P((0, H, 0)), P((W, H, 0))]
    _paste_quad(canvas, cov, quad)
    # filo fino del canto superior de la portada
    ImageDraw.Draw(canvas).line([P((0, 0, 0)), P((W, 0, 0))], fill=_scale(edge_col, 0.6) + (255,),
                                width=max(1, round(W * 0.002)))
    return canvas
