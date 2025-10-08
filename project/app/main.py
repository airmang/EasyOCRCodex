"""애플리케이션 진입점."""
from __future__ import annotations

import sys

from PyQt6.QtWidgets import QAction, QApplication, QMainWindow

from app.common.logging import get_logger
from app.ui.wizard import TemplateWizard


class MainWindow(QMainWindow):
    """최상위 메인 창."""

    def __init__(self) -> None:
        super().__init__()
        self.logger = get_logger(__name__)
        self.setWindowTitle("School OCR")
        self.resize(960, 640)
        self._wizard = TemplateWizard()
        self.setCentralWidget(self._wizard)
        self._setup_menu()
        self.logger.debug("메인 창 초기화 완료")

    def _setup_menu(self) -> None:
        file_menu = self.menuBar().addMenu("파일(&F)")
        exit_action = QAction("종료(&X)", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(QApplication.instance().quit)
        file_menu.addAction(exit_action)


def main() -> None:
    """애플리케이션 실행."""
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    exit_code = app.exec()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
