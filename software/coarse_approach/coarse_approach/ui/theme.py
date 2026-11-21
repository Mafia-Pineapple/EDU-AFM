"""Light and dark themes in the style of a slicer's device page.

Neutral greys, one pink for actions and the live trace. Green, amber and red are kept for state.
The top bar is the same dark grey in both themes. Segoe UI at firm weights, Consolas for numbers.
"""

from .paths import asset

FONT_FAMILY = "Segoe UI"
MONO_FAMILY = "Consolas"
CHROME = "#1b1b1e"          # the top bar, in both themes

PALETTES = {
    "dark": dict(
        chrome=CHROME, bg="#232327", surface="#2d2d32", raised="#3a3a40", border="#45454c", text="#ececee",
        muted="#a4a4ac", accent="#ff6fb1", fill="#f2569b", fill_hover="#ff72b0", on_fill="#2b0716",
        good="#14b85a", on_good="#04240f",
        display="#2d2d32", digits="#ffffff", display_text="#c9c9cf", viewport="#17171a",
        stop="#c93a40", stop_hover="#dc5257", stop_off="#3a2a2c", stop_off_text="#8a7072",
        warn_bg="#f2c14e", warn_text="#3d2c05", fault="#ff8f8f", notice="#f0c27a", field="#1f1f22",
        badge="#3a3a40", badge_text="#d6d6da", selection="#3a3a40", chevron="chevron-light.svg",
    ),
    "light": dict(
        chrome=CHROME, bg="#f1f1f3", surface="#ffffff", raised="#e8e8ec", border="#d3d3d9", text="#1f1f23",
        muted="#5c5c66", accent="#c2186b", fill="#c2186b", fill_hover="#a81259", on_fill="#ffffff",
        good="#0b8a3e", on_good="#ffffff",
        display="#ffffff", digits="#1f1f23", display_text="#4a4a52", viewport="#dedee3",
        stop="#b3282e", stop_hover="#8f1d22", stop_off="#ead9d9", stop_off_text="#a58a8a",
        warn_bg="#f2c14e", warn_text="#3d2c05", fault="#a3201f", notice="#8a4b12", field="#ffffff",
        badge="#e8e8ec", badge_text="#33333a", selection="#f4dfe9", chevron="chevron-dark.svg",
    ),
}

QSS = """
* { font-family: "%(font)s"; font-size: 10pt; color: %(text)s; }
QMainWindow, QWidget#root { background: %(bg)s; }
QToolTip { background: %(raised)s; color: %(text)s; border: 1px solid %(border)s; padding: 4px 6px; }

QFrame#header { background: %(chrome)s; }
QPushButton[role="tab"] { background: transparent; border: none; border-bottom: 3px solid transparent;
    border-radius: 0; padding: 13px 12px 10px 12px; color: #a4a4ac; font-size: 10.5pt; font-weight: 600; }
QPushButton[role="tab"]:hover { color: #ffffff; }
QPushButton[role="tab"][planned="true"] { color: #7c7c85; }
QPushButton[role="tab"][planned="true"]:hover { color: #c9c9cf; }
QPushButton[role="tab"]:checked { color: #ffffff; border-bottom-color: #ff6fb1; }
QFrame#subbar { background: %(surface)s; border-bottom: 1px solid %(border)s; }

QFrame#sidebar { background: %(chrome)s; border-right: 1px solid #2f2f34; }
QFrame#sidebar QLabel#appname { color: #ffffff; font-size: 12pt; font-weight: 700; }
QFrame#sidebar QFrame#siderule { background: #2f2f34; max-height: 1px; min-height: 1px; border: none; }
QLabel[role="sidecaption"] { color: #8c8c95; font-size: 8pt; font-weight: 700; }
QLabel[role="sidenote"] { color: #8c8c95; font-size: 9pt; font-weight: 600; }
QLabel#hardwarename { color: #ececee; font-weight: 700; }
QLabel#hardwarestate { color: #a4a4ac; font-size: 8pt; font-weight: 700; }
QPushButton[role="side"] { text-align: left; padding: 8px 10px; border: none; border-left: 3px solid transparent;
    border-radius: 5px; background: transparent; color: #b9b9c0; font-weight: 600; }
QPushButton[role="side"]:hover { background: #2a2a2f; color: #ffffff; }
QPushButton[role="side"]:checked { background: #34343a; color: #ffffff; font-weight: 700; border-left-color: #ff6fb1; }
QPushButton[role="side"][planned="true"] { color: #85858e; }
QPushButton[role="side"][planned="true"]:hover, QPushButton[role="side"][planned="true"]:checked { color: #d6d6da; }
QPushButton[role="run"] { text-align: left; padding: 5px 10px 6px 13px; border: none; border-radius: 5px;
    background: transparent; color: #b9b9c0; font-size: 9pt; font-weight: 600; }
QPushButton[role="run"]:hover { background: #2a2a2f; color: #ffffff; }
QPushButton[role="icon"] { background: transparent; border: none; border-radius: 5px; padding: 6px; }
QPushButton[role="icon"]:hover { background: #2a2a2f; }

/* The top bar is dark in both themes, so what sits in it keeps light-on-dark colours. */
QFrame#header QPushButton[role="nav"] { color: #a4a4ac; }
QFrame#header QPushButton[role="nav"]:hover, QFrame#header QPushButton[role="nav"]:checked {
    background: #34343a; color: #ffffff; }
QFrame#header QLabel[role="muted"] { color: #a4a4ac; }
QFrame#header QLabel#modulename { color: #ffffff; font-size: 10.5pt; font-weight: 700; }
QFrame#header QPushButton:disabled { color: #7c7c85; border-color: #45454c; background: transparent; }
QFrame#header QPushButton#stop:disabled { background: #3a2a2c; color: #8a7072; }
QFrame#header QComboBox:disabled { color: #7c7c85; border-color: #45454c; background: transparent; }
QPushButton[role="nav"] { padding: 5px 13px; border: none; border-radius: 5px; background: transparent;
    color: %(muted)s; font-weight: 600; }
QPushButton[role="nav"]:hover { background: %(raised)s; color: %(text)s; }
QPushButton[role="nav"]:checked { background: %(raised)s; color: %(text)s; font-weight: 700; }

QLabel#muted, QLabel[role="muted"] { color: %(muted)s; font-weight: 600; }
QLabel[role="heading"] { font-size: 10.5pt; font-weight: 700; }
QLabel[role="pagetitle"] { font-size: 17pt; font-weight: 700; }
QLabel[role="caption"] { font-size: 9pt; font-weight: 600; color: %(muted)s; }
QLabel[role="chip"] { font-size: 8pt; font-weight: 700; padding: 2px 8px; border-radius: 3px;
    background: %(raised)s; color: %(muted)s; }
QLabel[role="chip"][state="good"] { background: %(good)s; color: %(on_good)s; }
QLabel[role="chip"][state="warn"] { background: %(warn_bg)s; color: %(warn_text)s; }
QLabel[role="chip"][state="bad"] { background: %(stop)s; color: white; }
QLabel#banner { background: %(warn_bg)s; color: %(warn_text)s; font-size: 8pt; font-weight: 700;
    padding: 3px 9px; border-radius: 3px; }
QLabel#fault { color: %(fault)s; font-weight: 700; padding: 2px 0; }
QLabel#notice { color: %(notice)s; font-weight: 600; padding: 2px 0; }

QFrame#card { background: %(surface)s; border: 1px solid %(border)s; border-radius: 8px; }
QFrame#readout { background: %(display)s; border: 1px solid %(border)s; border-radius: 8px; }
QFrame#readout QLabel { color: %(display_text)s; font-weight: 600; }
QFrame#readout QLabel[role="caption"] { color: %(muted)s; }
QFrame#readout QLabel#mm { color: %(digits)s; font-weight: 700; }
QFrame#readout QLabel#mmunit { color: %(muted)s; }
QFrame#readout QLabel[role="badge"] { color: %(badge_text)s; }
QFrame#readout QLabel[role="badge"][active="true"] { color: %(warn_text)s; }
QFrame#readout QLabel[role="chip"] { color: %(muted)s; font-weight: 700; }
QFrame#readout QLabel[role="chip"][state="good"] { color: %(on_good)s; }
QFrame#readout QLabel[role="chip"][state="warn"] { color: %(warn_text)s; }
QFrame#readout QLabel[role="chip"][state="bad"] { color: white; }
QFrame#viewport { background: %(viewport)s; border: none; border-bottom-left-radius: 7px; border-bottom-right-radius: 7px; }
QFrame#viewport QLabel { color: %(muted)s; font-weight: 600; }
QLabel#digits { font-family: "%(mono)s"; font-size: 12pt; font-weight: 700; color: %(display_text)s; }
QLabel#mm { font-family: "%(mono)s"; font-size: 26pt; font-weight: 700; color: %(digits)s; }
QLabel#mmunit { font-size: 10.5pt; font-weight: 600; color: %(muted)s; }
QLabel[role="badge"] { background: %(badge)s; color: %(badge_text)s; border-radius: 4px; padding: 3px 10px; font-weight: 600; }
QLabel[role="badge"][active="true"] { background: %(warn_bg)s; color: %(warn_text)s; }

QPushButton { background: %(raised)s; border: 1px solid %(border)s; border-radius: 6px; padding: 7px 14px; font-weight: 600; }
QPushButton:hover { border-color: %(accent)s; }
QPushButton:pressed { background: %(selection)s; }
QPushButton:disabled { color: %(muted)s; background: transparent; border-color: %(border)s; }
QPushButton[role="primary"] { background: %(fill)s; color: %(on_fill)s; border: 1px solid %(fill)s; font-weight: 700; }
QPushButton[role="primary"]:hover { background: %(fill_hover)s; border-color: %(fill_hover)s; }
QPushButton[role="primary"]:disabled { background: %(raised)s; color: %(muted)s; border-color: %(border)s; }
QPushButton[role="quiet"] { padding: 3px 10px; font-size: 9pt; }
QPushButton[role="jog"] { padding: 4px 2px; font-weight: 700; }
QPushButton#stop { background: %(stop)s; color: white; border: none; font-size: 11pt; font-weight: 800;
    padding: 7px 22px; border-radius: 6px; }
QPushButton#stop:hover { background: %(stop_hover)s; }
QPushButton#stop:disabled { background: #3a2a2c; color: #8a7072; }

QLineEdit, QComboBox, QPlainTextEdit, QTableWidget { background: %(field)s; border: 1px solid %(border)s;
    border-radius: 6px; padding: 6px 8px; selection-background-color: %(fill)s; selection-color: %(on_fill)s; }
QLineEdit:focus, QComboBox:focus { border-color: %(accent)s; }
QLineEdit:disabled, QComboBox:disabled { color: %(muted)s; background: transparent; }
QComboBox { padding-right: 26px; font-weight: 600; }
QComboBox::drop-down { subcontrol-origin: padding; subcontrol-position: center right; border: none; width: 24px; }
QComboBox::down-arrow { image: url("%(chevron_url)s"); width: 12px; height: 12px; }
QComboBox QAbstractItemView { background: %(surface)s; border: 1px solid %(border)s; selection-background-color: %(selection)s;
    selection-color: %(text)s; outline: none; padding: 2px; }
QComboBox[role="quiet"] { padding: 3px 24px 3px 8px; font-size: 9pt; }
QPlainTextEdit { font-family: "%(mono)s"; font-size: 9.5pt; }
QTableWidget { gridline-color: %(border)s; padding: 0; }
QHeaderView::section { background: %(raised)s; color: %(muted)s; border: none; border-bottom: 1px solid %(border)s;
    padding: 6px 8px; font-weight: 700; font-size: 8pt; }
QTableWidget::item { padding: 3px 8px; }
QTableCornerButton::section { background: %(raised)s; border: none; }

QSlider::groove:horizontal { height: 4px; border-radius: 2px; background: %(raised)s; }
QSlider::sub-page:horizontal { border-radius: 2px; background: %(fill)s; }
QSlider::handle:horizontal { width: 14px; height: 14px; margin: -6px 0; border-radius: 8px; background: %(fill)s;
    border: 1px solid %(surface)s; }
QSlider::handle:horizontal:disabled, QSlider::sub-page:horizontal:disabled { background: %(muted)s; }

QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: %(border)s; border-radius: 4px; min-height: 24px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 2px; }
QScrollBar::handle:horizontal { background: %(border)s; border-radius: 4px; min-width: 24px; }
"""

current = dict(PALETTES["dark"])
active = "dark"         # the name of the theme in use


def apply(app, name):
    """Style the whole application. Returns the palette in use."""
    global active
    active = name if name in PALETTES else "dark"
    palette = PALETTES[active]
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
