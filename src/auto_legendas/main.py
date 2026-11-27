from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from auto_legendas.ui.main_window import MainWindow


STYLESHEET = """
QWidget {
    background: #10151f;
    color: #f4f7fb;
    font-family: "Segoe UI";
    font-size: 14px;
}
QLabel#title {
    font-size: 30px;
    font-weight: 700;
    color: #ffffff;
}
QLabel#dropArea {
    border: 2px dashed #54657f;
    border-radius: 12px;
    background: #161e2c;
    padding: 24px;
    color: #b9c5d8;
}
QLineEdit, QComboBox {
    border: 1px solid #3a475c;
    border-radius: 7px;
    background: #161e2c;
    padding: 9px;
}
QPushButton {
    border: 1px solid #53647e;
    border-radius: 7px;
    background: #263348;
    padding: 9px 15px;
}
QPushButton:hover {
    background: #32435e;
}
QPushButton#primaryButton {
    border: none;
    background: #2f7df6;
    color: white;
    font-weight: 700;
}
QPushButton#primaryButton:hover {
    background: #4b91ff;
}
QPushButton:disabled {
    background: #3b4656;
    color: #8e99a9;
}
QProgressBar {
    border: none;
    border-radius: 6px;
    background: #232d3d;
    height: 12px;
    text-align: center;
}
QProgressBar::chunk {
    border-radius: 6px;
    background: #2f7df6;
}
"""


def main() -> None:
    app = QApplication(sys.argv)
    app.setApplicationName("Auto Legendas")
    app.setStyleSheet(STYLESHEET)
    window = MainWindow()
    window.show()
    raise SystemExit(app.exec())


if __name__ == "__main__":
    main()
