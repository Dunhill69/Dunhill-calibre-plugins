#!/usr/bin/env python
# -*- coding: utf-8 -*-

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

try:
    load_translations()
except NameError:
    pass

from qt.core import (Qt, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QPixmap,
                     QDialogButtonBox, QFrame, QUrl, QDesktopServices)

KOFI = 'https://ko-fi.com/dunhill69'
PAYPAL = 'https://paypal.me/Dunhill69'
REPO = 'https://github.com/Dunhill69/Dunhill-calibre-plugins'
THREAD = 'https://www.mobileread.com/forums/showthread.php?t=376555'


class AboutDialog(QDialog):

    def __init__(self, parent, icon, version):
        QDialog.__init__(self, parent)
        self.setWindowTitle(_('About Cover Styles'))
        self.setWindowIcon(icon)
        lay = QVBoxLayout(self)

        head = QHBoxLayout()
        ic = QLabel()
        ic.setPixmap(icon.pixmap(64, 64))
        head.addWidget(ic, 0, Qt.AlignmentFlag.AlignTop)
        title = QLabel(_('<h2 style="margin:0">Cover Styles</h2><div>Version %s · by '
                         '<b>Dunhill</b></div>') % '.'.join(map(str, version)))
        head.addWidget(title, 1)
        lay.addLayout(head)

        desc = QLabel(
            _('Generates covers in classic styles and assigns them to the selected books: '
              'patterned cloth with metallic foil, three-band paperback, minimalist modern, '
              'monarchs, golden collector, band over the artwork and publisher style with a '
              'side strip, plus your own templates with a background image and an optional '
              'hardcover effect.<br><br>Before a cover is replaced, a copy of the original is '
              'saved and can be restored from the main window.<br><br>“My templates” can '
              'import settings exported from the Generate Cover plugin by kiwidude (Grant '
              'Drake), so you can use the templates shared on MobileRead. The import is an '
              'independent conversion of the settings file: no Generate Cover code is '
              'used.<br><br>Designs inspired by classic collections; the plugin uses no logos '
              'or trademarks of any publisher.'))
        desc.setWordWrap(True)
        lay.addWidget(desc)

        links = QLabel(_('<a href="%s">MobileRead thread</a> · <a href="%s">GitHub repository</a>') % (THREAD, REPO))
        links.setOpenExternalLinks(True)
        lay.addWidget(links)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFrameShadow(QFrame.Shadow.Sunken)
        lay.addWidget(line)

        don = QLabel(_('<b>Do you find it useful?</b> You can buy me a coffee by scanning the code or '
                       'with the buttons below. Thank you!'))
        don.setWordWrap(True)
        don.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(don)

        qr = QLabel()
        pm = QPixmap()
        pm.loadFromData(get_resources('images/donate_qr.png'))  # noqa: F821
        qr.setPixmap(pm.scaled(200, 200, Qt.AspectRatioMode.KeepAspectRatio,
                               Qt.TransformationMode.SmoothTransformation))
        qr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        qr.setToolTip(KOFI)
        lay.addWidget(qr)

        row = QHBoxLayout()
        row.addStretch(1)
        for text, url in (('☕  Ko-fi', KOFI), ('PayPal', PAYPAL)):
            b = QPushButton(text)
            b.setToolTip(url)
            b.clicked.connect(lambda checked=False, u=url: QDesktopServices.openUrl(QUrl(u)))
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)

        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.setMinimumWidth(440)
