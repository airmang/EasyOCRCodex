"""기본 스모크 테스트."""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import importlib.util
import pytest

if importlib.util.find_spec("cv2") is None:
    pytest.skip("cv2 not available", allow_module_level=True)

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.batch.processor import from_paths  # noqa: E402
from app.export.excel import export_rows  # noqa: E402
from app.ocr.engine import OCREngine  # noqa: E402
from app.template.model import FieldDef, FieldType, Rect, TemplateDef  # noqa: E402
from app.template.store import TemplateStore  # noqa: E402


def test_smoke(tmp_path, monkeypatch) -> None:
    """최소 파이프라인 검사."""
    template_path = tmp_path / "template.png"
    scan_path = tmp_path / "scan.png"
    img = Image.new("RGB", (400, 200), "white")
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 48)
    except OSError:
        font = ImageFont.load_default()
    draw.text((40, 70), "홍길동", fill="black", font=font)
    img.save(template_path)
    img.save(scan_path)

    template = TemplateDef(
        id="test_template",
        name="테스트 템플릿",
        base_image_path=str(template_path),
        dpi=300,
        fields=[
            FieldDef(
                id="name",
                name="이름",
                rect=Rect(x=30, y=60, width=220, height=90),
                type=FieldType.TEXT,
            )
        ],
    )
    store = TemplateStore(store_path=tmp_path / "templates.json")
    store.upsert(template)

    monkeypatch.setattr("app.batch.processor.align_to_template", lambda tmpl, scan: (scan, None))
    monkeypatch.setattr(OCREngine, "read_roi", lambda self, image, field_type: "홍길동")

    results = from_paths([str(scan_path)], template)
    assert results and results[0]["이름"] == "홍길동"

    out_file = tmp_path / "result.xlsx"
    export_rows(results, str(out_file))
    assert out_file.exists()
