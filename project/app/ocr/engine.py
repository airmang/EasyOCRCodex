"""EasyOCR 엔진 래퍼."""
from __future__ import annotations

import functools
import re
from typing import Iterable, Tuple

import cv2
import numpy as np

from app.common.logging import get_logger
from app.template.model import FieldType

try:  # pragma: no cover - 런타임 환경에 따라 달라짐
    import easyocr
except ImportError:  # pragma: no cover
    easyocr = None

LOGGER = get_logger(__name__)
PHONE_ALLOWLIST = "0123456789-+() "
GRADE_ALLOWLIST = "0123456789학년반 "
CHECK_FILL_THRESHOLD = 0.35


@functools.lru_cache(maxsize=4)
def _get_reader(lang_tuple: Tuple[str, ...], use_gpu: bool) -> "easyocr.Reader":
    if easyocr is None:
        raise RuntimeError("easyocr 패키지가 설치되어 있지 않습니다.")
    LOGGER.debug("EasyOCR Reader 초기화: %s, gpu=%s", lang_tuple, use_gpu)
    return easyocr.Reader(list(lang_tuple), gpu=use_gpu)


class OCREngine:
    """EasyOCR 기반 필드 인식."""

    def __init__(self, languages: Iterable[str] | None = None, gpu: bool = False) -> None:
        self.languages = tuple(languages or ("ko", "en"))
        self.gpu = gpu
        self.reader = _get_reader(self.languages, self.gpu)
        self.logger = get_logger(__name__)

    def read_roi(self, image: np.ndarray, field_type: FieldType | str) -> str:
        """ROI에서 텍스트를 추출한다."""
        if image is None:
            return ""
        if isinstance(field_type, str):
            field_type = FieldType(field_type)

        if field_type == FieldType.CHECK:
            return self._read_checkbox(image)

        processed = self._preprocess(image, field_type)
        allowlist = self._allowlist_for(field_type)
        result = self.reader.readtext(processed, allowlist=allowlist, detail=1, paragraph=False)
        if not result:
            self.logger.debug("OCR 결과 없음 (%s)", field_type)
            return ""
        best = max(result, key=lambda item: item[2])
        text = best[1].strip()
        if not text:
            return ""
        return self._postprocess(text, field_type)

    def _preprocess(self, image: np.ndarray, field_type: FieldType) -> np.ndarray:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image.copy()
        if field_type in {FieldType.PHONE, FieldType.GRADE}:
            blurred = cv2.GaussianBlur(gray, (3, 3), 0)
            _, binary = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            return binary
        if field_type in {FieldType.ADDRESS, FieldType.TEXT}:
            denoised = cv2.fastNlMeansDenoising(gray, h=10)
            return denoised
        return gray

    def _allowlist_for(self, field_type: FieldType) -> str | None:
        if field_type == FieldType.PHONE:
            return PHONE_ALLOWLIST
        if field_type == FieldType.GRADE:
            return GRADE_ALLOWLIST
        return None

    def _postprocess(self, text: str, field_type: FieldType) -> str:
        if field_type == FieldType.PHONE:
            digits = re.sub(r"[^0-9]", "", text)
            if len(digits) == 11:
                return f"{digits[:3]}-{digits[3:7]}-{digits[7:]}"
            if len(digits) == 10:
                return f"{digits[:3]}-{digits[3:6]}-{digits[6:]}"
            cleaned = re.sub(r"[^0-9+() -]", "", text)
            return cleaned.strip()
        if field_type == FieldType.GRADE:
            match = re.search(r"(\d)\s*학?년\s*(\d)\s*반", text)
            if match:
                return f"{match.group(1)}학년 {match.group(2)}반"
            digits = re.findall(r"\d", text)
            if len(digits) >= 2:
                return f"{digits[0]}학년 {digits[1]}반"
        if field_type == FieldType.ADDRESS:
            return re.sub(r"\s+", " ", text)
        return text

    def _read_checkbox(self, image: np.ndarray) -> str:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
        blur = cv2.GaussianBlur(gray, (3, 3), 0)
        _, binary = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        fill_ratio = float(np.count_nonzero(binary)) / float(binary.size)
        self.logger.debug("체크 필드 픽셀 비율: %.2f", fill_ratio)
        return "동의" if fill_ratio >= CHECK_FILL_THRESHOLD else ""
