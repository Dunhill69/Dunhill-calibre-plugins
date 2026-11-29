# -*- coding: utf-8 -*-
"""Aspecto de Calibre Updater: colores inspirados en Goodreads (fondo beige, títulos con letra
de libro, botón verde y enlaces verde azulado), con modo claro y oscuro según calibre.

Todo el estilo vive acá: las ventanas solo piden tarjetas, filas, interruptores y botones.
"""

from qt.core import (QApplication, QCheckBox, QColor, QFont, QFrame, QHBoxLayout, QLabel,
                     QPainter, QPushButton, QSize, Qt, QVBoxLayout, QWidget)

LIGHT = {
    'window': '#f4f1ea', 'base': '#ffffff', 'subtle': '#ede9e0', 'text': '#181818',
    'title': '#382110', 'muted': '#6f6a63', 'border': '#e2ddd2', 'strong': '#cfc8ba',
    'accent': '#409d69', 'accent_hover': '#3a8f5f', 'on_accent': '#ffffff', 'link': '#00635d',
    'ok_bg': '#e3f2e8', 'ok_ink': '#2b6b47', 'beta_bg': '#e6f2f1', 'beta_ink': '#00635d',
    'bar': '#8a7a62', 'bar_bg': '#e2ddd2', 'knob': '#ffffff',
    'log_bg': '#fbfaf6', 'log_text': '#382110',
}

DARK = {
    'window': '#1b1712', 'base': '#26211b', 'subtle': '#2f2922', 'text': '#ece6dc',
    'title': '#f3ead9', 'muted': '#b1a593', 'border': '#3a332a', 'strong': '#4f4639',
    'accent': '#3f9a67', 'accent_hover': '#4aab75', 'on_accent': '#ffffff', 'link': '#5cc3b8',
    'ok_bg': '#1d3d2a', 'ok_ink': '#a6e6bf', 'beta_bg': '#163a37', 'beta_ink': '#8fe0d6',
    'bar': '#a8957a', 'bar_bg': '#3a332a', 'knob': '#f3ead9',
    'log_bg': '#14110d', 'log_text': '#e6dccb',
}

SERIF = ['Georgia', 'Merriweather', 'Noto Serif', 'DejaVu Serif', 'Liberation Serif',
         'Times New Roman', 'serif']


def is_dark():
    """True si calibre está en modo oscuro."""
    try:
        from calibre.gui2 import is_dark_theme
        return bool(is_dark_theme())
    except Exception:
        pass
    try:
        return QApplication.instance().palette().window().color().lightness() < 128
    except Exception:
        return False


def tokens():
    return DARK if is_dark() else LIGHT


def serif(size=15, bold=True):
    f = QFont()
    try:
        f.setFamilies(SERIF)
    except Exception:
        f.setFamily(SERIF[0])
    f.setPointSizeF(size * 0.75 + 1)      # aproximación de px a puntos
    f.setBold(bold)
    return f


def stylesheet(t=None):
    t = t or tokens()
    return '''
#cuRoot { background: %(window)s; color: %(text)s; }
#cuRoot QLabel { color: %(text)s; background: transparent; }
#cuRoot QLabel#cuMuted { color: %(muted)s; }
#cuRoot QLabel#cuTitle { color: %(title)s; }
#cuRoot QFrame#cuCard { background: %(base)s; border: 1px solid %(border)s; border-radius: 6px; }
#cuRoot QFrame#cuLine { background: %(border)s; border: none; max-height: 1px; min-height: 1px; }
#cuRoot QFrame#cuNote { background: %(beta_bg)s; border: none; border-radius: 4px; }
#cuRoot QFrame#cuCard QPushButton {
    background: %(base)s; color: %(text)s; border: 1px solid %(strong)s;
    border-radius: 4px; padding: 5px 14px; min-height: 18px;
}
#cuRoot QFrame#cuCard QPushButton:hover { border-color: %(accent)s; }
#cuRoot QFrame#cuCard QPushButton:pressed { background: %(subtle)s; }
#cuRoot QFrame#cuCard QPushButton:disabled { color: %(muted)s; background: %(subtle)s; }
#cuRoot QPushButton#cuPrimary {
    background: %(accent)s; color: %(on_accent)s; border: 1px solid %(accent)s; font-weight: bold;
}
#cuRoot QPushButton#cuPrimary:hover {
    background: %(accent_hover)s; border-color: %(accent_hover)s;
}
#cuRoot QPushButton#cuLink {
    background: transparent; border: 1px solid transparent; color: %(link)s; padding: 5px 6px;
}
#cuRoot QPushButton#cuLink:hover { text-decoration: underline; }
#cuRoot QLineEdit {
    background: %(base)s; color: %(text)s; border: 1px solid %(strong)s;
    border-radius: 4px; padding: 4px 7px; selection-background-color: %(accent)s;
}
#cuRoot QLineEdit:focus { border-color: %(accent)s; }
#cuRoot QTextEdit, #cuRoot QTextBrowser {
    background: %(base)s; color: %(text)s; border: none; selection-background-color: %(accent)s;
}
#cuRoot QTextEdit#cuLog {
    background: %(log_bg)s; color: %(log_text)s; border: 1px solid %(border)s; border-radius: 6px;
    font-family: monospace; padding: 6px;
}
#cuRoot QProgressBar {
    background: %(bar_bg)s; border: none; border-radius: 2px; height: 10px;
    color: transparent; text-align: center;
}
#cuRoot QProgressBar::chunk { background: %(bar)s; border-radius: 2px; }
#cuRoot QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
#cuRoot QScrollBar::handle:vertical { background: %(strong)s; min-height: 24px; border-radius: 3px; }
#cuRoot QScrollBar::add-line:vertical, #cuRoot QScrollBar::sub-line:vertical { height: 0; }
#cuRoot QScrollBar::add-page:vertical, #cuRoot QScrollBar::sub-page:vertical { background: none; }
#cuRoot QToolTip { background: %(base)s; color: %(text)s; border: 1px solid %(strong)s; }
''' % t


def apply(widget):
    """Aplica el estilo a una ventana (o a un widget que hace de raíz)."""
    widget.setObjectName('cuRoot')
    widget.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    widget.setStyleSheet(stylesheet())


def changelog_css(t=None):
    """Estilo de la lista de cambios (HTML) para que siga los colores del tema."""
    t = t or tokens()
    return ('body { color: %(text)s; } b { color: %(title)s; } i { color: %(title)s; } '
            'a { color: %(link)s; }' % t)


def label(text='', muted=False, size=None, bold=False, wrap=True):
    lbl = QLabel(text)
    lbl.setWordWrap(wrap)
    if muted:
        lbl.setObjectName('cuMuted')
    f = lbl.font()
    if size:
        f.setPointSizeF(size)
    if bold:
        f.setBold(True)
    lbl.setFont(f)
    return lbl


def title_label(text, size=15):
    lbl = QLabel(text)
    lbl.setObjectName('cuTitle')
    lbl.setFont(serif(size))
    lbl.setWordWrap(True)
    return lbl


def line():
    ln = QFrame()
    ln.setObjectName('cuLine')
    ln.setFixedHeight(1)
    return ln


def primary(button):
    button.setObjectName('cuPrimary')
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    return button


def link(button):
    button.setObjectName('cuLink')
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    return button


def pill(text, kind='ok'):
    t = tokens()
    lbl = QLabel(text)
    bg, ink = (t['beta_bg'], t['beta_ink']) if kind == 'beta' else (t['ok_bg'], t['ok_ink'])
    lbl.setStyleSheet('QLabel { background: %s; color: %s; border: 1px solid %s; border-radius: 5px; '
                      'padding: 3px 14px; font-weight: bold; font-size: 15px; }' % (bg, ink, ink))
    return lbl


class Switch(QCheckBox):
    """Interruptor con la misma interfaz que una casilla (isChecked, toggled, clicked...)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(self.sizeHint())

    def sizeHint(self):
        return QSize(38, 22)

    def hitButton(self, pos):
        return self.rect().contains(pos)

    def paintEvent(self, event):
        t = tokens()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self.isEnabled():
            p.setOpacity(0.5)
        r = self.rect().adjusted(1, 2, -1, -2)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(t['accent'] if self.isChecked() else t['strong']))
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        d = r.height() - 4
        x = r.right() - d - 1 if self.isChecked() else r.left() + 2
        p.setBrush(QColor(t['knob']))
        p.drawEllipse(int(x), r.top() + 2, d, d)
        p.end()


class Card(QFrame):
    """Tarjeta con título (letra de libro), descripción opcional y filas separadas por líneas finas."""

    def __init__(self, title='', description='', parent=None):
        super().__init__(parent)
        self.setObjectName('cuCard')
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(18, 14, 18, 12)
        self.box.setSpacing(0)
        self._rows = 0
        if title:
            self.box.addWidget(title_label(title))
            if description:
                d = label(description, muted=True)
                d.setContentsMargins(0, 2, 0, 0)
                self.box.addWidget(d)
            self.box.addSpacing(10)
            self.box.addWidget(line())

    def row(self, text, control=None, description=None, tooltip=None):
        """Fila: texto (y explicación) a la izquierda, control a la derecha. Devuelve (fila, etiqueta, descripción)."""
        w = QWidget(self)
        outer = QVBoxLayout(w)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        if self._rows:
            outer.addWidget(line())      # dentro de la fila: si la fila se oculta, la línea también
        self._rows += 1
        h = QHBoxLayout()
        outer.addLayout(h)
        h.setContentsMargins(0, 9, 0, 9)
        h.setSpacing(14)
        v = QVBoxLayout()
        v.setSpacing(1)
        cap = label(text, bold=True)
        v.addWidget(cap)
        desc = None
        if description is not None:
            desc = label(description, muted=True)
            v.addWidget(desc)
        h.addLayout(v, 1)
        if control is not None:
            h.addWidget(control, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            if isinstance(control, QCheckBox):
                # Hacer clic en el texto también cambia el interruptor
                cap.mousePressEvent = lambda e, c=control: c.isEnabled() and c.click()
        if tooltip:
            cap.setToolTip(tooltip)
            if control is not None:
                control.setToolTip(tooltip)
        self.box.addWidget(w)
        return w, cap, desc

    def add(self, widget, spacing_before=8):
        if spacing_before:
            self.box.addSpacing(spacing_before)
        self.box.addWidget(widget)
        return widget

    def add_layout(self, layout, spacing_before=8):
        if spacing_before:
            self.box.addSpacing(spacing_before)
        self.box.addLayout(layout)
        return layout


def note(text):
    """Recuadro suave (verde azulado) para avisos breves."""
    fr = QFrame()
    fr.setObjectName('cuNote')
    h = QHBoxLayout(fr)
    h.setContentsMargins(12, 8, 12, 8)
    lbl = label(text)
    lbl.setOpenExternalLinks(True)
    h.addWidget(lbl)
    return fr, lbl


def icon(name):
    """Ícono de calibre (el mismo que usan sus botones Aceptar/Cancelar); vacío si no existe."""
    try:
        from qt.core import QIcon
        return QIcon.ic(name)
    except Exception:
        try:
            return QIcon(I(name))
        except Exception:
            from qt.core import QIcon
            return QIcon()
