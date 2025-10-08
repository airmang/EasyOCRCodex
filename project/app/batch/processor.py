"""일괄 처리 모듈."""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Dict, List, Optional

import cv2
import numpy as np
from pdf2image import convert_from_path

from app.common.config import PROJECT_ROOT
from app.common.logging import get_logger
from app.ocr.engine import OCREngine
from app.template.align import align_to_template
from app.template.model import FieldDef, TemplateDef

LOGGER = get_logger(__name__)

IssueCallback = Optional[Callable[[Path, str], None]]


def from_paths(
    paths: List[str],
    template: TemplateDef,
    progress_callback: Optional[Callable[[int, int, Path], None]] = None,
    issue_callback: IssueCallback = None,
) -> List[Dict[str, str]]:
    """여러 문서를 템플릿에 맞춰 처리한다."""
    template_image = _load_image(template.base_image_path)
    if template_image is None:
        raise FileNotFoundError(f"템플릿 이미지가 없습니다: {template.base_image_path}")

    engine = OCREngine()
    results: List[Dict[str, str]] = []
    total = len(paths)

    for index, path in enumerate(paths, start=1):
        file_path = Path(path)
        LOGGER.info("문서 처리 시작: %s", file_path)
        document_result: Dict[str, str] = {field.name: "" for field in template.fields}
        try:
            scan_image = _load_document_image(file_path, template.dpi)
            if scan_image is None:
                _report_issue(issue_callback, file_path, "파일을 불러오지 못했습니다.")
                LOGGER.warning("이미지 로드 실패: %s", file_path)
                continue
            aligned, _ = _attempt_alignment(template_image, scan_image)
            if aligned is None:
                message = "스캔 각도가 크거나 화질이 낮습니다. 다시 스캔해 주세요."
                _report_issue(issue_callback, file_path, message)
                LOGGER.warning("정합 실패(%s): %s", file_path, message)
                continue
            for field in template.fields:
                roi = _crop_roi(aligned, field)
                if roi is None:
                    msg = f"필드 {field.name} 영역을 추출하지 못했습니다."
                    _report_issue(issue_callback, file_path, msg)
                    LOGGER.warning("ROI 추출 실패: %s - %s", file_path, field.name)
                    continue
                value = engine.read_roi(roi, field.type)
                if not value:
                    _report_issue(issue_callback, file_path, f"필드 {field.name}에서 인식된 값이 없습니다.")
                document_result[field.name] = value
        except Exception:  # noqa: BLE001
            LOGGER.exception("문서 처리 중 오류: %s", file_path)
            _report_issue(issue_callback, file_path, "처리 중 알 수 없는 오류가 발생했습니다.")
        results.append(document_result)
        LOGGER.info("문서 처리 완료: %s", file_path)
        if progress_callback:
            progress_callback(index, total, file_path)
    return results


def _report_issue(callback: IssueCallback, path: Path, message: str) -> None:
    if callback:
        callback(path, message)


def _load_document_image(path: Path, dpi: int) -> np.ndarray | None:
    if path.suffix.lower() == ".pdf":
        pages = convert_from_path(str(path), dpi=dpi, first_page=1, last_page=1)
        if not pages:
            return None
        page = pages[0]
        image = np.array(page)
        return cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
    return _load_image(str(path))


def _load_image(path_str: str) -> np.ndarray | None:
    path = Path(path_str)
    candidates = [path]
    if not path.is_absolute():
        candidates.append((PROJECT_ROOT / path_str).resolve())
    for candidate in candidates:
        if candidate.exists():
            data = np.fromfile(str(candidate), dtype=np.uint8)
            image = cv2.imdecode(data, cv2.IMREAD_COLOR)
            if image is not None:
                return image
    return None


def _attempt_alignment(template_image: np.ndarray, scan_image: np.ndarray):
    aligned, H = align_to_template(template_image, scan_image)
    if aligned is not None:
        return aligned, H
    rotations = [
        cv2.ROTATE_90_CLOCKWISE,
        cv2.ROTATE_180,
        cv2.ROTATE_90_COUNTERCLOCKWISE,
    ]
    for rotation in rotations:
        rotated = cv2.rotate(scan_image, rotation)
        aligned, H = align_to_template(template_image, rotated)
        if aligned is not None:
            LOGGER.info("회전 후 정합 성공: %s", rotation)
            return aligned, H
    return None, None


def _crop_roi(image: np.ndarray, field: FieldDef) -> np.ndarray | None:
    h, w = image.shape[:2]
    x1 = max(field.rect.x, 0)
    y1 = max(field.rect.y, 0)
    x2 = min(field.rect.x + field.rect.width, w)
    y2 = min(field.rect.y + field.rect.height, h)
    if x2 <= x1 or y2 <= y1:
        return None
    return image[y1:y2, x1:x2]
