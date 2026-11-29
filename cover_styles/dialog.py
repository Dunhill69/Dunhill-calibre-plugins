#!/usr/bin/env python
# -*- coding: utf-8 -*-

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

try:
    load_translations()
except NameError:
    pass

import os

from qt.core import (
    Qt, QDialog, QHBoxLayout, QVBoxLayout, QGridLayout, QLabel, QListWidget, QListWidgetItem,
    QPushButton, QComboBox, QLineEdit, QCheckBox, QFontComboBox, QFont, QSpinBox, QColor, QColorDialog,
    QScrollArea, QWidget, QGroupBox, QTimer, QPixmap, QIcon, QSize, QFrame, QFileDialog,
    QProgressDialog, QApplication, QSizePolicy, QImage, QPainter, QRectF, QByteArray, QBuffer,
    QIODevice, QSplitter, pyqtSignal)

from calibre.gui2 import error_dialog, info_dialog, question_dialog, gprefs

from calibre_plugins.cover_styles.config import prefs, SIZES, backup_dir
from calibre_plugins.cover_styles import templates as T
from calibre_plugins.cover_styles.renderer import (
    STYLES, STYLE_HELP, PRESETS, PATTERNS, PATTERN_SIZES, LABELS, FOIL_NAMES, RENDERERS,
    default_options, vary_options, render_cover, image_to_jpeg, image_to_png, round_corners, render_exlibris)

STYLE_ROWS = {
    'clothbound': ['preset', 'bg', 'foil', 'fg', 'pattern', 'pattern_size', 'label', 'serif',
                   'uppercase', 'show_series'],
    'trimband': ['preset', 'bg', 'collection', 'sans', 'uppercase', 'show_series'],
    'modern': ['preset', 'bg', 'fg', 'collection', 'sans', 'uppercase', 'show_series'],
    'monarch': ['preset', 'bg', 'accent', 'use_image', 'collection', 'serif', 'sans', 'uppercase',
                'show_series'],
    'collector': ['preset', 'bg', 'foil', 'fg', 'use_image', 'serif', 'uppercase', 'show_series'],
    'band': ['preset', 'accent', 'opacity', 'fg', 'band_pos', 'sans', 'uppercase', 'show_series', 'bg'],
    'editorial': ['preset', 'accent', 'fg', 'fg2', 'top_text', 'collection', 'serif', 'sans',
                  'author_first', 'uppercase', 'show_series', 'bg'],
    'stamp': ['preset', 'marks', 'ribbon_text', 'ribbon_pos', 'accent', 'fg', 'seal_text', 'logo', 'logo_size',
              'seal_pos', 'fg2', 'auto_color', 'sans', 'serif', 'bg'],
    'framed': ['preset', 'bg', 'fg', 'subtitle', 'collection', 'serif', 'sans', 'italic_title', 'uppercase',
               'show_series'],
    'custom': ['template'],
}

ROW_LABELS = {
    'template': _('Template:'),
    'marks': _('Marks:'),
    'subtitle': _('Subtitle:'),
    'italic_title': '',
    'ribbon_text': _('Ribbon text:'),
    'ribbon_pos': _('Ribbon corner:'),
    'seal_text': _('Seal text:'),
    'seal_pos': _('Seal / logo position:'),
    'logo': _('Own logo (PNG):'),
    'logo_size': _('Seal / logo size:'),
    'preset': _('Palette:'),
    'bg': {'clothbound': _('Cloth colour:'), 'trimband': _('Band colour:'),
           'modern': _('Background colour:'), 'monarch': _('Background colour:'), 'collector': _('Cover colour:'),
           'band': _('Background if there is no cover:'), 'editorial': _('Background if there is no cover:'),
           'stamp': _('Background if there is no cover:'), 'framed': _('Background colour:')},
    'foil': _('Foil:'),
    'fg': {'clothbound': _('Solid colour:'), 'collector': _('Solid colour:'), 'modern': _('Text colour:'),
           'band': _('Text colour:'), 'editorial': _('Text colour:'), 'stamp': _('Ribbon text colour:'),
           'framed': _('Text colour:')},
    'fg2': {'editorial': _('Spine text colour:'), 'stamp': _('Seal colour:')},
    'accent': {'monarch': _('Accent colour:'), 'band': _('Band colour:'), 'editorial': _('Strip colour:'),
               'stamp': _('Ribbon colour:')},
    'opacity': _('Band opacity:'),
    'band_pos': _('Band position:'),
    'top_text': _('Top band text:'),
    'author_first': '',
    'auto_color': '',
    'pattern': _('Pattern:'),
    'pattern_size': _('Pattern size:'),
    'label': _('Title label:'),
    'collection': {'trimband': _('Collection text:'), 'modern': _('Collection text:'),
                   'monarch': _('Collection text:'), 'editorial': _('Vertical spine text:'),
                   'framed': _('Collection text:')},
    'serif': _('Serif font:'),
    'sans': _('Sans-serif font:'),
    'uppercase': '',
    'show_series': '',
    'use_image': '',
}


def rasterize_image(data, name, w, h):
    ''' Para importar: los SVG se pasan a PNG del tamaño de la plantilla; el resto queda igual. '''
    ext = os.path.splitext(name or '')[1].lower().lstrip('.') or 'png'
    head = data.lstrip()[:200].lower()
    if ext == 'svg' or head.startswith(b'<?xml') or head.startswith(b'<svg'):
        img = None
        Renderer = None
        try:
            from qt.core import QSvgRenderer as Renderer
        except ImportError:
            try:
                from qt.svg import QSvgRenderer as Renderer
            except ImportError:
                Renderer = None
        if Renderer is not None:
            r = Renderer(QByteArray(data))
            if r.isValid():
                img = QImage(int(w), int(h), QImage.Format.Format_ARGB32_Premultiplied)
                img.fill(Qt.GlobalColor.transparent)
                p = QPainter(img)
                p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
                r.render(p, QRectF(0, 0, w, h))
                p.end()
        if img is None:
            img = QImage()
            if not img.loadFromData(data) or img.isNull():
                return None, None
        ba = QByteArray()
        buf = QBuffer(ba)
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        img.save(buf, 'PNG')
        buf.close()
        return bytes(ba.data()), 'png'
    img = QImage()
    if not img.loadFromData(data) or img.isNull():
        return None, None
    return data, ext


def join_authors(authors):
    authors = [a for a in (authors or []) if a and a != 'Desconocido' and a != 'Unknown']
    if not authors:
        return ''
    if len(authors) == 1:
        return authors[0]
    return ', '.join(authors[:-1]) + _(' and ') + authors[-1]


class ClickLabel(QLabel):
    ''' Vista previa que informa dónde se hizo clic (en fracciones de la portada). '''
    clicked = pyqtSignal(float, float, bool)

    def mousePressEvent(self, ev):
        pm = self.pixmap()
        if pm is None or pm.isNull():
            return
        dpr = pm.devicePixelRatio() or 1.0
        pw, ph = pm.width() / dpr, pm.height() / dpr
        x0, y0 = (self.width() - pw) / 2, (self.height() - ph) / 2
        pos = ev.position() if hasattr(ev, 'position') else ev.pos()
        fx, fy = (pos.x() - x0) / max(1.0, pw), (pos.y() - y0) / max(1.0, ph)
        if 0 <= fx <= 1 and 0 <= fy <= 1:
            self.clicked.emit(fx, fy, ev.button() == Qt.MouseButton.RightButton)


class ColorButton(QPushButton):
    color_changed = pyqtSignal(str)

    def __init__(self, parent=None):
        QPushButton.__init__(self, parent)
        self._color = '#000000'
        self.setMinimumWidth(110)
        self.clicked.connect(self.choose)

    def set_color(self, c):
        self._color = QColor(c).name()
        fg = '#ffffff' if QColor(c).lightness() < 128 else '#000000'
        self.setText(self._color.upper())
        self.setStyleSheet('QPushButton { background-color: %s; color: %s; border: 1px solid #777;'
                           ' padding: 4px; border-radius: 3px; }' % (self._color, fg))

    def color(self):
        return self._color

    def choose(self):
        c = QColorDialog.getColor(QColor(self._color), self, _('Choose colour'))
        if c.isValid():
            self.set_color(c.name())
            self.color_changed.emit(self._color)


class CoverDialog(QDialog):

    def __init__(self, gui, ids, icon):
        QDialog.__init__(self, gui)
        self.gui = gui
        self.ids = ids
        self.icon = icon
        self.db = gui.current_db.new_api
        self.idx = 0
        self.meta_cache = {}
        self.overrides = {}
        self.loading = False
        defaults = default_options()
        saved = prefs['options'] or {}
        self.opts = {k: dict(v, **(saved.get(k) or {})) for k, v in defaults.items()}
        self.cur_style = prefs['style'] if prefs['style'] in RENDERERS else 'clothbound'
        T.install_sample(get_resources)  # noqa: F821
        self.templates = T.load_all()

        self.setWindowTitle(_('Cover Styles'))
        self.setWindowIcon(icon)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(150)
        self.timer.timeout.connect(lambda: self.update_preview())
        self.build_ui()
        self.load_style_widgets()
        self.load_book()
        if hasattr(self, 'restore_geometry'):
            self.restore_geometry(gprefs, 'cover_styles_dialog')
        else:
            self.resize(1150, 760)

    # ------------------------------------------------------------------ UI
    def build_ui(self):
        root = QVBoxLayout(self)
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.setHandleWidth(7)
        root.addWidget(self.splitter, 1)

        # estilos
        self.style_list = QListWidget()
        self.style_list.setIconSize(QSize(72, 108))
        self.style_list.setSpacing(3)
        self.style_list.setMinimumWidth(150)
        self.style_list.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.style_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.style_list.setWordWrap(True)
        for sid, name in STYLES:
            it = QListWidgetItem(name)
            it.setData(Qt.ItemDataRole.UserRole, sid)
            it.setSizeHint(QSize(120, 116))
            self.style_list.addItem(it)
        self.style_list.currentRowChanged.connect(self.style_changed)
        self.splitter.addWidget(self.style_list)

        # vista previa
        mid = QVBoxLayout()
        self.preview = ClickLabel()
        self.preview.clicked.connect(self.preview_clicked)
        self.preview.setMinimumSize(360, 540)
        self.preview.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setFrameShape(QFrame.Shape.StyledPanel)
        mid.addWidget(self.preview, 1)
        nav = QHBoxLayout()
        self.prev_btn = QPushButton('◀')
        self.next_btn = QPushButton('▶')
        self.prev_btn.setMaximumWidth(48)
        self.next_btn.setMaximumWidth(48)
        self.prev_btn.clicked.connect(lambda: self.move_book(-1))
        self.next_btn.clicked.connect(lambda: self.move_book(1))
        self.nav_label = QLabel()
        self.nav_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        nav.addWidget(self.prev_btn)
        nav.addWidget(self.nav_label, 1)
        nav.addWidget(self.next_btn)
        mid.addLayout(nav)
        self.help_label = QLabel()
        self.help_label.setWordWrap(True)

        mid.addWidget(self.help_label)
        mid_w = QWidget()
        mid_w.setLayout(mid)
        mid.setContentsMargins(0, 0, 0, 0)
        self.splitter.addWidget(mid_w)

        # opciones
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setMinimumWidth(260)
        holder = QWidget()
        ol = QVBoxLayout(holder)
        scroll.setWidget(holder)
        self.splitter.addWidget(scroll)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setStretchFactor(2, 0)
        self.splitter.setSizes([290, 480, 420])
        state = gprefs.get('cover_styles_splitter')
        if state is not None:
            try:
                self.splitter.restoreState(QByteArray(bytes(state)))
            except Exception:
                pass
        self.splitter.splitterMoved.connect(lambda *a: self.schedule())

        g = QGroupBox(_('Texts for this book'))
        gl = QGridLayout(g)
        self.title_edit = QLineEdit()
        self.author_edit = QLineEdit()
        self.title_edit.setToolTip(_('Only changes the text on the cover, not the book metadata.'))
        self.author_edit.setToolTip(self.title_edit.toolTip())
        gl.addWidget(QLabel(_('Title:')), 0, 0)
        gl.addWidget(self.title_edit, 0, 1)
        gl.addWidget(QLabel(_('Author:')), 1, 0)
        gl.addWidget(self.author_edit, 1, 1)
        rb = QPushButton(_('Reset from metadata'))
        rb.clicked.connect(self.reset_texts)
        gl.addWidget(rb, 2, 1)
        self.title_edit.textEdited.connect(self.texts_edited)
        self.author_edit.textEdited.connect(self.texts_edited)
        ol.addWidget(g)

        g = QGroupBox(_('Style'))
        self.style_grid = QGridLayout(g)
        ol.addWidget(g)
        self.rows = {}
        self.row_labels = {}
        self.w = {}

        tw = QWidget()
        tl = QGridLayout(tw)
        tl.setContentsMargins(0, 0, 0, 0)
        self.tpl_combo = QComboBox()
        self.tpl_combo.currentIndexChanged.connect(self.template_chosen)
        tl.addWidget(self.tpl_combo, 0, 0, 1, 3)
        for i, (text, slot) in enumerate(((_('New…'), self.tpl_new), (_('Edit…'), self.tpl_edit),
                                          (_('Duplicate'), self.tpl_duplicate), (_('Delete'), self.tpl_delete),
                                          (_('Import…'), self.tpl_import), (_('Export…'), self.tpl_export))):
            b = QPushButton(text)
            b.clicked.connect(slot)
            tl.addWidget(b, 1 + i // 3, i % 3)
        self.w['template'] = tw

        self.w['preset'] = QComboBox()
        self.w['preset'].activated.connect(self.preset_chosen)
        for key in ('bg', 'fg', 'fg2', 'accent'):
            b = ColorButton()
            b.color_changed.connect(lambda c, k=key: self.opt_changed(k, c))
            self.w[key] = b
        for key, items in (('foil', FOIL_NAMES), ('pattern', PATTERNS),
                           ('pattern_size', PATTERN_SIZES), ('label', LABELS)):
            cb = QComboBox()
            for val, text in items:
                cb.addItem(text, val)
            cb.currentIndexChanged.connect(lambda i, k=key, c=cb: self.opt_changed(k, c.itemData(i)))
            self.w[key] = cb
        sp = QSpinBox()
        sp.setRange(0, 100)
        sp.setSuffix(' %')
        sp.valueChanged.connect(lambda v: self.opt_changed('opacity', v))
        self.w['opacity'] = sp
        cb = QComboBox()
        for val, text in (('bottom', _('Bottom')), ('center', _('Centre')), ('top', _('Top'))):
            cb.addItem(text, val)
        cb.currentIndexChanged.connect(lambda i, c=cb: self.opt_changed('band_pos', c.itemData(i)))
        self.w['band_pos'] = cb
        self.w['top_text'] = QLineEdit()
        self.w['top_text'].setPlaceholderText(_('Empty = no text'))
        self.w['top_text'].textEdited.connect(lambda t: self.opt_changed('top_text', t))
        cb = QComboBox()
        for val, text in (('both', _('Ribbon and seal')), ('ribbon', _('Ribbon only')), ('seal', _('Seal only'))):
            cb.addItem(text, val)
        cb.currentIndexChanged.connect(lambda i, c=cb: self.opt_changed('marks', c.itemData(i)))
        self.w['marks'] = cb
        for key in ('ribbon_text', 'seal_text'):
            le = QLineEdit()
            le.setPlaceholderText(_('For example, the name of your library or group'))
            le.setToolTip(_('Short texts work best: one or two words, or initials.'))
            le.textEdited.connect(lambda t, k=key: self.opt_changed(k, t))
            self.w[key] = le
        cb = QComboBox()
        for val, text in (('auto', _('Automatic (calmest corner)')), ('br', _('Bottom right')),
                          ('bl', _('Bottom left')), ('tr', _('Top right')), ('tl', _('Top left'))):
            cb.addItem(text, val)
        cb.currentIndexChanged.connect(lambda i, c=cb: self.opt_changed('ribbon_pos', c.itemData(i)))
        self.w['ribbon_pos'] = cb
        cb = QComboBox()
        for val, text in (('auto', _('Automatic (avoids text)')), ('bc', _('Bottom centre')),
                          ('bl', _('Bottom left')), ('br', _('Bottom right')),
                          ('tc', _('Top centre')), ('tl', _('Top left')), ('tr', _('Top right'))):
            cb.addItem(text, val)
        cb.currentIndexChanged.connect(lambda i, c=cb: self.opt_changed('seal_pos', c.itemData(i)))
        self.w['seal_pos'] = cb
        lw = QWidget()
        ll = QHBoxLayout(lw)
        ll.setContentsMargins(0, 0, 0, 0)
        self.logo_label = QLabel()
        self.logo_label.setMinimumWidth(60)
        lb = QPushButton(_('Choose…'))
        lb.clicked.connect(self.choose_logo)
        lc = QPushButton(_('Remove'))
        lc.clicked.connect(self.clear_logo)
        ll.addWidget(self.logo_label, 1)
        ll.addWidget(lb)
        ll.addWidget(lc)
        self.w['logo'] = lw
        sp = QSpinBox()
        sp.setRange(4, 50)
        sp.setSuffix(' %')
        sp.setToolTip(_('Width of the logo, or diameter of the seal, as a % of the cover width.'))
        sp.valueChanged.connect(lambda v: self.opt_changed('logo_size', v))
        self.w['logo_size'] = sp
        self.w['subtitle'] = QLineEdit()
        self.w['subtitle'].setPlaceholderText(_('For example, an award, or {series}'))
        self.w['subtitle'].setToolTip(_('Accepts calibre templates, for example {series} or {#award}.'))
        self.w['subtitle'].textEdited.connect(lambda t: self.opt_changed('subtitle', t))
        self.w['collection'] = QLineEdit()
        self.w['collection'].setPlaceholderText(_('Empty = no text'))
        self.w['collection'].textEdited.connect(lambda t: self.opt_changed('collection', t))
        for key in ('serif', 'sans'):
            fc = QFontComboBox()
            fc.currentFontChanged.connect(lambda f, k=key: self.opt_changed(k, f.family()))
            self.w[key] = fc
        for key, text in (('uppercase', _('Title in capitals')), ('show_series', _('Show the series')),
                          ('use_image', _('Use the current cover as artwork')),
                          ('author_first', _('Author above the title')),
                          ('auto_color', _('Automatic colour (white or black depending on the background)')),
                          ('italic_title', _('Title in italics'))):
            ch = QCheckBox(text)
            ch.toggled.connect(lambda v, k=key: self.opt_changed(k, v))
            self.w[key] = ch

        order = ['template', 'preset', 'marks', 'ribbon_text', 'ribbon_pos', 'seal_text', 'logo', 'logo_size', 'seal_pos',
                 'accent', 'opacity', 'band_pos', 'bg', 'foil', 'fg', 'fg2', 'pattern',
                 'pattern_size', 'label', 'use_image', 'top_text', 'collection', 'serif', 'sans', 'author_first',
                 'auto_color', 'subtitle', 'italic_title', 'uppercase', 'show_series']
        order += [k for k in self.w if k not in order]   # cualquier control nuevo también tiene su fila
        for r, key in enumerate(order):
            lab = QLabel()
            self.row_labels[key] = lab
            self.style_grid.addWidget(lab, r, 0)
            self.style_grid.addWidget(self.w[key], r, 1)

        g = QGroupBox(_('General'))
        gl = QGridLayout(g)
        self.size_combo = QComboBox()
        for val, text in SIZES:
            self.size_combo.addItem(text, val)
        i = self.size_combo.findData(prefs['size'])
        self.size_combo.setCurrentIndex(max(0, i))
        self.size_combo.currentIndexChanged.connect(lambda i: self.schedule())
        gl.addWidget(QLabel(_('Size:')), 0, 0)
        gl.addWidget(self.size_combo, 0, 1)
        self.backup_check = QCheckBox(_('Back up the original cover before replacing it'))
        self.backup_check.setChecked(prefs['backup'])
        gl.addWidget(self.backup_check, 1, 0, 1, 2)
        self.vary_check = QCheckBox(_('When applying to several books, vary the palette per book'))
        self.vary_check.setChecked(prefs['vary'])
        gl.addWidget(self.vary_check, 2, 0, 1, 2)
        self.inside_combo = QComboBox()
        for val, text in (('none', _("Don't touch the book files")),
                          ('exlibris', _('Add an ex libris page (ribbon and seal only)')),
                          ('cover', _('Replace the cover inside the book (EPUB, KEPUB, AZW3)'))):
            self.inside_combo.addItem(text, val)
        inside = prefs['inside'] or ('cover' if prefs['embed'] else 'none')
        self.inside_combo.setCurrentIndex(max(0, self.inside_combo.findData(inside)))
        self.inside_combo.setToolTip(_(
            'Ex libris page: a new page with the ribbon and seal configured in “Stamp over the cover” is added '
            'to the EPUB/KEPUB; the cover of the book is not changed and applying again does not duplicate it. '
            'Replace the cover: calibre embeds the metadata, so the new cover becomes the first page. '
            'Neither option creates an ORIGINAL_EPUB copy.'))
        gl.addWidget(QLabel(_('Inside the book:')), 3, 0)
        gl.addWidget(self.inside_combo, 3, 1)
        self.exlibris_pos = QComboBox()
        for val, text in (('after_cover', _('After the cover')), ('first', _('As the first page'))):
            self.exlibris_pos.addItem(text, val)
        self.exlibris_pos.setCurrentIndex(max(0, self.exlibris_pos.findData(prefs['exlibris_pos'])))
        gl.addWidget(QLabel(_('Ex libris page:')), 4, 0)
        gl.addWidget(self.exlibris_pos, 4, 1)
        self.exlibris_preview_btn = QPushButton(_('Preview the ex libris page…'))
        self.exlibris_preview_btn.clicked.connect(self.preview_exlibris)
        gl.addWidget(self.exlibris_preview_btn, 5, 1)
        self.inside_combo.currentIndexChanged.connect(lambda i: self.update_inside_enabled())
        self.update_inside_enabled()
        ol.addWidget(g)

        g = QGroupBox(_('Finish'))
        gl = QGridLayout(g)
        fin = dict(prefs.defaults['finish'], **(prefs['finish'] or {}))
        self.hc_check = QCheckBox(_('Hardcover effect (spine with hinge)'))
        self.hc_check.setChecked(bool(fin.get('hardcover')))
        gl.addWidget(self.hc_check, 0, 0, 1, 2)
        self.hc_strength = QComboBox()
        for val, text in (('soft', _('Soft')), ('normal', _('Normal')), ('strong', _('Strong'))):
            self.hc_strength.addItem(text, val)
        self.hc_strength.setCurrentIndex(max(0, self.hc_strength.findData(fin.get('strength', 'normal'))))
        gl.addWidget(QLabel(_('Strength:')), 1, 0)
        gl.addWidget(self.hc_strength, 1, 1)
        self.hc_rtl = QCheckBox(_('Spine on the right (Arabic, Hebrew, Persian)'))
        self.hc_rtl.setChecked(bool(fin.get('rtl')))
        gl.addWidget(self.hc_rtl, 2, 0, 1, 2)
        self.b3d_check = QCheckBox(_('Present as a 3D book (hardcover with spine and pages)'))
        self.b3d_check.setChecked(bool(fin.get('book3d')))
        self.b3d_check.setToolTip(_('The cover becomes the picture of a book seen at an angle. '
                                    'Uses the engine of the 3D Cover plugin.'))
        gl.addWidget(self.b3d_check, 3, 0, 1, 2)
        self.b3d_angle = QSpinBox()
        self.b3d_angle.setRange(0, 60)
        self.b3d_angle.setSuffix('°')
        self.b3d_angle.setValue(int(fin.get('angle', 30)))
        gl.addWidget(QLabel(_('Angle:')), 4, 0)
        gl.addWidget(self.b3d_angle, 4, 1)
        self.b3d_thick = QSpinBox()
        self.b3d_thick.setRange(5, 50)
        self.b3d_thick.setSuffix(' %')
        self.b3d_thick.setValue(int(fin.get('thickness', 20)))
        self.b3d_thick.setToolTip(_('Thickness of the book, as a % of the cover width.'))
        gl.addWidget(QLabel(_('Thickness:')), 5, 0)
        gl.addWidget(self.b3d_thick, 5, 1)
        self.b3d_spine = QComboBox()
        for val, text in (('classic', _('Classic (raised bands, gold lettering)')), ('title', _('With title')),
                          ('stretch', _('Continues the artwork')), ('plain', _('Plain'))):
            self.b3d_spine.addItem(text, val)
        self.b3d_spine.setCurrentIndex(max(0, self.b3d_spine.findData(fin.get('spine', 'classic'))))
        gl.addWidget(QLabel(_('Spine:')), 6, 0)
        gl.addWidget(self.b3d_spine, 6, 1)
        self.rc_check = QCheckBox(_('Rounded corners (like reading apps)'))
        self.rc_check.setChecked(bool(fin.get('rounded')))
        gl.addWidget(self.rc_check, 10, 0, 1, 2)
        self.rc_radius = QSpinBox()
        self.rc_radius.setRange(1, 12)
        self.rc_radius.setSuffix(' %')
        self.rc_radius.setValue(int(fin.get('radius', 4)))
        self.rc_radius.setToolTip(_('Radius of the corners, as a % of the cover width.'))
        gl.addWidget(QLabel(_('Radius:')), 11, 0)
        gl.addWidget(self.rc_radius, 11, 1)
        self.b3d_bg = QComboBox()
        for val, text in (('grid', _('Cover grid colour')), ('transparent', _('Transparent (PNG)')),
                          ('color', _('Chosen colour'))):
            self.b3d_bg.addItem(text, val)
        self.b3d_bg.setCurrentIndex(max(0, self.b3d_bg.findData(fin.get('background', 'grid'))))
        self.b3d_bg_color = ColorButton()
        self.b3d_bg_color.set_color(fin.get('background_color') or '#ffffff')
        gl.addWidget(QLabel(_('Background (3D / corners):')), 7, 0)
        gl.addWidget(self.b3d_bg, 7, 1)
        gl.addWidget(self.b3d_bg_color, 8, 1)
        self.b3d_shadow = QCheckBox(_('Shadow'))
        self.b3d_shadow.setChecked(bool(fin.get('shadow', True)))
        gl.addWidget(self.b3d_shadow, 9, 0, 1, 2)
        for wdg in (self.hc_check, self.hc_rtl, self.b3d_check, self.b3d_shadow, self.rc_check):
            wdg.toggled.connect(lambda v: self.finish_changed())
        for wdg in (self.hc_strength, self.b3d_spine, self.b3d_bg):
            wdg.currentIndexChanged.connect(lambda i: self.finish_changed())
        for wdg in (self.b3d_angle, self.b3d_thick, self.rc_radius):
            wdg.valueChanged.connect(lambda v: self.finish_changed())
        self.b3d_bg_color.color_changed.connect(lambda c: self.finish_changed())
        self.update_finish_enabled()
        ol.addWidget(g)
        ol.addStretch(1)
        for cb in holder.findChildren(QComboBox):
            cb.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            cb.setMinimumContentsLength(8)

        # botones
        bl = QHBoxLayout()
        about = QPushButton(_('About'))
        about.clicked.connect(self.show_about)
        bl.addWidget(about)
        self.restore_btn = QPushButton(_('Restore original cover'))
        self.restore_btn.clicked.connect(self.restore_original)
        bl.addWidget(self.restore_btn)
        exp = QPushButton(_('Export image…'))
        exp.clicked.connect(self.export_image)
        bl.addWidget(exp)
        bl.addStretch(1)
        self.apply_one = QPushButton(_('Apply to this book'))
        self.apply_one.clicked.connect(lambda: self.apply_ids([self.ids[self.idx]]))
        bl.addWidget(self.apply_one)
        self.apply_all = QPushButton(_('Apply to the %d selected') % len(self.ids))
        self.apply_all.clicked.connect(lambda: self.apply_ids(list(self.ids)))
        self.apply_all.setVisible(len(self.ids) > 1)
        bl.addWidget(self.apply_all)
        close = QPushButton(_('Close'))
        close.clicked.connect(self.reject)
        bl.addWidget(close)
        root.addLayout(bl)

        self.prev_btn.setVisible(len(self.ids) > 1)
        self.next_btn.setVisible(len(self.ids) > 1)
        self.style_list.blockSignals(True)
        self.style_list.setCurrentRow([s for s, _unused in STYLES].index(self.cur_style))
        self.style_list.blockSignals(False)

    # ------------------------------------------------------------ opciones
    def load_style_widgets(self):
        self.loading = True
        try:
            st = self.cur_style
            o = self.opts[st]
            visible = set(STYLE_ROWS[st])
            for key, widget in self.w.items():
                show = key in visible
                widget.setVisible(show)
                self.row_labels[key].setVisible(show)
                lab = ROW_LABELS.get(key, '')
                if isinstance(lab, dict):
                    lab = lab.get(st, '')
                self.row_labels[key].setText(lab)
            pc = self.w['preset']
            pc.clear()
            pc.addItem(_('— Choose a palette —'), None)
            for i, (name, _unused) in enumerate(PRESETS.get(st, [])):
                pc.addItem(name, i)
            for key in ('bg', 'fg', 'fg2', 'accent'):
                if key in o:
                    self.w[key].set_color(o[key])
            if 'opacity' in o:
                self.w['opacity'].setValue(int(o['opacity']))
            self.w['top_text'].setText(o.get('top_text', ''))
            self.w['subtitle'].setText(o.get('subtitle', ''))
            for key in ('ribbon_text', 'seal_text'):
                self.w[key].setText(o.get(key, ''))
            if 'logo_size' in o:
                self.w['logo_size'].setValue(int(o['logo_size']))
            self.update_logo_label()
            for key in ('foil', 'pattern', 'pattern_size', 'label', 'band_pos', 'ribbon_pos', 'seal_pos', 'marks'):
                if key in o:
                    cb = self.w[key]
                    cb.setCurrentIndex(max(0, cb.findData(o[key])))
            self.w['collection'].setText(o.get('collection', ''))
            for key in ('serif', 'sans'):
                if key in o:
                    self.w[key].setCurrentFont(QFont(o[key]))
            for key in ('uppercase', 'show_series', 'use_image', 'author_first', 'auto_color', 'italic_title'):
                if key in o:
                    self.w[key].setChecked(bool(o[key]))
            if st == 'custom':
                self.fill_templates()
            self.update_fg_enabled()
            self.update_marks_enabled()
            self.help_label.setText(STYLE_HELP.get(st, ''))
        finally:
            self.loading = False

    def update_logo_label(self):
        path = self.opts['stamp'].get('logo_path') or ''
        if path and os.path.exists(path):
            self.logo_label.setText(os.path.basename(path))
            self.logo_label.setToolTip(path)
        else:
            self.logo_label.setText(_('(none: a seal with the text is drawn)'))
            self.logo_label.setToolTip('')

    def choose_logo(self):
        path, _unused = QFileDialog.getOpenFileName(self, _('Choose logo'), os.path.expanduser('~'),
                                                    _('Images (*.png *.jpg *.jpeg *.webp *.svg)'))
        if not path:
            return
        if path.lower().endswith('.svg'):
            with open(path, 'rb') as f:
                data, ext = rasterize_image(f.read(), path, 800, 800)
            if data is None:
                return error_dialog(self, _('Cover Styles'), _('Could not read that image.'), show=True)
            out = os.path.join(backup_dir('logos'), os.path.splitext(os.path.basename(path))[0] + '.png')
            with open(out, 'wb') as f:
                f.write(data)
            path = out
        self.opts['stamp']['logo_path'] = path
        self.update_logo_label()
        self.schedule()

    def clear_logo(self):
        self.opts['stamp']['logo_path'] = ''
        self.update_logo_label()
        self.schedule()

    def update_marks_enabled(self):
        marks = self.opts['stamp'].get('marks', 'both')
        ribbon, seal = marks in ('ribbon', 'both'), marks in ('seal', 'both')
        for key in ('ribbon_text', 'ribbon_pos', 'accent', 'fg'):
            if self.cur_style == 'stamp':
                self.w[key].setEnabled(ribbon)
                self.row_labels[key].setEnabled(ribbon)
        for key in ('seal_text', 'logo', 'logo_size', 'seal_pos', 'fg2', 'auto_color'):
            self.w[key].setEnabled(seal or self.cur_style != 'stamp')
            self.row_labels[key].setEnabled(seal or self.cur_style != 'stamp')
        if self.cur_style != 'stamp':
            for key in ('accent', 'fg'):
                self.row_labels[key].setEnabled(True)
                if key != 'fg' or self.cur_style not in ('clothbound', 'collector'):
                    self.w[key].setEnabled(True)

    def update_fg_enabled(self):
        if self.cur_style in ('clothbound', 'collector'):
            self.w['fg'].setEnabled(self.opts[self.cur_style].get('foil') == 'color')
        else:
            self.w['fg'].setEnabled(True)

    def opt_changed(self, key, value):
        if self.loading:
            return
        self.opts[self.cur_style][key] = value
        if key == 'seal_pos':
            # elegir una posición en el desplegable descarta los clics hechos en la vista previa
            for ov in self.overrides.values():
                ov.pop('seal_xy', None)
        if key == 'foil':
            self.update_fg_enabled()
        if key == 'marks':
            self.update_marks_enabled()
        self.schedule()

    def preset_chosen(self, i):
        data = self.w['preset'].itemData(i)
        if data is None:
            return
        name, values = PRESETS[self.cur_style][data]
        self.opts[self.cur_style].update(values)
        self.load_style_widgets()
        self.w['preset'].setCurrentIndex(i)
        self.schedule()

    def style_changed(self, row):
        if row < 0:
            return
        self.cur_style = STYLES[row][0]
        self.load_style_widgets()
        self.schedule()

    # --------------------------------------------------------------- libros
    def get_meta(self, book_id):
        if book_id not in self.meta_cache:
            mi = self.db.get_metadata(book_id, get_cover=False)
            self.meta_cache[book_id] = {
                'title': mi.title or '',
                'authors': join_authors(mi.authors),
                'series': mi.series or '',
                'series_index': mi.series_index,
                'cover': self.original_cover(book_id),
                '_mi': mi,
            }
        m = dict(self.meta_cache[book_id])
        ov = self.overrides.get(book_id, {})
        m.update(ov)
        m['format'] = self.make_formatter(m.pop('_mi'), ov)
        return m

    def make_formatter(self, mi, ov):
        def fmt(template):
            from calibre.ebooks.metadata.book.formatter import SafeFormat
            book = mi
            if ov:
                book = mi.deepcopy_metadata()
                if ov.get('title'):
                    book.title = ov['title']
                if ov.get('authors'):
                    book.authors = [ov['authors']]
            return SafeFormat().safe_format(template, book, 'ERROR', book)
        return fmt

    def backup_path(self, book_id):
        return os.path.join(backup_dir(self.db.library_id), '%d.jpg' % book_id)

    def original_cover(self, book_id):
        path = self.backup_path(book_id)
        if os.path.exists(path):
            with open(path, 'rb') as f:
                return f.read()
        return self.db.cover(book_id)

    def load_book(self):
        bid = self.ids[self.idx]
        m = self.get_meta(bid)
        self.title_edit.setText(m['title'])
        self.author_edit.setText(m['authors'])
        self.nav_label.setText(_('Book %d of %d: %s') % (self.idx + 1, len(self.ids), m['title']))
        self.prev_btn.setEnabled(self.idx > 0)
        self.next_btn.setEnabled(self.idx < len(self.ids) - 1)
        self.restore_btn.setEnabled(os.path.exists(self.backup_path(bid)))
        self.update_thumbnails()
        self.schedule()

    def move_book(self, delta):
        self.idx = max(0, min(len(self.ids) - 1, self.idx + delta))
        self.load_book()

    def texts_edited(self):
        bid = self.ids[self.idx]
        self.overrides.setdefault(bid, {}).update({'title': self.title_edit.text(),
                                                   'authors': self.author_edit.text()})
        self.schedule()

    def preview_clicked(self, fx, fy, right):
        if self.cur_style != 'stamp' or self.b3d_check.isChecked():
            return
        ov = self.overrides.setdefault(self.ids[self.idx], {})
        if right:
            ov.pop('seal_xy', None)
        else:
            ov['seal_xy'] = [fx, fy]
        self.timer.stop()
        self.update_preview(thumb=False)

    def reset_texts(self):
        bid = self.ids[self.idx]
        self.overrides.pop(bid, None)
        self.load_book()

    # ------------------------------------------------------------- dibujar
    def cover_size(self, style=None):
        val = self.size_combo.currentData() or 'auto'
        if val == 'auto':
            tpl = self.templates.get(self.current_tid()) if (style or self.cur_style) == 'custom' else None
            size = (tpl or {}).get('size')
            if size and len(size) == 2 and size[0] > 0 and size[1] > 0:
                return int(size[0]), int(size[1])
            val = '1200x1800'
        w, h = val.split('x')
        return int(w), int(h)

    def schedule(self):
        self.timer.start()

    def finish(self):
        return {'hardcover': self.hc_check.isChecked(), 'strength': self.hc_strength.currentData(),
                'rtl': self.hc_rtl.isChecked(), 'book3d': self.b3d_check.isChecked(),
                'angle': self.b3d_angle.value(), 'thickness': self.b3d_thick.value(),
                'spine': self.b3d_spine.currentData(), 'background': self.b3d_bg.currentData(),
                'background_color': self.b3d_bg_color.color(), 'shadow': self.b3d_shadow.isChecked(),
                'rounded': self.rc_check.isChecked(), 'radius': self.rc_radius.value()}

    def update_finish_enabled(self):
        hc, b3 = self.hc_check.isChecked(), self.b3d_check.isChecked()
        self.hc_strength.setEnabled(hc)
        self.hc_rtl.setEnabled(hc or b3)
        rc = self.rc_check.isChecked()
        for wdg in (self.b3d_angle, self.b3d_thick, self.b3d_spine, self.b3d_shadow):
            wdg.setEnabled(b3)
        self.rc_radius.setEnabled(rc and not b3)
        self.b3d_bg.setEnabled(b3 or rc)
        self.b3d_bg_color.setEnabled((b3 or rc) and self.b3d_bg.currentData() == 'color')

    def corner_background(self):
        ''' Fondo de las esquinas redondeadas: None = transparente. '''
        bg = self.b3d_bg.currentData()
        if bg == 'transparent':
            return None
        if bg == 'color':
            return self.b3d_bg_color.color()
        from calibre_plugins.cover_styles.present3d import grid_background_color
        return '#%02x%02x%02x' % grid_background_color()

    def apply_corners(self, img):
        return round_corners(img, self.rc_radius.value() / 100.0, self.corner_background())

    def finish_changed(self):
        self.update_finish_enabled()
        self.schedule()

    def to_book3d(self, img, meta):
        ''' Convierte la portada plana (QImage) en el libro 3D. Devuelve (bytes PNG, transparente). '''
        from calibre_plugins.cover_styles.present3d import make_book3d
        fin = self.finish()
        c = QColor(fin['background_color'])
        opts = dict(fin, background_color=(c.red(), c.green(), c.blue()))
        return make_book3d(image_to_png(img), meta, opts)

    def update_thumbnails(self):
        meta = self.get_meta(self.ids[self.idx])
        for row, (sid, _unused) in enumerate(STYLES):
            cw, ch = self.cover_size(sid)
            img = render_cover(sid, meta, self.style_opts(sid), 144, max(100, min(300, int(144 * ch / cw))))
            self.style_list.item(row).setIcon(QIcon(QPixmap.fromImage(img)))

    def update_preview(self, thumb=True):
        fw, fh = self.cover_size()
        dpr = self.devicePixelRatioF() if hasattr(self, 'devicePixelRatioF') else 1.0
        avail = self.preview.size()
        scale = min((avail.width() - 12) / fw, (avail.height() - 12) / fh) * dpr
        pw, ph = max(60, int(fw * scale)), max(90, int(fh * scale))
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            meta = self.get_meta(self.ids[self.idx])
            img = render_cover(self.cur_style, meta, self.style_opts(self.cur_style), pw, ph, self.finish())
            if self.rc_check.isChecked() and not self.b3d_check.isChecked():
                img = self.apply_corners(img)
            if self.b3d_check.isChecked():
                data, _unused = self.to_book3d(img, meta)
                img = QImage()
                img.loadFromData(data)
                img = img.scaled(int(avail.width() * dpr) - 12, int(avail.height() * dpr) - 12,
                                 Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        except Exception as e:
            import traceback
            QApplication.restoreOverrideCursor()
            return error_dialog(self, _('Cover Styles'), _('Could not generate the cover: %s') % e,
                                det_msg=traceback.format_exc(), show=True)
        QApplication.restoreOverrideCursor()
        pm = QPixmap.fromImage(img)
        pm.setDevicePixelRatio(dpr)
        self.preview.setPixmap(pm)
        # la miniatura del estilo actual también se actualiza
        row = self.style_list.currentRow()
        if thumb and row >= 0:
            small = render_cover(self.cur_style, self.get_meta(self.ids[self.idx]), self.style_opts(self.cur_style),
                                 144, max(100, min(300, int(144 * fh / fw))))
            self.style_list.item(row).setIcon(QIcon(QPixmap.fromImage(small)))

    def resizeEvent(self, ev):
        QDialog.resizeEvent(self, ev)
        self.schedule()

    def render_full(self, book_id, vary=False):
        meta = self.get_meta(book_id)
        o = self.style_opts(self.cur_style)
        if vary:
            o = vary_options(self.cur_style, o, meta)
        w, h = self.cover_size()
        return render_cover(self.cur_style, meta, o, w, h, self.finish())

    def final_cover(self, book_id, vary=False):
        ''' Devuelve (bytes, transparente) listos para guardar como portada. '''
        img = self.render_full(book_id, vary)
        if self.b3d_check.isChecked():
            return self.to_book3d(img, self.get_meta(book_id))
        if self.rc_check.isChecked():
            return image_to_png(self.apply_corners(img)), self.corner_background() is None
        return image_to_jpeg(img), False

    # ----------------------------------------------------------- plantillas
    def current_tid(self):
        tid = self.opts['custom'].get('template')
        if tid not in self.templates:
            tid = next(iter(self.templates), '')
        return tid

    def style_opts(self, sid):
        o = self.opts[sid]
        if sid == 'custom':
            o = dict(o, _tpl=self.templates.get(self.current_tid()))
        return o

    def fill_templates(self):
        was = self.loading
        self.loading = True
        try:
            self.tpl_combo.clear()
            for tid, tpl in sorted(self.templates.items(), key=lambda x: x[1].get('name', '').lower()):
                self.tpl_combo.addItem(tpl.get('name') or tid, tid)
            self.tpl_combo.setCurrentIndex(max(0, self.tpl_combo.findData(self.current_tid())))
        finally:
            self.loading = was

    def template_chosen(self, i):
        if self.loading or i < 0:
            return
        self.opts['custom']['template'] = self.tpl_combo.itemData(i)
        self.schedule()

    def templates_changed(self, select=None):
        self.templates = T.load_all()
        if select:
            self.opts['custom']['template'] = select
        self.fill_templates()
        self.update_thumbnails()
        self.schedule()

    def open_editor(self, tpl, tid):
        from calibre_plugins.cover_styles.template_editor import TemplateEditor
        size = tuple(tpl.get('size') or ()) or self.cover_size()
        d = TemplateEditor(self, tpl, tid, set(self.templates), self.get_meta(self.ids[self.idx]),
                           size, self.icon)
        if d.exec() == QDialog.DialogCode.Accepted:
            self.templates_changed(d.tid)

    def tpl_new(self):
        self.open_editor(T.new_template(), None)

    def tpl_edit(self):
        tid = self.current_tid()
        if not tid:
            return self.tpl_new()
        self.open_editor(self.templates[tid], tid)

    def tpl_duplicate(self):
        tid = self.current_tid()
        if not tid:
            return
        src = self.templates[tid]
        tpl = {k: v for k, v in src.items() if not k.startswith('_')}
        tpl['name'] = src.get('name', tid) + ' (copia)'
        new = T.unique_id(tpl['name'], self.templates)
        ext = os.path.splitext(src.get('image') or 'x.png')[1].lstrip('.') or 'png'
        tpl['image'] = ''
        T.save(new, tpl, src.get('_image_data'), ext)
        self.templates_changed(new)

    def tpl_delete(self):
        tid = self.current_tid()
        if not tid:
            return
        if question_dialog(self, _('My templates'), _('Delete the template “%s”?') % self.templates[tid].get('name', tid)):
            T.delete(tid)
            self.templates_changed()

    def tpl_import(self):
        paths, _unused = QFileDialog.getOpenFileNames(
            self, _('Import templates'), os.path.expanduser('~'),
            _('Templates or Generate Cover settings (*.zip *.json)'))
        from calibre_plugins.cover_styles import gc_import
        last, count, notes = None, 0, []
        for path in paths:
            try:
                if T.is_own_template(path):
                    last = T.import_zip(path, self.templates)
                    count += 1
                else:
                    ids, n = gc_import.import_file(path, self.templates, rasterize_image)
                    notes.extend(n)
                    count += len(ids)
                    last = ids[-1] if ids else last
                self.templates = T.load_all()
            except Exception as e:
                error_dialog(self, _('My templates'), _('Could not import %s: %s') % (os.path.basename(path), e),
                             show=True)
        if last:
            self.templates_changed(last)
        if count:
            msg = _('%d template(s) imported.') % count
            if notes:
                msg += '\n\n' + '\n'.join(notes)
            info_dialog(self, _('My templates'), msg, show=True, show_copy_button=False)

    def tpl_export(self):
        tid = self.current_tid()
        if not tid:
            return
        path, _unused = QFileDialog.getSaveFileName(self, _('Export template'),
                                              os.path.join(os.path.expanduser('~'), tid + '.zip'),
                                              _('Template (*.zip)'))
        if path:
            if not path.lower().endswith('.zip'):
                path += '.zip'
            T.export_zip(tid, path)
            info_dialog(self, _('My templates'), _('Template exported. It can be shared and imported on another computer with '
                                                  '“Import…”.'), show=True, show_copy_button=False)

    # ------------------------------------------------------------- acciones
    def apply_ids(self, ids):
        if len(ids) > 1 and not question_dialog(
                self, _('Cover Styles'),
                _('The cover of %d books will be replaced with the “%s” style. Continue?') % (
                    len(ids), dict(STYLES)[self.cur_style])):
            return
        vary = self.vary_check.isChecked() and len(ids) > 1
        prog = None
        if len(ids) > 1:
            prog = QProgressDialog(_('Generating covers…'), _('Cancel'), 0, len(ids), self)
            prog.setWindowModality(Qt.WindowModality.WindowModal)
            prog.setMinimumDuration(0)
        done = []
        try:
            for n, bid in enumerate(ids):
                if prog is not None:
                    if prog.wasCanceled():
                        break
                    prog.setValue(n)
                    QApplication.processEvents()
                data, transparent = self.final_cover(bid, vary)
                if self.backup_check.isChecked():
                    self.make_backup(bid)
                if transparent:
                    from calibre_plugins.cover_styles.present3d import set_cover_keep_alpha
                    set_cover_keep_alpha(self.db, bid, data)
                else:
                    self.db.set_cover({bid: data})
                done.append(bid)
        except Exception as e:
            import traceback
            error_dialog(self, _('Cover Styles'), _('Could not generate the cover: %s') % e,
                         det_msg=traceback.format_exc(), show=True)
        finally:
            if prog is not None:
                prog.setValue(len(ids))
        inside = self.inside_combo.currentData()
        if done and inside == 'cover':
            self.embed_in_books(done)
        elif done and inside == 'exlibris':
            self.add_exlibris_pages(done)
        if done:
            self.refresh_gui(done)
            self.restore_btn.setEnabled(os.path.exists(self.backup_path(self.ids[self.idx])))
            if len(done) > 1:
                info_dialog(self, _('Cover Styles'), _('Done: %d covers updated.') % len(done),
                            show=True, show_copy_button=False)

    def update_inside_enabled(self):
        ex = self.inside_combo.currentData() == 'exlibris'
        self.exlibris_pos.setEnabled(ex)
        self.exlibris_preview_btn.setEnabled(ex)

    def exlibris_png(self):
        return image_to_png(render_exlibris(self.style_opts('stamp')))

    def preview_exlibris(self):
        img = render_exlibris(self.style_opts('stamp'), 600, 900)
        d = QDialog(self)
        d.setWindowTitle(_('Ex libris page'))
        lay = QVBoxLayout(d)
        lab = QLabel()
        lab.setPixmap(QPixmap.fromImage(img).scaled(400, 600, Qt.AspectRatioMode.KeepAspectRatio,
                                                    Qt.TransformationMode.SmoothTransformation))
        lab.setFrameShape(QFrame.Shape.StyledPanel)
        lay.addWidget(lab)
        note = QLabel(_('The ribbon and seal are the ones configured in the “Stamp over the cover” style.'))
        note.setWordWrap(True)
        lay.addWidget(note)
        b = QPushButton(_('Close'))
        b.clicked.connect(d.accept)
        lay.addWidget(b)
        d.exec()

    def add_exlibris_pages(self, ids):
        from calibre_plugins.cover_styles.exlibris import add_exlibris
        data = self.exlibris_png()
        pos = self.exlibris_pos.currentData()
        errors, without = [], []
        prog = QProgressDialog(_('Adding the ex libris page…'), _('Cancel'), 0, len(ids), self)
        prog.setWindowModality(Qt.WindowModality.WindowModal)
        prog.setMinimumDuration(0)
        try:
            for n, bid in enumerate(ids):
                if prog.wasCanceled():
                    break
                prog.setValue(n)
                QApplication.processEvents()
                changed, errs = add_exlibris(self.db, bid, data, pos)
                title = self.get_meta(bid)['title']
                errors.extend('%s — %s' % (title, e) for e in errs)
                if not changed and not errs:
                    without.append(title)
        finally:
            prog.setValue(len(ids))
        if errors:
            error_dialog(self, _('Cover Styles'), _('The ex libris page could not be added to some books.'),
                         det_msg='\n'.join(errors), show=True)
        if without:
            info_dialog(self, _('Cover Styles'), _('These books have no EPUB or KEPUB format, so they did not '
                                                     'get the ex libris page:') + '\n\n' + '\n'.join(without[:30]),
                        show=True, show_copy_button=False)

    def embed_in_books(self, ids):
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        errors = []
        try:
            self.db.embed_metadata(ids, only_fmts={'EPUB', 'KEPUB', 'AZW3'},
                                   report_error=lambda mi, fmt, tb: errors.append('%s (%s)' % (mi.title, fmt)))
        except TypeError:
            self.db.embed_metadata(ids)
        except Exception as e:
            errors.append(str(e))
        finally:
            QApplication.restoreOverrideCursor()
        if errors:
            error_dialog(self, _('Cover Styles'), _('The cover could not be written inside some books.'),
                         det_msg='\n'.join(errors), show=True)

    def make_backup(self, book_id):
        path = self.backup_path(book_id)
        if os.path.exists(path):
            return
        data = self.db.cover(book_id)
        if data:
            with open(path, 'wb') as f:
                f.write(data)

    def restore_original(self):
        bid = self.ids[self.idx]
        path = self.backup_path(bid)
        if not os.path.exists(path):
            return info_dialog(self, _('Cover Styles'), _('There is no saved copy of the original cover of this book.'),
                               show=True, show_copy_button=False)
        with open(path, 'rb') as f:
            data = f.read()
        self.db.set_cover({bid: data})
        os.remove(path)
        try:
            from calibre_plugins.cover_styles.exlibris import remove_exlibris
            remove_exlibris(self.db, bid)
        except Exception:
            pass
        self.meta_cache.pop(bid, None)
        self.refresh_gui([bid])
        self.load_book()
        info_dialog(self, _('Cover Styles'), _('The original cover was restored.'), show=True,
                    show_copy_button=False)

    def refresh_gui(self, ids):
        view = self.gui.library_view
        try:
            view.model().refresh_ids(ids, current_row=view.currentIndex().row())
        except Exception:
            view.model().refresh_ids(ids)
        if hasattr(self.gui, 'refresh_cover_browser'):
            try:
                self.gui.refresh_cover_browser()
            except Exception:
                pass

    def export_image(self):
        bid = self.ids[self.idx]
        meta = self.get_meta(bid)
        name = ''.join(c for c in (meta['title'] or 'portada') if c not in '\\/:*?"<>|').strip() or 'portada'
        path, _unused = QFileDialog.getSaveFileName(self, _('Export cover'),
                                              os.path.join(os.path.expanduser('~'), name + '.png'),
                                              _('PNG image (*.png);;JPEG image (*.jpg *.jpeg)'))
        if not path:
            return
        data, _unused = self.final_cover(bid)
        img = QImage()
        img.loadFromData(data)
        if not img.save(path):
            error_dialog(self, _('Cover Styles'), _('Could not save the image.'), show=True)

    def show_about(self):
        from calibre_plugins.cover_styles import CoverStylesBase
        from calibre_plugins.cover_styles.about import AboutDialog
        AboutDialog(self, self.icon, CoverStylesBase.version).exec()

    def done(self, r):
        prefs['options'] = self.opts
        prefs['style'] = self.cur_style
        prefs['size'] = self.size_combo.currentData()
        prefs['backup'] = self.backup_check.isChecked()
        prefs['vary'] = self.vary_check.isChecked()
        prefs['finish'] = self.finish()
        prefs['inside'] = self.inside_combo.currentData()
        prefs['embed'] = prefs['inside'] == 'cover'
        prefs['exlibris_pos'] = self.exlibris_pos.currentData()
        if hasattr(self, 'save_geometry'):
            self.save_geometry(gprefs, 'cover_styles_dialog')
        try:
            gprefs['cover_styles_splitter'] = bytearray(self.splitter.saveState())
        except Exception:
            pass
        QDialog.done(self, r)
