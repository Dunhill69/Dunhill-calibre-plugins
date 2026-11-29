#!/usr/bin/env python
# -*- coding: utf-8 -*-

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

try:
    load_translations()
except NameError:
    pass

import copy
import os

from qt.core import (
    Qt, QDialog, QHBoxLayout, QVBoxLayout, QGridLayout, QLabel, QPushButton, QComboBox, QLineEdit,
    QCheckBox, QFontComboBox, QFont, QColor, QDoubleSpinBox, QSpinBox, QGroupBox, QTimer, QPixmap,
    QPainter, QPen, QBrush, QRectF, QPointF, QFrame, QFileDialog, QSizePolicy, QDialogButtonBox,
    QImage, pyqtSignal)

from calibre.gui2 import error_dialog

from calibre_plugins.cover_styles import templates as T
from calibre_plugins.cover_styles.renderer import render_cover

ZONE_COLORS = {'title': '#e53935', 'author': '#1e88e5', 'series': '#43a047', 'text': '#fb8c00',
               'cover': '#8e24aa'}


class ZoneCanvas(QLabel):
    ''' Vista previa donde se dibujan (arrastrando) o se mueven las zonas. '''
    rect_changed = pyqtSignal(object)   # [x, y, w, h] en fracciones
    drag_finished = pyqtSignal()

    def __init__(self, parent=None):
        QLabel.__init__(self, parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumSize(340, 510)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.base = None          # QPixmap renderizado (sin marcas)
        self.zones = {}
        self.current = 'title'
        self.start = None
        self.mode = None
        self.orig = None

    def pm_rect(self):
        if self.base is None:
            return QRectF(0, 0, 1, 1)
        dpr = self.base.devicePixelRatio() or 1.0
        pw, ph = self.base.width() / dpr, self.base.height() / dpr
        return QRectF((self.width() - pw) / 2, (self.height() - ph) / 2, pw, ph)

    def to_frac(self, pos):
        r = self.pm_rect()
        x = (pos.x() - r.left()) / max(1.0, r.width())
        y = (pos.y() - r.top()) / max(1.0, r.height())
        return min(1.0, max(0.0, x)), min(1.0, max(0.0, y))

    def refresh(self):
        if self.base is None:
            return
        pm = QPixmap(self.base)
        dpr = pm.devicePixelRatio() or 1.0
        W, H = pm.width() / dpr, pm.height() / dpr
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        for key, z in self.zones.items():
            if not z.get('enabled') and key != self.current:
                continue
            x, y, w, h = z['rect']
            r = QRectF(x * W, y * H, w * W, h * H)
            col = QColor(ZONE_COLORS.get(key, '#000000'))
            sel = key == self.current
            pen = QPen(col, 2.5 if sel else 1.2)
            pen.setStyle(Qt.PenStyle.SolidLine if sel else Qt.PenStyle.DashLine)
            p.setPen(pen)
            fill = QColor(col)
            fill.setAlpha(45 if sel else 18)
            p.setBrush(QBrush(fill))
            p.drawRect(r)
            if sel:
                f = p.font()
                f.setPixelSize(11)
                f.setBold(True)
                p.setFont(f)
                p.fillRect(QRectF(r.left(), r.top() - 15, 110, 15), col)
                p.setPen(QColor('#ffffff'))
                p.drawText(QPointF(r.left() + 3, r.top() - 3), T.ZONE_NAMES.get(key, key)[:18])
        p.end()
        self.setPixmap(pm)

    def mousePressEvent(self, ev):
        if ev.button() != Qt.MouseButton.LeftButton or self.current not in self.zones:
            return
        pos = ev.position() if hasattr(ev, 'position') else ev.pos()
        fx, fy = self.to_frac(pos)
        x, y, w, h = self.zones[self.current]['rect']
        self.start = (fx, fy)
        self.orig = [x, y, w, h]
        self.mode = 'move' if (x <= fx <= x + w and y <= fy <= y + h) else 'draw'

    def mouseMoveEvent(self, ev):
        if self.start is None:
            return
        pos = ev.position() if hasattr(ev, 'position') else ev.pos()
        fx, fy = self.to_frac(pos)
        sx, sy = self.start
        if self.mode == 'move':
            x, y, w, h = self.orig
            nx = min(1 - w, max(0.0, x + fx - sx))
            ny = min(1 - h, max(0.0, y + fy - sy))
            rect = [nx, ny, w, h]
        else:
            rect = [min(sx, fx), min(sy, fy), abs(fx - sx), abs(fy - sy)]
            if rect[2] < 0.01 or rect[3] < 0.01:
                return
        self.zones[self.current]['rect'] = rect
        self.rect_changed.emit(rect)
        self.refresh()

    def mouseReleaseEvent(self, ev):
        if self.start is not None:
            self.start = None
            self.drag_finished.emit()


class TemplateEditor(QDialog):

    def __init__(self, parent, tpl, tid, existing, meta, size, icon=None):
        QDialog.__init__(self, parent)
        self.setWindowTitle(_('Template editor'))
        if icon is not None:
            self.setWindowIcon(icon)
        self.tpl = copy.deepcopy({k: v for k, v in tpl.items() if k != '_image_data'})
        self.image_data = tpl.get('_image_data')
        self.new_image = None
        self.new_ext = None
        self.tid = tid
        self.existing = existing
        self.meta = meta
        self.cw, self.ch = size
        self.loading = False
        self.zone = 'title'
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(150)
        self.timer.timeout.connect(self.render_base)
        self.build()
        self.load_zone()
        self.resize(1050, 760)
        QTimer.singleShot(0, self.render_base)

    # ------------------------------------------------------------------ UI
    def build(self):
        from calibre_plugins.cover_styles.dialog import ColorButton
        root = QVBoxLayout(self)
        main = QHBoxLayout()
        root.addLayout(main, 1)

        left = QVBoxLayout()
        self.canvas = ZoneCanvas(self)
        self.canvas.zones = self.tpl['zones']
        self.canvas.rect_changed.connect(self.rect_dragged)
        self.canvas.drag_finished.connect(self.schedule)
        left.addWidget(self.canvas, 1)
        tip = QLabel(_('Choose a zone on the right and drag over the preview to draw it. Dragging from '
                       'inside the zone moves it.'))
        tip.setWordWrap(True)
        left.addWidget(tip)
        main.addLayout(left, 1)

        right = QVBoxLayout()
        main.addLayout(right)

        g = QGroupBox(_('General'))
        gl = QGridLayout(g)
        self.name_edit = QLineEdit(self.tpl.get('name', ''))
        gl.addWidget(QLabel(_('Name:')), 0, 0)
        gl.addWidget(self.name_edit, 0, 1, 1, 2)
        self.img_label = QLabel(self.tpl.get('image') or _('No image'))
        self.img_label.setWordWrap(True)
        ib = QPushButton(_('Choose image…'))
        ib.clicked.connect(self.choose_image)
        nb = QPushButton(_('Remove'))
        nb.clicked.connect(self.clear_image)
        gl.addWidget(QLabel(_('Background:')), 1, 0)
        gl.addWidget(self.img_label, 1, 1)
        hb = QHBoxLayout()
        hb.addWidget(ib)
        hb.addWidget(nb)
        gl.addLayout(hb, 1, 2)
        self.fit_combo = QComboBox()
        for val, text in (('crop', _('Crop to fill')), ('stretch', _('Stretch')), ('fit', _('Fit whole'))):
            self.fit_combo.addItem(text, val)
        self.fit_combo.setCurrentIndex(max(0, self.fit_combo.findData(self.tpl.get('fit', 'crop'))))
        self.fit_combo.currentIndexChanged.connect(lambda i: self.set_tpl('fit', self.fit_combo.itemData(i)))
        gl.addWidget(QLabel(_('Fit:')), 2, 0)
        gl.addWidget(self.fit_combo, 2, 1, 1, 2)
        self.bg_btn = ColorButton()
        self.bg_btn.set_color(self.tpl.get('bg') or '#ffffff')
        self.bg_btn.color_changed.connect(lambda c: self.set_tpl('bg', c))
        gl.addWidget(QLabel(_('Background colour:')), 3, 0)
        gl.addWidget(self.bg_btn, 3, 1)
        self.asbg_check = QCheckBox(_('Use the image as the background of the whole cover'))
        self.asbg_check.setChecked(self.tpl.get('image_as_bg', True))
        self.asbg_check.setToolTip(_('If unchecked, the image only appears in the “Image” zone when its source is '
                                     '“Template image”.'))
        self.asbg_check.toggled.connect(lambda v: self.set_tpl('image_as_bg', v))
        gl.addWidget(self.asbg_check, 5, 0, 1, 3)
        self.frame_spin = QDoubleSpinBox()
        self.frame_spin.setRange(0, 5)
        self.frame_spin.setDecimals(1)
        self.frame_spin.setSingleStep(0.1)
        self.frame_spin.setSuffix(' %')
        self.frame_spin.setValue(float(self.tpl.get('frame_width') or 0) * 100)
        self.frame_spin.valueChanged.connect(lambda v: self.set_tpl('frame_width', v / 100))
        self.frame_btn = ColorButton()
        self.frame_btn.set_color(self.tpl.get('frame_color') or '#000000')
        self.frame_btn.color_changed.connect(lambda c: self.set_tpl('frame_color', c))
        gl.addWidget(QLabel(_('Frame:')), 6, 0)
        gl.addWidget(self.frame_spin, 6, 1)
        gl.addWidget(self.frame_btn, 6, 2)
        hint = QLabel(_('<small>Ideal: a portrait 2:3 image (e.g. 1200×1800). If the design is an '
                        'SVG/EPS, export it to PNG (for example with Inkscape).</small>'))
        hint.setWordWrap(True)
        gl.addWidget(hint, 4, 0, 1, 3)
        right.addWidget(g)

        g = QGroupBox(_('Zone'))
        zl = QGridLayout(g)
        self.zone_combo = QComboBox()
        for k in T.ZONE_KEYS:
            self.zone_combo.addItem(T.ZONE_NAMES[k], k)
        self.zone_combo.currentIndexChanged.connect(self.zone_chosen)
        zl.addWidget(self.zone_combo, 0, 0, 1, 2)
        self.enabled_check = QCheckBox(_('Show this zone'))
        self.enabled_check.toggled.connect(lambda v: self.set_zone('enabled', v))
        zl.addWidget(self.enabled_check, 0, 2, 1, 2)
        self.pos_spins = []
        for i, lab in enumerate((_('X %'), _('Y %'), _('Width %'), _('Height %'))):
            sp = QDoubleSpinBox()
            sp.setRange(0, 100)
            sp.setDecimals(1)
            sp.setSingleStep(0.5)
            sp.valueChanged.connect(self.spins_changed)
            zl.addWidget(QLabel(lab), 1 + i // 2, (i % 2) * 2)
            zl.addWidget(sp, 1 + i // 2, (i % 2) * 2 + 1)
            self.pos_spins.append(sp)
        right.addWidget(g)

        # propiedades de texto
        self.text_group = g = QGroupBox(_('Text'))
        tl = QGridLayout(g)
        self.value_edit = QLineEdit()
        self.value_edit.setToolTip(_('You can use {title}, {authors}, {series} and {series_index}, or any calibre '
                                     'template, for example {tags}, {publisher} or {#my_column}.'))
        self.value_edit.textEdited.connect(lambda t: self.set_zone('value', t))
        self.value_label = QLabel(_('Text:'))
        tl.addWidget(self.value_label, 0, 0)
        tl.addWidget(self.value_edit, 0, 1, 1, 3)
        self.auto_font = QCheckBox(_('Automatic font'))
        self.auto_font.toggled.connect(self.auto_font_toggled)
        tl.addWidget(self.auto_font, 1, 0, 1, 2)
        self.font_combo = QFontComboBox()
        self.font_combo.currentFontChanged.connect(lambda f: self.set_zone('font', f.family()))
        tl.addWidget(self.font_combo, 2, 0, 1, 4)
        self.size_spin = QDoubleSpinBox()
        self.size_spin.setRange(1, 30)
        self.size_spin.setDecimals(1)
        self.size_spin.setSingleStep(0.5)
        self.size_spin.setToolTip(_('Maximum size, as a % of the cover width. If the text does not fit, it shrinks '
                                    'automatically.'))
        self.size_spin.valueChanged.connect(lambda v: self.set_zone('size', v))
        tl.addWidget(QLabel(_('Max. size:')), 3, 0)
        tl.addWidget(self.size_spin, 3, 1)
        self.color_btn = ColorButton()
        self.color_btn.color_changed.connect(lambda c: self.set_zone('color', c))
        tl.addWidget(QLabel(_('Colour:')), 3, 2)
        tl.addWidget(self.color_btn, 3, 3)
        self.align_combo = QComboBox()
        for val, text in (('left', _('Left')), ('center', _('Centre')), ('right', _('Right'))):
            self.align_combo.addItem(text, val)
        self.align_combo.currentIndexChanged.connect(lambda i: self.set_zone('align', self.align_combo.itemData(i)))
        self.valign_combo = QComboBox()
        for val, text in (('top', _('Top')), ('center', _('Centre')), ('bottom', _('Bottom'))):
            self.valign_combo.addItem(text, val)
        self.valign_combo.currentIndexChanged.connect(lambda i: self.set_zone('valign', self.valign_combo.itemData(i)))
        tl.addWidget(QLabel(_('Horizontal:')), 4, 0)
        tl.addWidget(self.align_combo, 4, 1)
        tl.addWidget(QLabel(_('Vertical:')), 4, 2)
        tl.addWidget(self.valign_combo, 4, 3)
        self.spacing_spin = QSpinBox()
        self.spacing_spin.setRange(-20, 80)
        self.spacing_spin.setSuffix(' %')
        self.spacing_spin.valueChanged.connect(lambda v: self.set_zone('spacing', v))
        tl.addWidget(QLabel(_('Spacing:')), 5, 0)
        tl.addWidget(self.spacing_spin, 5, 1)
        self.checks = {}
        for i, (key, text) in enumerate((('bold', _('Bold')), ('italic', _('Italic')),
                                         ('uppercase', _('Capitals')), ('shadow', _('Shadow')))):
            ch = QCheckBox(text)
            ch.toggled.connect(lambda v, k=key: self.set_zone(k, v))
            tl.addWidget(ch, 6 + i // 2, (i % 2) * 2, 1, 2)
            self.checks[key] = ch
        right.addWidget(g)

        # propiedades de la imagen
        self.cover_group = g = QGroupBox(_('Image'))
        cl = QGridLayout(g)
        self.shape_combo = QComboBox()
        for val, text in (('rect', _('Rectangle')), ('oval', _('Oval / circle'))):
            self.shape_combo.addItem(text, val)
        self.shape_combo.currentIndexChanged.connect(lambda i: self.set_zone('shape', self.shape_combo.itemData(i)))
        self.tone_combo = QComboBox()
        for val, text in (('color', _('Original colour')), ('sepia', _('Sepia')), ('gray', _('Black and white'))):
            self.tone_combo.addItem(text, val)
        self.tone_combo.currentIndexChanged.connect(lambda i: self.set_zone('tone', self.tone_combo.itemData(i)))
        self.source_combo = QComboBox()
        for val, text in (('cover', _("Book's current cover")), ('image', _('Template image'))):
            self.source_combo.addItem(text, val)
        self.source_combo.currentIndexChanged.connect(lambda i: self.set_zone('source', self.source_combo.itemData(i)))
        cl.addWidget(QLabel(_('Source:')), 4, 0)
        cl.addWidget(self.source_combo, 4, 1)
        cl.addWidget(QLabel(_('Shape:')), 0, 0)
        cl.addWidget(self.shape_combo, 0, 1)
        cl.addWidget(QLabel(_('Tone:')), 1, 0)
        cl.addWidget(self.tone_combo, 1, 1)
        self.below_check = QCheckBox(_('Under the background (for PNG frames with a transparent centre)'))
        self.below_check.toggled.connect(lambda v: self.set_zone('below', v))
        cl.addWidget(self.below_check, 2, 0, 1, 2)
        self.border_check = QCheckBox(_('Border:'))
        self.border_check.toggled.connect(self.border_toggled)
        self.border_btn = ColorButton()
        self.border_btn.color_changed.connect(lambda c: self.set_zone('border', c))
        cl.addWidget(self.border_check, 3, 0)
        cl.addWidget(self.border_btn, 3, 1)
        right.addWidget(g)
        right.addStretch(1)

        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        root.addWidget(bb)

    # ------------------------------------------------------------- zonas
    def z(self):
        return self.tpl['zones'][self.zone]

    def load_zone(self):
        self.loading = True
        try:
            z = self.z()
            is_cover = self.zone == 'cover'
            self.text_group.setVisible(not is_cover)
            self.cover_group.setVisible(is_cover)
            self.enabled_check.setChecked(bool(z.get('enabled')))
            for sp, v in zip(self.pos_spins, z['rect']):
                sp.setValue(v * 100)
            if is_cover:
                self.shape_combo.setCurrentIndex(max(0, self.shape_combo.findData(z.get('shape', 'oval'))))
                self.tone_combo.setCurrentIndex(max(0, self.tone_combo.findData(z.get('tone', 'sepia'))))
                self.below_check.setChecked(bool(z.get('below')))
                self.border_check.setChecked(bool(z.get('border')))
                self.border_btn.set_color(z.get('border') or '#c9a24a')
                self.border_btn.setEnabled(bool(z.get('border')))
                self.source_combo.setCurrentIndex(max(0, self.source_combo.findData(z.get('source', 'cover'))))
            else:
                is_text = self.zone in ('text', 'series')
                self.value_label.setVisible(is_text)
                self.value_edit.setVisible(is_text)
                self.value_label.setText(_('Format:') if self.zone == 'series' else _('Text:'))
                self.value_edit.setPlaceholderText(_('Empty = “Series no. 1”') if self.zone == 'series' else '')
                self.value_edit.setText(z.get('value', ''))
                auto = not z.get('font')
                self.auto_font.setChecked(auto)
                self.font_combo.setEnabled(not auto)
                if z.get('font'):
                    self.font_combo.setCurrentFont(QFont(z['font']))
                self.size_spin.setValue(float(z.get('size') or 5))
                self.color_btn.set_color(z.get('color') or '#000000')
                self.align_combo.setCurrentIndex(max(0, self.align_combo.findData(z.get('align', 'center'))))
                self.valign_combo.setCurrentIndex(max(0, self.valign_combo.findData(z.get('valign', 'center'))))
                self.spacing_spin.setValue(int(z.get('spacing') or 0))
                for k, ch in self.checks.items():
                    ch.setChecked(bool(z.get(k)))
        finally:
            self.loading = False
        self.canvas.current = self.zone
        self.canvas.refresh()

    def zone_chosen(self, i):
        self.zone = self.zone_combo.itemData(i)
        self.load_zone()

    def set_zone(self, key, value):
        if self.loading:
            return
        self.z()[key] = value
        if key == 'enabled':
            self.canvas.refresh()
        self.schedule()

    def set_tpl(self, key, value):
        if self.loading:
            return
        self.tpl[key] = value
        self.schedule()

    def auto_font_toggled(self, auto):
        self.font_combo.setEnabled(not auto)
        if self.loading:
            return
        self.z()['font'] = '' if auto else self.font_combo.currentFont().family()
        self.schedule()

    def border_toggled(self, on):
        self.border_btn.setEnabled(on)
        if self.loading:
            return
        self.z()['border'] = self.border_btn.color() if on else ''
        self.schedule()

    def rect_dragged(self, rect):
        self.loading = True
        try:
            for sp, v in zip(self.pos_spins, rect):
                sp.setValue(v * 100)
        finally:
            self.loading = False
        if not self.z().get('enabled'):
            self.loading = True
            self.enabled_check.setChecked(True)
            self.loading = False
            self.z()['enabled'] = True

    def spins_changed(self, *a):
        if self.loading:
            return
        self.z()['rect'] = [sp.value() / 100 for sp in self.pos_spins]
        self.canvas.refresh()
        self.schedule()

    # ------------------------------------------------------------- imagen
    def choose_image(self):
        path, _unused = QFileDialog.getOpenFileName(self, _('Choose background image'), os.path.expanduser('~'),
                                              _('Images (*.png *.jpg *.jpeg *.webp *.bmp)'))
        if not path:
            return
        with open(path, 'rb') as f:
            data = f.read()
        img = QImage()
        if not img.loadFromData(data) or img.isNull():
            return error_dialog(self, _('Template editor'), _('Could not read that image.'), show=True)
        self.new_image = data
        self.new_ext = os.path.splitext(path)[1].lstrip('.').lower() or 'png'
        self.image_data = data
        self.img_label.setText('%s (%d × %d)' % (os.path.basename(path), img.width(), img.height()))
        ratio = img.height() / max(1, img.width())
        if 1.1 <= ratio <= 2.2:   # imagen vertical: la portada toma su proporción
            self.cw, self.ch = 1200, int(round(1200 * ratio))
            self.tpl['size'] = [self.cw, self.ch]
        if not self.name_edit.text().strip() or self.name_edit.text() == _('New template'):
            self.name_edit.setText(os.path.splitext(os.path.basename(path))[0])
        self.schedule()

    def clear_image(self):
        self.new_image = b''
        self.image_data = None
        self.img_label.setText(_('No image'))
        self.schedule()

    # ------------------------------------------------------------- dibujo
    def schedule(self):
        self.timer.start()

    def resizeEvent(self, ev):
        QDialog.resizeEvent(self, ev)
        self.schedule()

    def render_base(self):
        dpr = self.devicePixelRatioF() if hasattr(self, 'devicePixelRatioF') else 1.0
        avail = self.canvas.size()
        scale = min((avail.width() - 12) / self.cw, (avail.height() - 12) / self.ch) * dpr
        pw, ph = max(60, int(self.cw * scale)), max(90, int(self.ch * scale))
        tpl = dict(self.tpl, _image_data=self.image_data)
        img = render_cover('custom', self.meta, {'_tpl': tpl}, pw, ph)
        pm = QPixmap.fromImage(img)
        pm.setDevicePixelRatio(dpr)
        self.canvas.base = pm
        self.canvas.refresh()

    # ------------------------------------------------------------- guardar
    def accept(self):
        name = self.name_edit.text().strip() or _('Template')
        self.tpl['name'] = name
        if self.tid is None:
            self.tid = T.unique_id(name, self.existing)
        if self.new_image == b'':
            self.tpl['image'] = ''
            T.save(self.tid, self.tpl)
        elif self.new_image:
            T.save(self.tid, self.tpl, self.new_image, self.new_ext)
        else:
            T.save(self.tid, self.tpl)
        QDialog.accept(self)
