"""마법사 UI 구현."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QObject, Qt, QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QProgressBar,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWizard,
    QWizardPage,
)

from app.batch.processor import from_paths
from app.common.config import OUTPUT_DIR, load_settings, update_settings
from app.common.logging import get_logger
from app.export.excel import export_rows
from app.template.annotator import TemplateAnnotator
from app.template.model import TemplateDef
from app.template.store import TemplateStore

LOGGER = get_logger(__name__)


class TemplateWizard(QWizard):
    """템플릿 기반 OCR 마법사."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("School OCR 마법사")
        self.resize(1000, 700)
        self._store = TemplateStore()
        self._settings = load_settings()
        self._selected_template: Optional[TemplateDef] = None
        self._selected_files: List[str] = []
        self._results: List[Dict[str, str]] = []

        self.addPage(TemplateSelectionPage(self._store))
        self.addPage(FieldPreviewPage())
        self.addPage(ProcessingPage())
        self.addPage(ResultPage())

    def set_selected_template(self, template: TemplateDef) -> None:
        LOGGER.debug("선택된 템플릿: %s", template.id)
        self._selected_template = template
        self._settings["recent_template_id"] = template.id
        update_settings({"recent_template_id": template.id})

    def get_selected_template(self) -> Optional[TemplateDef]:
        return self._selected_template

    def set_selected_files(self, files: List[str]) -> None:
        LOGGER.debug("선택된 파일 수: %d", len(files))
        self._selected_files = files
        if files:
            last_dir = str(Path(files[-1]).parent)
            self._settings["last_open_dir"] = last_dir
            update_settings({"last_open_dir": last_dir})

    def get_selected_files(self) -> List[str]:
        return self._selected_files

    def set_results(self, results: List[Dict[str, str]]) -> None:
        LOGGER.debug("결과 행 수: %d", len(results))
        self._results = results

    def get_results(self) -> List[Dict[str, str]]:
        return self._results

    def get_settings(self) -> Dict[str, Any]:
        return self._settings

    def refresh_settings(self) -> None:
        self._settings = load_settings()


class TemplateSelectionPage(QWizardPage):
    """1단계: 템플릿 선택."""

    def __init__(self, store: TemplateStore) -> None:
        super().__init__()
        self.store = store
        self.setTitle("1단계 - 템플릿 선택")
        layout = QVBoxLayout(self)

        self.template_list = QListWidget()
        self.template_list.itemSelectionChanged.connect(self._on_selection_changed)
        layout.addWidget(self.template_list)

        button_row = QHBoxLayout()
        self.refresh_button = QPushButton("새로고침")
        self.refresh_button.clicked.connect(self.refresh_templates)
        self.annotator_button = QPushButton("템플릿 편집기 열기")
        self.annotator_button.clicked.connect(self._open_annotator)
        button_row.addWidget(self.refresh_button)
        button_row.addWidget(self.annotator_button)
        layout.addLayout(button_row)

        self._annotator_window: Optional[TemplateAnnotator] = None

    def initializePage(self) -> None:  # noqa: D401
        self.refresh_templates()

    def refresh_templates(self) -> None:
        self.template_list.clear()
        templates = self.store.list()
        wizard: TemplateWizard = self.wizard()  # type: ignore[assignment]
        wizard.refresh_settings()
        if not templates:
            QMessageBox.information(self, "안내", "저장된 템플릿이 없습니다. 템플릿 편집기를 통해 생성하세요.")
            return
        recent_id = wizard.get_settings().get("recent_template_id")
        selected_row = -1
        for row, template in enumerate(templates):
            item = QListWidgetItem(f"{template.name} ({template.id})")
            item.setData(Qt.ItemDataRole.UserRole, template)
            self.template_list.addItem(item)
            if template.id == recent_id:
                selected_row = row
        if selected_row >= 0:
            self.template_list.setCurrentRow(selected_row)
        self.completeChanged.emit()

    def _on_selection_changed(self) -> None:
        item = self.template_list.currentItem()
        if not item:
            return
        template = item.data(Qt.ItemDataRole.UserRole)
        wizard: TemplateWizard = self.wizard()  # type: ignore[assignment]
        wizard.set_selected_template(template)
        self.completeChanged.emit()

    def isComplete(self) -> bool:  # noqa: D401
        return self.template_list.currentItem() is not None

    def _open_annotator(self) -> None:
        if self._annotator_window is None:
            self._annotator_window = TemplateAnnotator()
            self._annotator_window.destroyed.connect(self._on_annotator_closed)
        self._annotator_window.show()
        self._annotator_window.raise_()
        self._annotator_window.activateWindow()

    def _on_annotator_closed(self) -> None:
        self._annotator_window = None
        self.refresh_templates()


class FieldPreviewPage(QWizardPage):
    """2단계: 필드 목록 확인."""

    def __init__(self) -> None:
        super().__init__()
        self.setTitle("2단계 - 필드 확인")
        layout = QVBoxLayout(self)
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(["ID", "이름", "타입", "X", "Y", "W", "H"])
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table)

    def initializePage(self) -> None:  # noqa: D401
        wizard: TemplateWizard = self.wizard()  # type: ignore[assignment]
        template = wizard.get_selected_template()
        if not template:
            self.table.setRowCount(0)
            return
        fields = template.fields
        self.table.clearContents()
        self.table.setRowCount(len(fields))
        for row, field in enumerate(fields):
            values = [
                field.id,
                field.name,
                field.type.value,
                str(field.rect.x),
                str(field.rect.y),
                str(field.rect.width),
                str(field.rect.height),
            ]
            for col, value in enumerate(values):
                self.table.setItem(row, col, QTableWidgetItem(value))
        self.table.resizeColumnsToContents()


class BatchWorker(QObject):
    """비동기 일괄 처리."""

    finished = pyqtSignal(list)
    failed = pyqtSignal(str)
    progress = pyqtSignal(int, int, str)

    def __init__(self, paths: List[str], template: TemplateDef) -> None:
        super().__init__()
        self.paths = paths
        self.template = template
        self.issues: List[tuple[str, str]] = []

    def run(self) -> None:
        try:
            results = from_paths(self.paths, self.template, self._progress, self._collect_issue)
            self.finished.emit(results)
        except Exception as exc:  # noqa: BLE001
            LOGGER.exception("배치 처리 실패")
            self.failed.emit(str(exc))

    def _progress(self, current: int, total: int, path: Path) -> None:
        self.progress.emit(current, total, str(path))

    def _collect_issue(self, path: Path, message: str) -> None:
        self.issues.append((str(path), message))


class ProcessingPage(QWizardPage):
    """3단계: 파일 선택 및 처리."""

    def __init__(self) -> None:
        super().__init__()
        self.setTitle("3단계 - 문서 처리")
        self._completed = False
        layout = QVBoxLayout(self)

        self.file_list = QListWidget()
        layout.addWidget(self.file_list)

        button_row = QHBoxLayout()
        self.add_button = QPushButton("파일 선택")
        self.add_button.clicked.connect(self._select_files)
        button_row.addWidget(self.add_button)
        layout.addLayout(button_row)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        layout.addWidget(self.progress_bar)

        self.status_label = QLabel("파일을 선택한 뒤 처리 버튼을 눌러주세요.")
        layout.addWidget(self.status_label)

        self.process_button = QPushButton("처리 시작")
        self.process_button.clicked.connect(self._start_processing)
        layout.addWidget(self.process_button)

        self.thread: Optional[QThread] = None
        self.worker: Optional[BatchWorker] = None

    def initializePage(self) -> None:  # noqa: D401
        self._completed = False
        self.progress_bar.setValue(0)
        self.status_label.setText("파일을 선택한 뒤 처리 버튼을 눌러주세요.")
        self.process_button.setEnabled(True)
        self.add_button.setEnabled(True)
        wizard: TemplateWizard = self.wizard()  # type: ignore[assignment]
        self.file_list.clear()
        for file_path in wizard.get_selected_files():
            self.file_list.addItem(file_path)
        self.completeChanged.emit()

    def isComplete(self) -> bool:  # noqa: D401
        return self._completed

    def _select_files(self) -> None:
        wizard: TemplateWizard = self.wizard()  # type: ignore[assignment]
        start_dir = Path(wizard.get_settings().get("last_open_dir", str(Path.home())))
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "문서 파일 선택",
            str(start_dir),
            "PDF/이미지 (*.pdf *.png *.jpg *.jpeg *.bmp *.tif *.tiff)"
        )
        if not files:
            return
        wizard.set_selected_files(files)
        self.file_list.clear()
        for file_path in files:
            self.file_list.addItem(file_path)
        self.status_label.setText(f"선택된 파일 {len(files)}개")
        self.completeChanged.emit()

    def _start_processing(self) -> None:
        wizard: TemplateWizard = self.wizard()  # type: ignore[assignment]
        template = wizard.get_selected_template()
        files = wizard.get_selected_files()
        if not template:
            QMessageBox.warning(self, "경고", "템플릿을 먼저 선택하세요.")
            return
        if not files:
            QMessageBox.warning(self, "경고", "처리할 파일을 선택하세요.")
            return
        self.process_button.setEnabled(False)
        self.add_button.setEnabled(False)
        self._completed = False
        wizard.set_results([])
        self.completeChanged.emit()

        self.thread = QThread(self)
        self.worker = BatchWorker(files, template)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.finished.connect(self._on_finished)
        self.worker.failed.connect(self._on_failed)
        self.worker.progress.connect(self._on_progress)
        self.worker.finished.connect(self.thread.quit)
        self.worker.failed.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.worker.failed.connect(self.worker.deleteLater)
        self.thread.finished.connect(self._clear_thread)
        self.thread.start()
        self.status_label.setText("처리 중...")

    def _clear_thread(self) -> None:
        if self.thread:
            self.thread.deleteLater()
            self.thread = None
        self.worker = None

    def _on_progress(self, current: int, total: int, path: str) -> None:
        percent = int((current / total) * 100)
        self.progress_bar.setValue(percent)
        self.status_label.setText(f"처리 중 {current}/{total}: {path}")

    def _on_finished(self, results: List[Dict[str, str]]) -> None:
        issues = list(self.worker.issues) if self.worker else []
        wizard: TemplateWizard = self.wizard()  # type: ignore[assignment]
        wizard.set_results(results)
        self.progress_bar.setValue(100)
        self.status_label.setText("처리가 완료되었습니다.")
        self.process_button.setEnabled(True)
        self.add_button.setEnabled(True)
        self._completed = True
        self.completeChanged.emit()
        if issues:
            summary = "
".join(f"{Path(path).name}: {msg}" for path, msg in issues[:5])
            if len(issues) > 5:
                summary += "
..."
            QMessageBox.warning(
                self,
                "주의",
                "일부 문서에서 문제가 발생했습니다. 상세 내용은 로그 파일을 확인하세요.
" + summary,
            )

    def _on_failed(self, message: str) -> None:
        QMessageBox.critical(self, "오류", f"처리 중 오류가 발생했습니다: {message}")
        self.status_label.setText(f"오류: {message}")
        self.process_button.setEnabled(True)
        self.add_button.setEnabled(True)
        self._completed = False
        self.completeChanged.emit()


class ResultPage(QWizardPage):
    """4단계: 결과 확인 및 내보내기."""

    def __init__(self) -> None:
        super().__init__()
        self.setTitle("4단계 - 결과 확인")
        layout = QVBoxLayout(self)
        self.table = QTableWidget()
        layout.addWidget(self.table)
        self.export_button = QPushButton("엑셀로 내보내기")
        self.export_button.clicked.connect(self._export_excel)
        layout.addWidget(self.export_button)

    def initializePage(self) -> None:  # noqa: D401
        wizard: TemplateWizard = self.wizard()  # type: ignore[assignment]
        results = wizard.get_results()
        if not results:
            self.table.clear()
            self.table.setRowCount(0)
            self.table.setColumnCount(0)
            self.table.setHorizontalHeaderLabels([])
            self.export_button.setEnabled(False)
            return
        self.export_button.setEnabled(True)
        columns = list({key for row in results for key in row.keys()})
        if not columns:
            columns = ["결과"]
        self.table.setRowCount(len(results))
        self.table.setColumnCount(len(columns))
        self.table.setHorizontalHeaderLabels(columns)
        for row_idx, row in enumerate(results):
            for col_idx, column in enumerate(columns):
                self.table.setItem(row_idx, col_idx, QTableWidgetItem(row.get(column, "")))
        self.table.resizeColumnsToContents()

    def _export_excel(self) -> None:
        wizard: TemplateWizard = self.wizard()  # type: ignore[assignment]
        results = wizard.get_results()
        if not results:
            QMessageBox.warning(self, "경고", "내보낼 데이터가 없습니다.")
            return
        default_path = OUTPUT_DIR / "result.xlsx"
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "엑셀 저장 위치",
            str(default_path),
            "Excel 파일 (*.xlsx)"
        )
        if not file_path:
            return
        export_rows(results, file_path)
        QMessageBox.information(self, "완료", "엑셀 파일이 저장되었습니다.")
