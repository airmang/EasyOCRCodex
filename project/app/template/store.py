"""템플릿 JSON 저장소."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

from shutil import copyfile

from app.common.config import SAMPLE_TEMPLATE_PATH, TEMPLATE_STORE_PATH
from app.common.logging import get_logger
from app.template.model import TemplateDef


def _model_dump(instance: TemplateDef) -> Dict:
    try:
        return instance.model_dump()
    except AttributeError:  # Pydantic v1 호환
        return instance.dict()


def _model_load(data: Dict) -> TemplateDef:
    try:
        return TemplateDef.model_validate(data)
    except AttributeError:  # Pydantic v1 호환
        return TemplateDef.parse_obj(data)


class TemplateStore:
    """템플릿 정의 CRUD."""

    def __init__(self, store_path: Path | None = None) -> None:
        self.logger = get_logger(__name__)
        self.path = store_path or TEMPLATE_STORE_PATH
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            if SAMPLE_TEMPLATE_PATH.exists():
                copyfile(SAMPLE_TEMPLATE_PATH, self.path)
            else:
                self.logger.debug("템플릿 저장소 생성: %s", self.path)
                self._write({"templates": []})

    def list(self) -> List[TemplateDef]:
        raw = self._read()
        return [_model_load(item) for item in raw.get("templates", [])]

    def get(self, template_id: str) -> TemplateDef | None:
        for template in self.list():
            if template.id == template_id:
                return template
        return None

    def upsert(self, template: TemplateDef) -> None:
        data = self._read()
        templates = data.get("templates", [])
        payload = _model_dump(template)
        for index, item in enumerate(templates):
            if item.get("id") == template.id:
                templates[index] = payload
                break
        else:
            templates.append(payload)
        data["templates"] = templates
        self._write(data)
        self.logger.debug("템플릿 저장: %s", template.id)

    def remove(self, template_id: str) -> None:
        data = self._read()
        templates = [item for item in data.get("templates", []) if item.get("id") != template_id]
        data["templates"] = templates
        self._write(data)
        self.logger.debug("템플릿 삭제: %s", template_id)

    def _read(self) -> Dict:
        try:
            with self.path.open("r", encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            self.logger.warning("템플릿 저장소 파일이 없어 새로 생성합니다.")
            self._write({"templates": []})
            return {"templates": []}

    def _write(self, data: Dict) -> None:
        with self.path.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
