#!/usr/bin/env python
# -*- coding: utf-8 -*-

__license__ = 'GPL v3'
__copyright__ = '2026, Dunhill'

from qt.core import (QDialog, QDialogButtonBox, QFrame, QHBoxLayout, QLabel,
                     QPixmap, QSize, Qt, QVBoxLayout)

from calibre_plugins.calibre_skins.config import PLUGIN_VERSION

try:
    load_translations()
except NameError:
    pass

KOFI = 'https://ko-fi.com/dunhill69'
PAYPAL = 'https://paypal.me/Dunhill69'
GITHUB = 'https://github.com/Dunhill69'


class AboutDialog(QDialog):

    def __init__(self, parent, icon):
        QDialog.__init__(self, parent)
        self.setWindowTitle(_('About Calibre Skins'))
        self.setWindowIcon(icon)
        lay = QVBoxLayout(self)
        lay.setSpacing(12)

        # header: icon, name, version
        head = QHBoxLayout()
        ic = QLabel(self)
        ic.setPixmap(icon.pixmap(QSize(72, 72)))
        head.addWidget(ic)
        title = QLabel(
            '<div style="font-size:17pt; font-weight:600">Calibre Skins</div>'
            '<div>%s %s &nbsp;·&nbsp; %s Dunhill</div>' % (
                _('Version'), '.'.join(map(str, PLUGIN_VERSION)), _('by')), self)
        head.addWidget(title, 1)
        lay.addLayout(head)

        desc = QLabel(_(
            'Gives the whole calibre interface a cosmetic skin: colour rooms, '
            'rounded buttons, slim scrollbars, floating menus, tabs and more. '
            'Everything is applied on top of calibre and can be removed at any '
            'time; calibre itself is never modified.'), self)
        desc.setWordWrap(True)
        lay.addWidget(desc)

        tip = QLabel('<i>%s</i>' % _(
            'If something looks wrong, hold Shift while calibre starts to open '
            'it without the skin.'), self)
        tip.setWordWrap(True)
        lay.addWidget(tip)

        line = QFrame(self)
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFrameShadow(QFrame.Shadow.Sunken)
        lay.addWidget(line)

        # donation: QR with the plugin icon in the centre
        don = QHBoxLayout()
        qr = QLabel(self)
        pm = QPixmap()
        pm.loadFromData(get_resources('images/donate_qr.png'))
        qr.setPixmap(pm.scaled(170, 170, Qt.AspectRatioMode.KeepAspectRatio,
                               Qt.TransformationMode.SmoothTransformation))
        don.addWidget(qr)
        dtext = QLabel(
            '<p><b>%s</b></p><p>%s</p>'
            '<p><a href="%s">Ko-fi</a> &nbsp;·&nbsp; <a href="%s">PayPal</a></p>' % (
                _('Do you like this plugin?'),
                _('Calibre Skins is free. If it makes your calibre nicer, you '
                  'can buy me a coffee by scanning the code or using one of '
                  'these links. Thank you!'),
                KOFI, PAYPAL), self)
        dtext.setWordWrap(True)
        dtext.setOpenExternalLinks(True)
        dtext.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        don.addWidget(dtext, 1)
        lay.addLayout(don)

        line2 = QFrame(self)
        line2.setFrameShape(QFrame.Shape.HLine)
        line2.setFrameShadow(QFrame.Shadow.Sunken)
        lay.addWidget(line2)

        foot = QLabel('%s &nbsp;·&nbsp; <a href="%s">GitHub</a><br><small>%s</small>' % (
            _('License: GPL v3'), GITHUB,
            _('The visual idea and the Book page and Author page views are inspired by the Reading Nook plugin by sornay.')), self)
        foot.setOpenExternalLinks(True)
        foot.setWordWrap(True)
        lay.addWidget(foot)

        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.setMinimumWidth(520)
