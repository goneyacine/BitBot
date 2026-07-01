# style.py — BitBot UI design tokens

DARK_BG         = "#0D0F14"
PANEL_BG        = "#161A22"
CARD_BG         = "#1A1F2B"
BORDER          = "#252D3D"
ACCENT_CYAN     = "#00E5FF"
ACCENT_ORANGE   = "#FF6B35"
TEXT_PRIMARY    = "#E8EAF0"
TEXT_SECONDARY  = "#6B7A99"
TEXT_MONO       = "#A8FFD0"   # telemetry green for live readouts
SUCCESS         = "#00C896"
DANGER          = "#FF4757"

FONT_MONO   = "JetBrains Mono, Consolas, monospace"
FONT_UI     = "Inter, Segoe UI, sans-serif"

APP_STYLE = f"""
/* ── Global ── */
QMainWindow, QWidget {{
    background-color: {DARK_BG};
    color: {TEXT_PRIMARY};
    font-family: {FONT_UI};
    font-size: 12px;
}}

/* ── Control panel frame ── */
QFrame#controlPanel {{
    background-color: {PANEL_BG};
    border-left: 1px solid {BORDER};
}}

/* ── Section headers ── */
QLabel#sectionTitle {{
    color: {ACCENT_CYAN};
    font-size: 10px;
    font-family: {FONT_MONO};
    letter-spacing: 3px;
    padding: 6px 0px 4px 0px;
    border-bottom: 1px solid {BORDER};
}}

/* ── Leg cards ── */
QFrame#legCard {{
    background-color: {CARD_BG};
    border: 1px solid {BORDER};
    border-left: 2px solid {ACCENT_CYAN};
    border-radius: 4px;
    margin: 2px 0px;
    padding: 4px;
}}

QLabel#legTitle {{
    color: {ACCENT_CYAN};
    font-family: {FONT_MONO};
    font-size: 11px;
    font-weight: bold;
    letter-spacing: 1px;
}}

/* ── Sub-labels (Feet Position / Joints Angles) ── */
QLabel#subLabel {{
    color: {TEXT_SECONDARY};
    font-size: 10px;
    font-family: {FONT_MONO};
    letter-spacing: 1px;
    margin-top: 4px;
}}

/* ── Axis / joint labels ── */
QLabel#axisLabel {{
    color: {TEXT_SECONDARY};
    font-family: {FONT_MONO};
    font-size: 10px;
    qproperty-alignment: AlignCenter;
}}

/* ── Live readout labels (animation mode) ── */
QLabel#readoutLabel {{
    color: {TEXT_MONO};
    font-family: {FONT_MONO};
    font-size: 11px;
    font-weight: bold;
    background-color: #0D1A14;
    border: 1px solid #1A3828;
    border-radius: 3px;
    padding: 2px 6px;
    qproperty-alignment: AlignCenter;
    min-width: 52px;
    min-height: 22px;
}}

/* ── Spin boxes ── */
QDoubleSpinBox {{
    background-color: #0D1118;
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER};
    border-radius: 3px;
    padding: 3px 4px;
    font-family: {FONT_MONO};
    font-size: 11px;
    min-width: 58px;
    min-height: 22px;
}}
QDoubleSpinBox:focus {{
    border: 1px solid {ACCENT_CYAN};
}}
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{
    background-color: {BORDER};
    width: 14px;
    border: none;
}}
QDoubleSpinBox::up-button:hover, QDoubleSpinBox::down-button:hover {{
    background-color: {ACCENT_CYAN};
}}

/* ── Scroll area ── */
QScrollArea {{
    border: none;
    background-color: transparent;
}}
QScrollBar:vertical {{
    background: {PANEL_BG};
    width: 6px;
    margin: 0;
    border-radius: 3px;
}}
QScrollBar::handle:vertical {{
    background: {BORDER};
    border-radius: 3px;
    min-height: 20px;
}}
QScrollBar::handle:vertical:hover {{
    background: {ACCENT_CYAN};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}

/* ── Primary button (Play / Refresh) ── */
QPushButton#primaryBtn {{
    background-color: transparent;
    color: {ACCENT_CYAN};
    border: 1px solid {ACCENT_CYAN};
    border-radius: 3px;
    padding: 5px 12px;
    font-family: {FONT_MONO};
    font-size: 11px;
    letter-spacing: 1px;
}}
QPushButton#primaryBtn:hover {{
    background-color: {ACCENT_CYAN};
    color: {DARK_BG};
}}
QPushButton#primaryBtn:pressed {{
    background-color: #00b8cc;
}}

/* ── Secondary button (Replay) ── */
QPushButton#secondaryBtn {{
    background-color: transparent;
    color: {TEXT_SECONDARY};
    border: 1px solid {BORDER};
    border-radius: 3px;
    padding: 5px 12px;
    font-family: {FONT_MONO};
    font-size: 11px;
}}
QPushButton#secondaryBtn:hover {{
    color: {TEXT_PRIMARY};
    border-color: {TEXT_SECONDARY};
}}

/* ── Animation clip buttons ── */
QPushButton#clipBtn {{
    background-color: {CARD_BG};
    color: {TEXT_SECONDARY};
    border: 1px solid {BORDER};
    border-radius: 3px;
    padding: 6px 8px;
    font-family: {FONT_MONO};
    font-size: 10px;
    text-align: left;
}}
QPushButton#clipBtn:hover {{
    color: {TEXT_PRIMARY};
    border-color: {ACCENT_CYAN};
    background-color: #1E2530;
}}
QPushButton#clipBtn:pressed {{
    background-color: #0D1520;
    color: {ACCENT_CYAN};
    border-color: {ACCENT_CYAN};
}}

/* ── Animations panel frame ── */
QFrame#animationsPanel {{
    background-color: {PANEL_BG};
    border-top: 1px solid {BORDER};
}}

/* ── Checkbox ── */
QCheckBox {{
    color: {TEXT_SECONDARY};
    font-family: {FONT_MONO};
    font-size: 11px;
    spacing: 6px;
}}
QCheckBox:hover {{
    color: {TEXT_PRIMARY};
}}
QCheckBox::indicator {{
    width: 14px;
    height: 14px;
    border: 1px solid {BORDER};
    border-radius: 2px;
    background-color: {CARD_BG};
}}
QCheckBox::indicator:checked {{
    background-color: {ACCENT_CYAN};
    border-color: {ACCENT_CYAN};
}}

/* ── Selected animation label ── */
QLabel#selectedClip {{
    color: {ACCENT_ORANGE};
    font-family: {FONT_MONO};
    font-size: 11px;
    font-weight: bold;
}}

/* ── Panel title bar ── */
QLabel#panelTitle {{
    color: {TEXT_PRIMARY};
    font-size: 13px;
    font-family: {FONT_UI};
    font-weight: bold;
    padding: 8px 0px 4px 0px;
}}
"""
