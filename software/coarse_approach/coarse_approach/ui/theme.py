"""Light and dark themes. The readout keeps its deep-teal instrument look in both.

The tone is a bench instrument: Segoe UI with firm weights, Consolas for numbers,
square-ish corners, one green for actions, and amber and red kept for state.
"""

from .paths import asset

FONT_FAMILY = "Segoe UI"
MONO_FAMILY = "Consolas"

PALETTES = {
    "dark": dict(
        bg="#0e1f21", surface="#142b2e", raised="#1b3a3d", border="#2b4f52", text="#eaf4f1", muted="#a9c2bd",
        accent="#96ecd1", fill="#17805f", fill_hover="#1c966f", on_fill="#ffffff", display="#0a1a1c",
        digits="#96ecd1", display_text="#d3e6e1", stop="#c93a40", stop_hover="#dc5257", stop_off="#3a2a2c",
        stop_off_text="#8a7072", warn_bg="#ffd286", warn_text="#463009", fault="#ff8f8f", notice="#f0c27a",
        field="#0f2326", badge="#1f3f42", selection="#27494c", chevron="chevron-light.svg",
    ),
    "light": dict(
        bg="#f3f4ee", surface="#ffffff", raised="#e6ebe6", border="#c9d3cc", text="#172e30", muted="#42595a",
        accent="#126549", fill="#126549", fill_hover="#0c523b", on_fill="#ffffff", display="#153639",
        digits="#96ecd1", display_text="#d3e6e1", stop="#a93034", stop_hover="#862428", stop_off="#ead9d9",
        stop_off_text="#a58a8a", warn_bg="#ffd286", warn_text="#463009", fault="#a3201f", notice="#8a4b12",
        field="#ffffff", badge="#29494b", selection="#dcebe4", chevron="chevron-dark.svg",
    ),
}

QSS = """
* { font-family: "%(font)s"; font-size: 10pt; color: %(text)s; }
QMainWindow, QWidget#root { background: %(bg)s; }
QToolTip { background: %(raised)s; color: %(text)s; border: 1px solid %(border)s; padding: 4px 6px; }

QFrame#header { background: %(surface)s; border-bottom: 1px solid %(border)s; }
QLabel#brand { font-size: 8pt; font-weight: 700; color: %(accent)s; }
QLabel#title { font-size: 15pt; font-weight: 700; }
QLabel#muted, QLabel[role="muted"] { color: %(muted)s; font-weight: 600; }
QLabel[role="heading"] { font-size: 10.5pt; font-weight: 700; }
QLabel[role="pagetitle"] { font-size: 17pt; font-weight: 700; }
QLabel[role="caption"] { font-size: 8pt; font-weight: 700; color: %(muted)s; }
QLabel[role="chip"] { font-size: 8pt; font-weight: 700; padding: 2px 8px; border-radius: 3px;
    background: %(raised)s; color: %(muted)s; }
QLabel[role="chip"][state="good"] { background: %(fill)s; color: %(on_fill)s; }
QLabel[role="chip"][state="warn"] { background: %(warn_bg)s; color: %(warn_text)s; }
QLabel[role="chip"][state="bad"] { background: %(stop)s; color: white; }
QLabel#banner { background: %(warn_bg)s; color: %(warn_text)s; font-weight: 700; padding: 3px 18px; }
QLabel#fault { color: %(fault)s; font-weight: 700; padding: 2px 0; }
QLabel#notice { color: %(notice)s; font-weight: 600; padding: 2px 0; }

QFrame#sidebar { background: %(surface)s; border-right: 1px solid %(border)s; }
QPushButton[role="nav"] { text-align: left; padding: 9px 14px; border: none; border-radius: 4px;
    background: transparent; color: %(muted)s; font-weight: 700; }
QPushButton[role="nav"]:hover { background: %(raised)s; color: %(text)s; }
QPushButton[role="nav"]:checked { background: %(raised)s; color: %(accent)s; }

QFrame#card { background: %(surface)s; border: 1px solid %(border)s; border-radius: 6px; }
QFrame#readout { background: %(display)s; border-radius: 6px; }
QFrame#readout QLabel { color: %(display_text)s; font-weight: 600; }
QFrame#readout QLabel[role="caption"] { color: #8fb0a9; font-weight: 700; }
QLabel#digits { font-family: "%(mono)s"; font-size: 25pt; font-weight: 700; color: %(digits)s; }
QLabel#mm { font-family: "%(mono)s"; font-size: 13pt; font-weight: 700; color: #eaf4f1; }
QLabel[role="badge"] { background: %(badge)s; color: #e0eeeb; border-radius: 3px; padding: 5px 12px; font-weight: 700; }
QLabel[role="badge"][active="true"] { background: %(warn_bg)s; color: %(warn_text)s; }

QPushButton { background: %(raised)s; border: 1px solid %(border)s; border-radius: 4px; padding: 7px 14px; font-weight: 600; }
QPushButton:hover { border-color: %(accent)s; }
QPushButton:pressed { background: %(selection)s; }
QPushButton:disabled { color: %(muted)s; background: transparent; border-color: %(border)s; }
QPushButton[role="primary"] { background: %(fill)s; color: %(on_fill)s; border: 1px solid %(fill)s; font-weight: 700; }
QPushButton[role="primary"]:hover { background: %(fill_hover)s; border-color: %(fill_hover)s; }
QPushButton[role="primary"]:disabled { background: %(raised)s; color: %(muted)s; border-color: %(border)s; }
QPushButton[role="quiet"] { padding: 3px 10px; font-size: 9pt; }
QPushButton[role="jog"] { padding: 4px 2px; font-weight: 700; }
QPushButton#stop { background: %(stop)s; color: white; border: none; font-size: 12pt; font-weight: 800;
    padding: 9px 26px; border-radius: 4px; }
QPushButton#stop:hover { background: %(stop_hover)s; }
QPushButton#stop:disabled { background: %(stop_off)s; color: %(stop_off_text)s; }

QLineEdit, QComboBox, QPlainTextEdit, QTableWidget { background: %(field)s; border: 1px solid %(border)s;
    border-radius: 4px; padding: 6px 8px; selection-background-color: %(fill)s; selection-color: %(on_fill)s; }
QLineEdit:focus, QComboBox:focus { border-color: %(accent)s; }
QLineEdit:disabled, QComboBox:disabled { color: %(muted)s; background: transparent; }
QComboBox { padding-right: 26px; font-weight: 600; }
QComboBox::drop-down { subcontrol-origin: padding; subcontrol-position: center right; border: none; width: 24px; }
QComboBox::down-arrow { image: url("%(chevron_url)s"); width: 12px; height: 12px; }
QComboBox QAbstractItemView { background: %(surface)s; border: 1px solid %(border)s; selection-background-color: %(selection)s;
    selection-color: %(text)s; outline: none; padding: 2px; }
QToolButton#module { font-size: 15pt; font-weight: 700; background: transparent; border: 1px solid transparent;
    border-radius: 4px; padding: 0px 28px 1px 4px; }
QToolButton#module:hover, QToolButton#module:pressed { background: %(raised)s; border-color: %(border)s; }
QToolButton#module::menu-indicator { image: url("%(chevron_url)s"); subcontrol-origin: padding;
    subcontrol-position: center right; right: 9px; width: 12px; height: 12px; }
QToolButton#sidebartoggle { font-size: 14pt; background: transparent; border: 1px solid transparent;
    border-radius: 4px; padding: 2px 9px 4px 9px; color: %(muted)s; }
QToolButton#sidebartoggle:hover { background: %(raised)s; border-color: %(border)s; color: %(text)s; }
QMenu { background: %(surface)s; border: 1px solid %(border)s; padding: 4px; }
QMenu::item { padding: 7px 26px 7px 12px; border-radius: 3px; font-weight: 600; }
QMenu::item:selected { background: %(selection)s; color: %(text)s; }
QComboBox[role="quiet"] { padding: 3px 24px 3px 8px; font-size: 9pt; }
QPlainTextEdit { font-family: "%(mono)s"; font-size: 9.5pt; }
QTableWidget { gridline-color: %(border)s; padding: 0; }
QHeaderView::section { background: %(raised)s; color: %(muted)s; border: none; border-bottom: 1px solid %(border)s;
    padding: 6px 8px; font-weight: 700; font-size: 8pt; }
QTableWidget::item { padding: 3px 8px; }
QTableCornerButton::section { background: %(raised)s; border: none; }

QSlider::groove:horizontal { height: 6px; border-radius: 3px; background: %(raised)s; }
QSlider::sub-page:horizontal { border-radius: 3px; background: %(fill)s; }
QSlider::handle:horizontal { width: 14px; height: 18px; margin: -7px 0; border-radius: 3px; background: %(fill)s;
    border: 2px solid %(surface)s; }
QSlider::handle:horizontal:disabled, QSlider::sub-page:horizontal:disabled { background: %(muted)s; }

QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: %(border)s; border-radius: 4px; min-height: 24px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 2px; }
QScrollBar::handle:horizontal { background: %(border)s; border-radius: 4px; min-width: 24px; }
"""

current = dict(PALETTES["dark"])


def apply(app, name):
    """Style the whole application. Returns the palette in use."""
    palette = PALETTES.get(name, PALETTES["dark"])
    current.clear()
    current.update(palette)
    values = dict(palette, font=FONT_FAMILY, mono=MONO_FAMILY,
                  chevron_url=asset(palette["chevron"]).as_posix())
    app.setStyle("Fusion")
    app.setStyleSheet(QSS % values)
    return palette


def restyle(widget, **properties):
    """Change dynamic properties that the stylesheet selects on, and repaint with them."""
    for name, value in properties.items():
        widget.setProperty(name, value)
    widget.style().unpolish(widget)
    widget.style().polish(widget)
