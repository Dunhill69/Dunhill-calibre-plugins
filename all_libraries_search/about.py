from qt.core import QDialog, QDialogButtonBox, QLabel, QPixmap, Qt, QVBoxLayout

from calibre_plugins.all_libraries_search import AllLibrariesSearch

load_translations()

PAYPAL = 'https://paypal.me/Dunhill69'
KOFI = 'https://ko-fi.com/dunhill69'


class AboutDialog(QDialog):

    def __init__(self, parent, icon):
        super().__init__(parent)
        self.setWindowTitle(_('About'))
        layout = QVBoxLayout(self)

        def add(text=None, pixmap=None):
            label = QLabel(self)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            if pixmap is not None:
                label.setPixmap(pixmap)
            else:
                label.setText(text)
                label.setOpenExternalLinks(True)
            layout.addWidget(label)

        add(pixmap=icon.pixmap(64, 64))
        add('<h3>%s %s</h3>' % (AllLibrariesSearch.name, '.'.join(map(str, AllLibrariesSearch.version))))
        add(_('Search every calibre library at once'))
        add(_('Author: {0}').format(AllLibrariesSearch.author))
        add(_('If this plugin is useful to you, you can support it:'))
        qr = QPixmap()
        qr.loadFromData(get_resources('images/donate_qr.png'))
        add(pixmap=qr.scaled(220, 220, Qt.AspectRatioMode.KeepAspectRatio,
                             Qt.TransformationMode.SmoothTransformation))
        add('<a href="%s">PayPal</a> &nbsp;·&nbsp; <a href="%s">Ko-fi</a>' % (PAYPAL, KOFI))
        box = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        box.rejected.connect(self.reject)
        layout.addWidget(box)
