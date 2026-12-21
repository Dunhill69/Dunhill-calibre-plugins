#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""The 'Splash screen' window: which image calibre shows while it starts."""

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

import os
import shutil

from qt.core import (QBrush, QButtonGroup, QCheckBox, QColor, QComboBox, QDialog,
                     QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel,
                     QPainter, QPixmap, QPushButton, QRadioButton, Qt, QTimer,
                     QVBoxLayout)

from calibre_plugins.calibre_skins.config import prefs
from calibre_plugins.calibre_skins import splash as SP

try:
    load_translations()
except NameError:
    pass

PREVIEW_SIZE = 280


def checkerboard(w, h, cell=10):
    """A grey checkerboard, so the transparent parts of an image show as such."""
    pm = QPixmap(w, h)
    pm.fill(QColor('#d9d9d9'))
    p = QPainter(pm)
    dark = QBrush(QColor('#bfbfbf'))
    for y in range(0, h, cell):
        for x in range(0, w, cell):
            if (x // cell + y // cell) % 2:
                p.fillRect(x, y, cell, cell, dark)
    p.end()
    return pm


class SplashDialog(QDialog):

    def __init__(self, parent=None):
        QDialog.__init__(self, parent)
        self.setWindowTitle(_('Splash screen'))
        self.chosen_file = ''          # a new image picked in this window, not yet copied
        self.test_splash = None
        lay = QVBoxLayout(self)

        intro = QLabel(_('Choose the image calibre shows while it starts. As in calibre 1.46, '
                         'it floats on the desktop and calibre writes its loading messages on it.'))
        intro.setWordWrap(True)
        lay.addWidget(intro)

        body = QHBoxLayout()
        lay.addLayout(body)
        left = QVBoxLayout()
        body.addLayout(left, 1)

        self.group = QButtonGroup(self)
        self.rb_calibre = QRadioButton(_("calibre's own (no change)"))
        self.rb_classic = QRadioButton(_('The classic one of calibre 1.46 (the books)'))
        self.rb_card = QRadioButton(_('A card with the books and the version number (like calibre 7)'))
        self.rb_custom = QRadioButton(_('An image of mine'))
        for i, rb in enumerate((self.rb_calibre, self.rb_classic, self.rb_card, self.rb_custom)):
            self.group.addButton(rb, i)
            left.addWidget(rb)

        row = QHBoxLayout()
        row.setContentsMargins(24, 0, 0, 0)
        self.file_label = QLabel()
        self.file_label.setWordWrap(True)
        row.addWidget(self.file_label, 1)
        self.choose_button = QPushButton(_('C&hoose image...'))
        self.choose_button.clicked.connect(self.choose_image)
        row.addWidget(self.choose_button)
        left.addLayout(row)
        tip = QLabel(_('Tip: a PNG with a transparent background floats on the desktop, '
                       'like the classic one. Large images are made smaller to fit the screen.'))
        tip.setWordWrap(True)
        tip.setContentsMargins(24, 0, 0, 0)
        tip.setEnabled(False)
        left.addWidget(tip)

        form = QFormLayout()
        self.color = QComboBox()
        self.color.addItem(_('Black'), 'black')
        self.color.addItem(_('White'), 'white')
        form.addRow(_('Text &colour:'), self.color)
        self.position = QComboBox()
        self.position.addItem(_('Top left (as in calibre 1.46)'), 'top_left')
        self.position.addItem(_('Bottom, centred'), 'bottom_center')
        form.addRow(_('Text &position:'), self.position)
        self.show_version = QCheckBox(_("Show calibre's &version (top right)"))
        self.show_version.setToolTip(_('The version of calibre that is starting, small, in the '
                                       'top right corner of the image, in the text colour'))
        form.addRow(self.show_version)
        left.addLayout(form)
        left.addStretch(1)

        right = QVBoxLayout()
        body.addLayout(right)
        self.preview = QLabel()
        self.preview.setFixedSize(PREVIEW_SIZE, PREVIEW_SIZE)
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right.addWidget(self.preview)
        self.test_button = QPushButton(_('&Try it'))
        self.test_button.setToolTip(_('Shows the splash screen for a few seconds, as calibre will at its next start'))
        self.test_button.clicked.connect(self.try_it)
        right.addWidget(self.test_button)
        right.addStretch(1)

        self.note = QLabel()
        self.note.setWordWrap(True)
        lay.addWidget(self.note)

        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

        # current settings
        mode = prefs['splash_mode'] if prefs['splash_mode'] in SP.MODES else 'calibre'
        {'calibre': self.rb_calibre, 'classic': self.rb_classic, 'custom': self.rb_custom,
         'card': self.rb_card}[mode].setChecked(True)
        self.set_combo(self.color, prefs['splash_text_color'])
        self.set_combo(self.position, prefs['splash_text_position'])
        self.show_version.setChecked(bool(prefs['splash_show_version']))
        self.show_version.toggled.connect(self.update_state)
        self.group.idToggled.connect(self.update_state)
        self.color.currentIndexChanged.connect(self.update_state)
        self.position.currentIndexChanged.connect(self.update_state)
        self.update_state()
        self.resize(self.sizeHint())

    @staticmethod
    def set_combo(combo, value):
        i = combo.findData(value)
        combo.setCurrentIndex(max(0, i))

    def mode(self):
        if self.rb_classic.isChecked():
            return 'classic'
        if self.rb_custom.isChecked():
            return 'custom'
        if self.rb_card.isChecked():
            return 'card'
        return 'calibre'

    def custom_file(self):
        return self.chosen_file or prefs['splash_custom_file']

    def settings(self):
        return {'splash_mode': self.mode(), 'splash_custom_file': self.custom_file(),
                'splash_text_color': self.color.currentData(),
                'splash_text_position': self.position.currentData(),
                'splash_show_version': self.show_version.isChecked()}

    def update_state(self, *args):
        mode = self.mode()
        custom = self.custom_file()
        if custom and os.path.exists(custom):
            self.file_label.setText(os.path.basename(self.chosen_file) if self.chosen_file
                                    else _('(the image you chose before)'))
        else:
            self.file_label.setText(_('No image chosen yet'))
        self.choose_button.setEnabled(mode == 'custom')
        self.file_label.setEnabled(mode == 'custom')
        for w in (self.color, self.position, self.show_version, self.test_button):
            w.setEnabled(mode != 'calibre')
        for w in (self.color, self.position):     # the card has its own colours and layout
            if mode == 'card':
                w.setEnabled(False)
        self.update_preview()
        self.update_note()

    def update_preview(self):
        board = checkerboard(PREVIEW_SIZE, PREVIEW_SIZE)
        s = self.settings()
        pmap = SP.load_pixmap(s['splash_mode'], s['splash_custom_file']) if s['splash_mode'] != 'calibre' else None
        p = QPainter(board)
        if s['splash_mode'] == 'card':
            from qt.core import QRectF
            cw = PREVIEW_SIZE - 16
            ch = cw * SP.CARD_H / float(SP.CARD_W)
            SP.paint_card(p, QRectF(8, (PREVIEW_SIZE - ch) / 2.0, cw, ch),
                          SP.calibre_text('Initializing user interface...'), s['splash_show_version'])
        elif pmap is not None and not pmap.isNull():
            pm = pmap.scaled(PREVIEW_SIZE - 20, PREVIEW_SIZE - 20, Qt.AspectRatioMode.KeepAspectRatio,
                             Qt.TransformationMode.SmoothTransformation)
            x, y = (PREVIEW_SIZE - pm.width()) // 2, (PREVIEW_SIZE - pm.height()) // 2
            p.drawPixmap(x, y, pm)
            # the loading message, small, where it will be
            f = p.font()
            f.setPointSizeF(max(6.0, f.pointSizeF() * 0.75))
            p.setFont(f)
            p.setPen(QColor(SP.TEXT_COLORS.get(s['splash_text_color'], '#000000')))
            msg = SP.calibre_text('Initializing user interface...')
            if s['splash_text_position'] == 'bottom_center':
                p.drawText(x, y, pm.width(), pm.height(),
                           int(Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignHCenter), msg)
            else:
                p.drawText(x + 2, y, pm.width(), pm.height(),
                           int(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft), msg)
            if s['splash_show_version']:
                from qt.core import QRect
                SP.paint_version(p, QRect(x, y, pm.width(), pm.height()),
                                 QColor(SP.TEXT_COLORS.get(s['splash_text_color'], '#000000')), 0.8)
        else:
            p.setPen(QColor('#555555'))
            text = (_("calibre's own splash screen") if s['splash_mode'] == 'calibre'
                    else _('No image chosen yet'))
            p.drawText(0, 0, PREVIEW_SIZE, PREVIEW_SIZE, int(Qt.AlignmentFlag.AlignCenter), text)
        p.end()
        self.preview.setPixmap(board)

    def update_note(self):
        parts = [_('You will see it the next time calibre starts. Holding Shift while calibre '
                   'starts, or choosing "No skin", shows calibre\'s own splash screen.')]
        try:
            from calibre.gui2 import gprefs
            if not gprefs['show_splash_screen']:
                parts.append('<b>' + _('calibre is set not to show a splash screen at all: turn on '
                                       '"Show splash screen at startup" in Preferences > Look & feel '
                                       '> Main interface.') + '</b>')
        except Exception:
            pass
        if not prefs['enabled'] and self.mode() != 'calibre':
            parts.append('<b>' + _('The skin is turned off right now, so calibre will show its own '
                                   'splash screen until you pick a skin again.') + '</b>')
        self.note.setText('<br>'.join(parts))

    def choose_image(self):
        from calibre.gui2 import choose_images
        files = choose_images(self, 'calibre-skins-splash-image', _('Choose the splash screen image'),
                              select_only_single_file=True)
        if not files:
            return
        path = files[0]
        if QPixmap(path).isNull():
            from calibre.gui2 import error_dialog
            error_dialog(self, _('Not an image'), _('This file could not be opened as an image:') +
                         '\n' + path, show=True)
            return
        self.chosen_file = path
        self.rb_custom.setChecked(True)
        self.update_state()

    def try_it(self):
        if self.test_splash is not None:
            return
        try:
            splash = SP.make_splash(self.settings())
        except Exception:
            import traceback
            traceback.print_exc()
            splash = None
        if splash is None:
            return
        self.test_splash = splash
        splash.show()
        splash.show_message(SP.calibre_text('Initializing user interface...'))

        def done():
            try:
                splash.close()
            except Exception:
                pass
            self.test_splash = None
        QTimer.singleShot(3000, done)

    def accept(self):
        mode = self.mode()
        if mode == 'custom':
            if self.chosen_file:
                ext = os.path.splitext(self.chosen_file)[1].lower() or '.png'
                dest = SP.custom_image_path(ext)
                try:
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    old = prefs['splash_custom_file']
                    if os.path.abspath(self.chosen_file) != os.path.abspath(dest):
                        shutil.copyfile(self.chosen_file, dest)
                    if old and os.path.abspath(old) != os.path.abspath(dest) and os.path.exists(old):
                        try:
                            os.remove(old)
                        except OSError:
                            pass
                    prefs['splash_custom_file'] = dest
                except OSError as e:
                    from calibre.gui2 import error_dialog
                    error_dialog(self, _('Could not save the image'), str(e), show=True)
                    return
            elif not (prefs['splash_custom_file'] and os.path.exists(prefs['splash_custom_file'])):
                from calibre.gui2 import error_dialog
                error_dialog(self, _('No image'), _('Choose an image first, or pick another option.'), show=True)
                return
        prefs['splash_mode'] = mode
        prefs['splash_text_color'] = self.color.currentData()
        prefs['splash_text_position'] = self.position.currentData()
        prefs['splash_show_version'] = self.show_version.isChecked()
        QDialog.accept(self)
