#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""The startup splash screen, chosen by the user.

calibre loads its plugins before it shows its splash screen, so while the
plugin loads (see __init__.py) GuiRunner.show_splash_screen() is swapped for
one that shows the image the user picked instead of calibre's card:

* 'calibre'  - calibre's own splash, untouched (the default)
* 'classic'  - the books calibre used up to the 1.x series (library.png of
               calibre 1.46, GPL v3; artwork by Vincent Lau, Cakeshopp and
               green-eyed-butterfly)
* 'custom'   - an image of the user's, copied into calibre's settings folder
* 'card'     - a card in calibre's colours, in the spirit of calibre 7's:
               the books (calibre's logo, without its white tile) in a dark
               column, the title band, the loading messages and calibre's
               major version as a large number

As in calibre 1.46 the image floats on the desktop with no window around it
(transparent parts stay transparent) and calibre writes its loading messages
on it. calibre's "Show splash screen at startup" setting (Look & feel) turns
it off as it does calibre's, and so does holding Shift while calibre starts,
or turning the skin off.
"""

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

import os
import sys

CLASSIC_IMAGE = 'images/splash_classic.png'
BOOKS_IMAGE = 'images/splash_books.png'
MODES = ('calibre', 'classic', 'custom', 'card')
CARD_W, CARD_H = 620, 150          # logical pixels
CARD_DARK, CARD_LIGHT, CARD_GOLD = '#39322B', '#F6F3E9', '#D6B865'
TEXT_COLORS = {'black': '#000000', 'white': '#ffffff'}
TEXT_POSITIONS = ('top_left', 'bottom_center')
MAX_SCREEN_SHARE = 0.7    # a custom image is made smaller to fit in this much of the screen
_MARKER = 'calibre_skins_splash'


def calibre_text(text):
    """A message as calibre itself translates it (the plugin's own _() only
    knows the plugin's strings)."""
    try:
        from calibre.utils.localization import _ as calibre_gettext
        return calibre_gettext(text)
    except Exception:
        pass
    try:
        import builtins
        return builtins.__dict__['_'](text)
    except Exception:
        return text


def custom_image_path(ext='.png'):
    """Where the user's image is kept: calibre's settings folder, so it stays
    even if the original file is moved or deleted."""
    from calibre.constants import config_dir
    return os.path.join(config_dir, 'plugins', 'calibre_skins_splash' + ext)


def classic_data():
    read = globals().get('get_resources')   # calibre gives it to the modules of the zip
    if read is None:
        return None
    try:
        return read(CLASSIC_IMAGE)
    except Exception:
        return None


def _resource(name):
    read = globals().get('get_resources')
    if read is None:
        return None
    try:
        return read(name)
    except Exception:
        return None


def card_pixmap():
    """An empty, transparent canvas the size of the card (the card itself is
    painted in drawContents, so the messages can change)."""
    from qt.core import QApplication, QPixmap, Qt
    try:
        dpr = QApplication.instance().devicePixelRatio()
    except Exception:
        dpr = 1.0
    pmap = QPixmap(int(CARD_W * dpr), int(CARD_H * dpr))
    pmap.setDevicePixelRatio(dpr)
    pmap.fill(Qt.GlobalColor.transparent)
    return pmap


def major_version():
    try:
        from calibre.constants import numeric_version
        return str(numeric_version[0])
    except Exception:
        return ''


_books = None


def books_pixmap():
    global _books
    if _books is None:
        from qt.core import QPixmap
        pm = QPixmap()
        data = _resource(BOOKS_IMAGE)
        if data:
            pm.loadFromData(data)
        _books = pm
    return _books


def paint_card(painter, rect, message='', show_version=True):
    """The card: dark column with the books, dark title band, light body with
    the messages, and calibre's major version as a large gold number."""
    from qt.core import QColor, QFont, QPainter, QRectF, Qt
    r = QRectF(rect)
    x0, y0, w, h = r.x(), r.y(), r.width(), r.height()
    dark, light, gold = QColor(CARD_DARK), QColor(CARD_LIGHT), QColor(CARD_GOLD)
    band = round(h * 0.30)
    col = h                                     # square column for the books
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    painter.fillRect(r, light)
    painter.fillRect(QRectF(x0, y0, w, band), dark)
    painter.fillRect(QRectF(x0, y0, col, h), dark)

    books = books_pixmap()
    if books is not None and not books.isNull():
        side = h * 0.80
        bw, bh = books.width(), books.height()
        k = side / float(max(bw, bh))
        tw, th = bw * k, bh * k
        painter.drawPixmap(QRectF(x0 + (col - tw) / 2.0, y0 + (h - th) / 2.0, tw, th), books,
                           QRectF(0, 0, bw, bh))

    # the large number, behind the texts
    num = major_version()
    num_w = 0
    if num:
        f = QFont(painter.font())
        f.setPixelSize(int(h * 1.12))
        f.setBold(True)
        f.setItalic(True)
        painter.setFont(f)
        num_w = painter.fontMetrics().horizontalAdvance(num) + h * 0.12
        painter.setPen(gold)
        painter.save()
        painter.setClipRect(r)
        painter.drawText(QRectF(x0 + w - num_w - h * 0.06, y0 - h * 0.06, num_w, h * 1.12),
                         int(Qt.AlignmentFlag.AlignCenter), num)
        painter.restore()

    tx = x0 + col + h * 0.10
    tw = w - col - num_w - h * 0.22
    # title
    f = QFont(painter.font())
    f.setPixelSize(int(band * 0.62))
    f.setBold(True)
    f.setItalic(False)
    painter.setFont(f)
    painter.setPen(gold)
    title = 'CALIBRE'
    painter.drawText(QRectF(tx, y0, tw, band), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), title)
    if show_version:
        adv = painter.fontMetrics().horizontalAdvance(title + '  ')
        v = calibre_version_text().split(' ')[-1]
        f2 = QFont(f)
        f2.setPixelSize(int(band * 0.34))
        f2.setBold(False)
        painter.setFont(f2)
        c = QColor(gold)
        c.setAlpha(190)
        painter.setPen(c)
        painter.drawText(QRectF(tx + adv, y0, max(0.0, tw - adv), band * 0.80),
                         int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom), v)

    # "Starting up, please wait..."
    f = QFont(painter.font())
    f.setPixelSize(int(h * 0.14))
    f.setBold(False)
    f.setItalic(False)
    painter.setFont(f)
    painter.setPen(dark)
    painter.drawText(QRectF(tx, y0 + band + h * 0.07, tw, h * 0.22),
                     int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextSingleLine),
                     calibre_text('Starting up, please wait...'))
    # what calibre is doing now
    if message and message.strip():
        f.setPixelSize(int(h * 0.105))
        f.setItalic(True)
        painter.setFont(f)
        painter.drawText(QRectF(tx, y0 + h - h * 0.26, tw, h * 0.20),
                         int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextSingleLine),
                         painter.fontMetrics().elidedText(message.strip(), Qt.TextElideMode.ElideRight, int(tw)))
    painter.restore()


def load_pixmap(mode, custom_file=''):
    """The splash image for a mode, made smaller if it would not fit on the
    screen. None when there is nothing to show (calibre's splash is used)."""
    from qt.core import QApplication, QPixmap, Qt
    pmap = QPixmap()
    if mode == 'card':
        return card_pixmap()
    if mode == 'classic':
        data = classic_data()
        if not data or not pmap.loadFromData(data):
            return None
    elif mode == 'custom':
        if not custom_file or not os.path.exists(custom_file) or not pmap.load(custom_file):
            return None
    else:
        return None
    if pmap.isNull():
        return None
    try:
        screen = QApplication.primaryScreen()
        area = screen.availableGeometry() if screen is not None else None
        if area is not None and area.width() > 0:
            max_w = int(area.width() * MAX_SCREEN_SHARE)
            max_h = int(area.height() * MAX_SCREEN_SHARE)
            if pmap.width() > max_w or pmap.height() > max_h:
                pmap = pmap.scaled(max_w, max_h, Qt.AspectRatioMode.KeepAspectRatio,
                                   Qt.TransformationMode.SmoothTransformation)
    except Exception:
        pass
    return pmap


def calibre_version_text():
    """'calibre 9.19' (the trailing .0 left out, as calibre shows it)."""
    try:
        from calibre.constants import __appname__, __version__
    except Exception:
        return ''
    v = str(__version__)
    while v.endswith('.0') and v.count('.') > 1:
        v = v[:-2]
    return '%s %s' % (__appname__, v)


def paint_version(painter, rect, color, scale=1.0):
    """calibre's version in the top right corner of rect, small and a little
    bold, with a soft shadow so it reads on any image."""
    from qt.core import QColor, QRectF, Qt
    text = calibre_version_text()
    if not text:
        return
    painter.save()
    f = painter.font()
    size = f.pointSizeF() if f.pointSizeF() > 0 else 9.0
    f.setPointSizeF(max(6.0, size * 0.9 * scale))
    f.setBold(True)
    painter.setFont(f)
    margin = max(4.0, 8.0 * scale)
    r = QRectF(rect).adjusted(margin, margin * 0.75, -margin, -margin)
    flags = int(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignRight)
    c = QColor(color)
    shadow = QColor(255, 255, 255, 140) if c.lightness() < 128 else QColor(0, 0, 0, 150)
    painter.setPen(shadow)
    painter.drawText(r.translated(1, 1), flags, text)
    painter.setPen(c)
    painter.drawText(r, flags, text)
    painter.restore()


def make_splash_class():
    from qt.core import QApplication, QColor, QSplashScreen, Qt

    class SkinSplash(QSplashScreen):
        """Takes the place of calibre's SplashScreen: calibre calls
        show_message(), finish() and hide() on it."""

        def __init__(self, pixmap, color='black', position='top_left', show_version=True):
            self.drawn_once = False
            self.show_version = show_version
            QSplashScreen.__init__(self, pixmap)
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            self.setWindowTitle('calibre')
            self.text_color = QColor(TEXT_COLORS.get(color, '#000000'))
            if position == 'bottom_center':
                self.text_align = Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignHCenter
            else:   # as calibre 1.46 did
                self.text_align = Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft

        def drawContents(self, painter):
            self.drawn_once = True
            if getattr(self, 'card', False):
                paint_card(painter, self.rect(), self.message(), self.show_version)
                return
            QSplashScreen.drawContents(self, painter)
            if self.show_version:
                paint_version(painter, self.rect(), self.text_color)

        def show_message(self, msg):
            self.drawn_once = False
            self.showMessage(msg, self.text_align, self.text_color)
            self.wait_for_draw()

        def wait_for_draw(self):
            # Let the system show and paint the splash while calibre is busy
            # starting, as calibre's own splash does.
            try:
                from calibre.utils.monotonic import monotonic
            except Exception:
                from time import monotonic
            start = monotonic()
            while not self.drawn_once and monotonic() - start < 0.1:
                QApplication.processEvents()

    return SkinSplash


def make_splash(settings):
    """A splash for these settings (a dict with the splash_* keys), or None."""
    pmap = load_pixmap(settings.get('splash_mode', 'calibre'),
                       settings.get('splash_custom_file', ''))
    if pmap is None:
        return None
    cls = make_splash_class()
    sp = cls(pmap, settings.get('splash_text_color', 'black'),
             settings.get('splash_text_position', 'top_left'),
             bool(settings.get('splash_show_version', True)))
    sp.card = settings.get('splash_mode') == 'card'
    return sp


def wanted_settings():
    """The splash settings, or None when calibre's own splash should show."""
    from qt.core import QApplication, Qt
    from calibre_plugins.calibre_skins.config import prefs
    if not prefs['enabled'] or prefs['splash_mode'] not in ('classic', 'custom', 'card'):
        return None
    try:   # safe start, as for the skin
        if QApplication.queryKeyboardModifiers() & Qt.KeyboardModifier.ShiftModifier:
            return None
    except Exception:
        pass
    return {k: prefs[k] for k in ('splash_mode', 'splash_custom_file',
                                  'splash_text_color', 'splash_text_position',
                                  'splash_show_version')}


def install():
    """Swap calibre's GuiRunner.show_splash_screen() for ours. Called as the
    plugin loads, before calibre's main window starts. Only in the main
    calibre program, not in the viewer, the editor or the command line."""
    main = sys.modules.get('calibre.gui2.main')
    runner = getattr(main, 'GuiRunner', None)
    original = getattr(runner, 'show_splash_screen', None)
    if original is None or getattr(original, _MARKER, False):
        return

    def show_splash_screen(self):
        try:
            settings = wanted_settings()
            splash = make_splash(settings) if settings else None
        except Exception:
            import traceback
            traceback.print_exc()
            splash = None
        if splash is None:
            return original(self)
        try:
            from calibre.constants import __appname__
            self.splash_screen = splash
            splash.show()
            splash.show_message(calibre_text('Starting %s: Loading books...') % __appname__)
        except Exception:
            import traceback
            traceback.print_exc()
            try:
                splash.hide()
            except Exception:
                pass
            self.splash_screen = None
            original(self)

    setattr(show_splash_screen, _MARKER, True)
    runner.show_splash_screen = show_splash_screen
