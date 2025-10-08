"""템플릿 데이터 모델."""
from __future__ import annotations

from enum import Enum
from typing import List

from pydantic import BaseModel, ConfigDict, Field


class FieldType(str, Enum):
    """필드 유형."""

    TEXT = "TEXT"
    PHONE = "PHONE"
    GRADE = "GRADE"
    ADDRESS = "ADDRESS"
    CHECK = "CHECK"


class Rect(BaseModel):
    """사각형 ROI."""

    model_config = ConfigDict(validate_assignment=True)

    x: int = Field(..., ge=0)
    y: int = Field(..., ge=0)
    width: int = Field(..., gt=0)
    height: int = Field(..., gt=0)


class FieldDef(BaseModel):
    """필드 정의."""

    model_config = ConfigDict(validate_assignment=True)

    id: str
    name: str
    rect: Rect
    type: FieldType = FieldType.TEXT


class TemplateDef(BaseModel):
    """템플릿 정의."""

    model_config = ConfigDict(validate_assignment=True)

    id: str
    name: str
    base_image_path: str
    dpi: int = Field(300, gt=0)
    page_size: str = "A4"
    fields: List[FieldDef] = Field(default_factory=list)
