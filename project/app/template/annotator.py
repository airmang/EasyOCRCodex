"""템플릿 ROI 어노테이터."""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QAction, QImageReader, QPainter, QPen, QPixmap, QStandardItem, QStandardItemModel
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsView,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from app.common.config import load_settings, update_settings
from app.common.logging import get_logger
from app.template.model import FieldDef, FieldType, Rect, TemplateDef
from app.template.store import TemplateStore


@dataclass
class FieldGraphic:
    """그래픽 항목과 데이터 매핑."""

    item: QGraphicsRectItem
    field: FieldDef


class AnnotationScene(QGraphicsScene):
    """이미지와 ROI를 담는 씬."""

    def __init__(self) -> None:
        super().__init__()
        self.setBackgroundBrush(Qt.GlobalColor.lightGray)


class AnnotationView(QGraphicsView):
    """ROI 드래그를 처리하는 뷰."""

    fieldCreated = pyqtSignal(QRectF)

    def __init__(self, scene: AnnotationScene, parent: Optional[QWidget] = None) -> None:
        super().__init__(scene, parent)
        self._scene = scene
        self._start_pos: Optional[QPointF] = None
        self._temp_rect: Optional[QGraphicsRectItem] = None
        self._pixmap_item = None
        self._zoom = 1.0
        self.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        self.setMouseTracking(True)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)

    def set_pixmap(self, pixmap: QPixmap) -> None:
        self._scene.clear()
        self._pixmap_item = self._scene.addPixmap(pixmap)
        self.setSceneRect(self._pixmap_item.boundingRect())
        self._zoom = 1.0
        self.resetTransform()

    def mousePressEvent(self, event):  # noqa: D401, ANN001
        if event.button() == Qt.MouseButton.LeftButton and self._pixmap_item:
            self._start_pos = self.mapToScene(event.position().toPoint())
            self._temp_rect = self._scene.addRect(QRectF(self._start_pos, self._start_pos), self._preview_pen())
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):  # noqa: D401, ANN001
        if self._start_pos and self._temp_rect:
            current = self.mapToScene(event.position().toPoint())
            rect = QRectF(self._start_pos, current).normalized()
            self._temp_rect.setRect(rect)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):  # noqa: D401, ANN001
        if event.button() == Qt.MouseButton.LeftButton and self._start_pos and self._temp_rect:
            rect = self._temp_rect.rect()
            self._scene.removeItem(self._temp_rect)
            self._temp_rect = None
            self.fieldCreated.emit(rect)
        self._start_pos = None
        super().mouseReleaseEvent(event)

    def wheelEvent(self, event):  # noqa: D401, ANN001
        zoom_in_factor = 1.2
        zoom_out_factor = 1 / zoom_in_factor
        factor = zoom_in_factor if event.angleDelta().y() > 0 else zoom_out_factor
        self._zoom *= factor
        self.scale(factor, factor)

    @staticmethod
    def _preview_pen() -> QPen:
        pen = QPen(Qt.GlobalColor.red)
        pen.setStyle(Qt.PenStyle.DashLine)
        pen.setWidth(2)
        return pen


class FieldTableModel(QStandardItemModel):
    """필드 목록 모델."""

    HEADERS = ["이름", "타입", "X", "Y", "W", "H"]

    def __init__(self) -> None:
        super().__init__(0, len(self.HEADERS))
        self.setHorizontalHeaderLabels(self.HEADERS)

    def update_fields(self, fields: List[FieldDef]) -> None:
        self.setRowCount(0)
        for field in fields:
            row = [
                QStandardItem(field.name),
                QStandardItem(field.type.value),
                QStandardItem(str(field.rect.x)),
                QStandardItem(str(field.rect.y)),
                QStandardItem(str(field.rect.width)),
                QStandardItem(str(field.rect.height)),
            ]
            for item in row:
                item.setEditable(False)
            self.appendRow(row)


class TemplateAnnotator(QMainWindow):
    """템플릿 ROI 지정 도구."""

    def __init__(self) -> None:
        super().__init__()
        self.logger = get_logger(__name__)
        self.setWindowTitle("템플릿 어노테이터")
        self.resize(1200, 800)
        self._store = TemplateStore()
        self._settings = load_settings()
        self._scene = AnnotationScene()
        self._view = AnnotationView(self._scene)
        self._view.fieldCreated.connect(self._handle_field_created)
        self._table_model = FieldTableModel()
        self._fields: List[FieldDef] = []
        self._graphics: Dict[str, FieldGraphic] = {}
        self._current_template_id: Optional[str] = None
        self._current_image_path: Optional[Path] = None

        self._build_ui()
        self._create_actions()

    def _build_ui(self) -> None:
        central = QWidget(self)
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)

        layout.addWidget(self._view, stretch=3)

        side_panel = QVBoxLayout()
        layout.addLayout(side_panel, stretch=2)

        template_box = QGroupBox("템플릿 정보")
        template_form = QFormLayout()
        self._template_name = QLineEdit()
        self._dpi_spin = QSpinBox()
        self._dpi_spin.setRange(72, 600)
        self._dpi_spin.setValue(int(self._settings.get("pdf_dpi", 300)))
        template_form.addRow("템플릿 이름", self._template_name)
        template_form.addRow("DPI", self._dpi_spin)
        template_box.setLayout(template_form)
        side_panel.addWidget(template_box)

        side_panel.addWidget(QLabel("필드 목록"))
        self._table_view = QTableView()
        self._table_view.setModel(self._table_model)
        self._table_view.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self._table_view.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self._table_view.horizontalHeader().setStretchLastSection(True)
        self._table_view.selectionModel().selectionChanged.connect(self._sync_selection)
        side_panel.addWidget(self._table_view)

        field_box = QGroupBox("선택 필드 편집")
        field_form = QFormLayout()
        self._field_name = QLineEdit()
        self._field_type = QComboBox()
        for field_type in FieldType:
            self._field_type.addItem(field_type.value, field_type)
        self._field_name.textEdited.connect(self._update_field_name)
        self._field_type.currentIndexChanged.connect(self._update_field_type)
        field_form.addRow("필드 이름", self._field_name)
        field_form.addRow("필드 타입", self._field_type)
        field_box.setLayout(field_form)
        side_panel.addWidget(field_box)

        button_row = QHBoxLayout()
        self._delete_button = QPushButton("선택 필드 삭제")
        self._delete_button.clicked.connect(self._delete_selected_field)
        button_row.addWidget(self._delete_button)
        side_panel.addLayout(button_row)

        side_panel.addStretch()
        side_panel.addWidget(QLabel("드래그하여 새 ROI를 추가하세요."))

    def _create_actions(self) -> None:
        menu = self.menuBar().addMenu("파일")
        open_action = QAction("템플릿 이미지 열기", self)
        open_action.triggered.connect(self._open_image)
        save_action = QAction("저장", self)
        save_action.triggered.connect(self._save_template)
        menu.addAction(open_action)
        menu.addAction(save_action)

    # region Field management
    def _handle_field_created(self, rect: QRectF) -> None:
        if not self._current_image_path:
            return
        if rect.width() < 5 or rect.height() < 5:
            return
        bounded = rect.intersected(self._scene.sceneRect())
        field_id = uuid.uuid4().hex
        field = FieldDef(
            id=field_id,
            name=f"필드{len(self._fields) + 1}",
            rect=Rect(
                x=int(round(bounded.x())),
                y=int(round(bounded.y())),
                width=int(round(bounded.width())),
                height=int(round(bounded.height())),
            ),
            type=FieldType.TEXT,
        )
        self._fields.append(field)
        self._add_graphic(field)
        self._refresh_table()
        self._select_field(field.id)

    def _add_graphic(self, field: FieldDef) -> None:
        pen = QPen(Qt.GlobalColor.blue)
        pen.setWidth(2)
        rect_item = self._scene.addRect(
            QRectF(field.rect.x, field.rect.y, field.rect.width, field.rect.height), pen
        )
        rect_item.setFlag(QGraphicsRectItem.GraphicsItemFlag.ItemIsSelectable, True)
        rect_item.setToolTip(f"{field.name} ({field.type.value})")
        self._graphics[field.id] = FieldGraphic(item=rect_item, field=field)

    def _refresh_table(self) -> None:
        self._table_model.update_fields(self._fields)
        self._table_view.resizeColumnsToContents()
        self._update_graphic_styles()

    def _select_field(self, field_id: str) -> None:
        for row, field in enumerate(self._fields):
            if field.id == field_id:
                self._table_view.selectRow(row)
                self._populate_field_editor(field)
                break

    def _sync_selection(self, *_args) -> None:  # noqa: ANN002
        indexes = self._table_view.selectionModel().selectedRows()
        if not indexes:
            self._field_name.clear()
            return
        row = indexes[0].row()
        field = self._fields[row]
        self._populate_field_editor(field)
        self._update_graphic_styles(active_id=field.id)

    def _populate_field_editor(self, field: FieldDef) -> None:
        self._field_name.blockSignals(True)
        self._field_type.blockSignals(True)
        self._field_name.setText(field.name)
        index = self._field_type.findData(field.type)
        self._field_type.setCurrentIndex(max(index, 0))
        self._field_name.blockSignals(False)
        self._field_type.blockSignals(False)

    def _update_field_name(self, text: str) -> None:
        indexes = self._table_view.selectionModel().selectedRows()
        if not indexes:
            return
        field = self._fields[indexes[0].row()]
        field.name = text
        graphic = self._graphics.get(field.id)
        if graphic:
            graphic.field = field
        self._refresh_table()

    def _update_field_type(self) -> None:
        indexes = self._table_view.selectionModel().selectedRows()
        if not indexes:
            return
        field = self._fields[indexes[0].row()]
        field.type = self._field_type.currentData()
        graphic = self._graphics.get(field.id)
        if graphic:
            graphic.field = field
        self._refresh_table()

    def _update_graphic_styles(self, active_id: Optional[str] = None) -> None:
        for field_id, graphic in self._graphics.items():
            pen = QPen(Qt.GlobalColor.blue if field_id != active_id else Qt.GlobalColor.red)
            pen.setWidth(3 if field_id == active_id else 2)
            graphic.item.setPen(pen)
            graphic.item.setToolTip(f"{graphic.field.name} ({graphic.field.type.value})")

    def _delete_selected_field(self) -> None:
        indexes = self._table_view.selectionModel().selectedRows()
        if not indexes:
            return
        row = indexes[0].row()
        field = self._fields.pop(row)
        graphic = self._graphics.pop(field.id, None)
        if graphic:
            self._scene.removeItem(graphic.item)
        self._refresh_table()

    # endregion

    def _open_image(self) -> None:
        start_dir = Path(self._settings.get("last_open_dir", str(Path.home())))
        file_name, _ = QFileDialog.getOpenFileName(
            self,
            "템플릿 이미지 열기",
            str(start_dir),
            "이미지 파일 (*.png *.jpg *.jpeg *.bmp *.tif *.tiff)"
        )
        if not file_name:
            return
        reader = QImageReader(file_name)
        reader.setAutoTransform(True)
        image = reader.read()
        if image.isNull():
            QMessageBox.warning(self, "오류", "이미지를 불러오지 못했습니다.")
            return
        pixmap = QPixmap.fromImage(image)
        self._view.set_pixmap(pixmap)
        self._current_image_path = Path(file_name)
        self._fields.clear()
        self._graphics.clear()
        self._table_model.setRowCount(0)
        self._template_name.setText(self._current_image_path.stem)
        self._current_template_id = None
        self._settings["last_open_dir"] = str(self._current_image_path.parent)
        update_settings({"last_open_dir": self._settings["last_open_dir"]})
        self.statusBar().showMessage(f"이미지 로드: {file_name}")

    def _save_template(self) -> None:
        if not self._current_image_path:
            QMessageBox.warning(self, "경고", "먼저 템플릿 이미지를 열어주세요.")
            return
        if not self._fields:
            QMessageBox.warning(self, "경고", "최소 한 개의 필드를 지정해야 합니다.")
            return
        if not self._current_template_id:
            text, ok = QInputDialog.getText(self, "템플릿 ID", "템플릿 ID를 입력하세요:")
            if ok and text.strip():
                self._current_template_id = text.strip()
            else:
                self._current_template_id = uuid.uuid4().hex
        name = self._template_name.text().strip() or self._current_template_id
        template = TemplateDef(
            id=self._current_template_id,
            name=name,
            base_image_path=str(self._current_image_path),
            dpi=self._dpi_spin.value(),
            fields=self._fields,
        )
        self._store.upsert(template)
        update_settings({
            "recent_template_id": template.id,
            "pdf_dpi": template.dpi,
            "last_open_dir": str(self._current_image_path.parent),
        })
        QMessageBox.information(self, "완료", "템플릿이 저장되었습니다.")
        self.logger.info("템플릿 저장: %s", template.id)

    def closeEvent(self, event):  # noqa: D401, ANN001
        try:
            self._view.fieldCreated.disconnect(self._handle_field_created)
        except TypeError:
            pass
        super().closeEvent(event)


def main() -> None:
    """단독 실행."""
    import sys

    app = QApplication(sys.argv)
    annotator = TemplateAnnotator()
    annotator.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
