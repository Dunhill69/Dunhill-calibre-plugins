#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Effects for calibre's Cover browser.

The Cover browser (pictureflow) is drawn by C++ code with a hard-coded black
stage, so its colours cannot be changed. Instead a transparent overlay widget
is placed on top of it (it ignores the mouse) and paints:

* spotlight -- the edges of the black stage melt into the room's
  background (soft or strong);
* glow      -- a light on the floor under the covers, in the accent colour
  or a colour of the user's choice (soft, medium or strong);
* rounded corners, matching the other cards.

Each part can be turned off; with all of them off calibre's own look stays.

The overlay is a child of calibre's CoverFlow widget, so it follows it into
the separate Cover browser window too. Removing the skin deletes it.
Written against calibre 9.x (gui2/cover_flow.py).
"""

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

try:
    load_translations()
except NameError:
    pass


def _make_overlay_class():
    from qt.core import (QColor, QEvent, QLinearGradient, QPainter,
                         QPainterPath, QPointF, QRadialGradient, QRectF, Qt,
                         QWidget)

    class CoverFlowOverlay(QWidget):

        def __init__(self, cover_flow):
            QWidget.__init__(self, cover_flow)
            self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
            self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
            self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self.spotlight, self.glow, self.rounded, self.radius = 'soft', None, True, 10
            self.strength = 1.0
            self.window_color = QColor('#000000')
            self.outer_color = QColor('#000000')
            cover_flow.installEventFilter(self)
            self.setGeometry(cover_flow.rect())
            self.raise_()
            self.show()

        def configure(self, spotlight, glow, strength, rounded, radius, window, outer=None):
            self.spotlight, self.rounded, self.radius = spotlight, rounded, radius
            self.glow = QColor(glow) if glow else None
            self.strength = strength
            self.window_color = QColor(window)
            # colour around the cover browser (the grey backdrop with grey
            # windows): the corners are painted with it so the light area
            # ends in rounded corners
            self.outer_color = QColor(outer or window)
            self.update()

        def eventFilter(self, obj, ev):
            if obj is self.parent() and ev.type() in (QEvent.Type.Resize, QEvent.Type.Show):
                self.setGeometry(obj.rect())
                self.raise_()
            return False

        def _vignette_image(self, w, h):
            """Window colour with a soft rounded 'spotlight' hole, computed at
            low resolution (fast in pure Python) and scaled up smoothly."""
            from qt.core import QImage
            key = (w, h, self.window_color.rgb(), self.spotlight)
            if getattr(self, '_vkey', None) == key:
                return self._vimg
            sw = max(8, min(260, w // 5))
            sh = max(4, min(80, h // 5))
            img = QImage(sw, sh, QImage.Format.Format_ARGB32)
            col = QColor(self.window_color)
            cy = sh * 0.45
            # where the fade starts (fraction of the way to the edge)
            start = 0.55 if self.spotlight == 'strong' else 0.72
            span = 1.0 - start
            for y in range(sh):
                dy = abs(y + 0.5 - cy) / (sh * 0.62)
                dy4 = dy ** 4
                for x in range(sw):
                    dx = abs(x + 0.5 - sw / 2.0) / (sw / 2.0)
                    d = (dx ** 4 + dy4) ** 0.25
                    t = min(1.0, max(0.0, (d - start) / span))
                    col.setAlpha(int(255 * t * t * (3 - 2 * t)))
                    img.setPixelColor(x, y, col)
            self._vkey, self._vimg = key, img
            return img

        def _fade(self, p, r):
            img = self._vignette_image(r.width(), r.height())
            p.save()
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
            p.drawImage(QRectF(r), img)
            p.restore()

        def _glow(self, p, r):
            w, h = r.width(), r.height()
            c = QPointF(w / 2.0, h * 0.80)
            flat = 0.22
            g = QRadialGradient(c, max(w * 0.30, 60.0))
            for pos, alpha in ((0.0, 120), (0.45, 45), (1.0, 0)):
                a = QColor(self.glow)
                a.setAlpha(min(255, int(alpha * self.strength)))
                g.setColorAt(pos, a)
            p.save()
            p.translate(c)
            p.scale(1.0, flat)          # flatten the circle into a floor light
            p.translate(-c)
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
            p.fillRect(QRectF(0, -h / flat, w, 3 * h / flat), g)
            p.restore()

        def _corners(self, p, r):
            outer = QPainterPath()
            outer.addRect(QRectF(r))
            inner = QPainterPath()
            inner.addRoundedRect(QRectF(r).adjusted(0.5, 0.5, -0.5, -0.5), self.radius, self.radius)
            p.fillPath(outer.subtracted(inner), self.outer_color)

        def paintEvent(self, ev):
            if self.spotlight == 'off' and self.glow is None and not self.rounded:
                return
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            r = self.rect()
            if self.spotlight != 'off':
                self._fade(p, r)
            if self.glow is not None:
                self._glow(p, r)
            if self.rounded:
                self._corners(p, r)
            p.end()

    return CoverFlowOverlay


_STRENGTH = {'soft': 0.6, 'medium': 1.0, 'strong': 1.7}


class CoverFlowSkin(object):

    def __init__(self):
        self.overlay = None
        self._cls = None
        self.shelf = None

    def apply(self, gui, tokens, skin):
        cf = getattr(gui, 'cover_flow', None)
        spotlight = skin.get('cf_spotlight', 'soft')
        mode = skin.get('cf_glow', 'off')
        if mode == 'accent':
            glow = tokens['accent']
        elif mode == 'custom':
            glow = skin.get('cf_glow_color') or '#ffc864'
        else:
            glow = None
        strength = _STRENGTH.get(skin.get('cf_glow_strength'), 1.0)
        rounded = bool(skin.get('cf_rounded', True))
        if cf is None:
            return
        if skin.get('cf_mode', 'covers') == 'spines':
            # a shelf of spines in place of the covers; the effects are not used
            self._remove_overlay()
            self._apply_shelf(gui, cf, tokens, skin)
            return
        self._remove_shelf()
        if spotlight == 'off' and glow is None and not rounded:
            self._remove_overlay()
            return
        if self._cls is None:
            self._cls = _make_overlay_class()
        if self.overlay is None or self.overlay.parent() is not cf:
            self._remove_overlay()
            self.overlay = self._cls(cf)
        outer = tokens['window']
        if skin.get('window_bg') == 'grey':
            from calibre_plugins.calibre_skins.skins import backdrop_color
            outer = backdrop_color(tokens)
        self.overlay.configure(spotlight, glow, strength, rounded,
                               min(int(skin.get('radius', 8)), 14) + 4,
                               tokens['window'], outer)

    def _apply_shelf(self, gui, cf, tokens, skin):
        try:
            from calibre_plugins.calibre_skins.spine_shelf import shelf_class
            if self.shelf is None or self.shelf.parent() is not cf:
                self._remove_shelf()
                self.shelf = shelf_class()(cf, gui)
            self.shelf.configure(tokens, bool(skin.get('cf_spine_titles', True)), dict(
                heights=bool(skin.get('cf_spine_heights', True)),
                round=bool(skin.get('cf_spine_round', False)),
                fill=skin.get('cf_spine_fill', 'cover'),
                lines=skin.get('cf_shelf_lines', 'one'),
                width=skin.get('cf_spine_width', 'normal'),
                zoom=skin.get('cf_spine_zoom', 'shelf'),
                bg=skin.get('cf_shelf_bg', 'dark'),
                status=skin.get('cf_spine_status', 'auto'),
                hover=skin.get('cf_spine_hover', 'cover'),
                click=skin.get('cf_spine_click', 'select'),
                rounded=bool(skin.get('cf_rounded', True)),
                radius=min(int(skin.get('radius', 8)), 14) + 4,
                outer=self._outer(tokens, skin)))
            self.shelf.sync_geometry()
        except Exception:
            import traceback
            traceback.print_exc()

    def _outer(self, tokens, skin):
        """Colour around the cover browser, for its rounded corners."""
        if skin.get('window_bg') == 'grey':
            from calibre_plugins.calibre_skins.skins import backdrop_color
            return backdrop_color(tokens)
        return tokens['window']

    def _remove_shelf(self):
        sh, self.shelf = self.shelf, None
        if sh is not None:
            try:
                sh.detach()
                sh.hide()
                sh.deleteLater()
            except Exception:
                pass

    def remove(self):
        self._remove_shelf()
        self._remove_overlay()

    def _remove_overlay(self):
        ov, self.overlay = self.overlay, None
        if ov is not None:
            try:
                par = ov.parent()
                if par is not None:
                    par.removeEventFilter(ov)
                ov.hide()
                ov.deleteLater()
            except Exception:
                pass


cf_skin = CoverFlowSkin()
