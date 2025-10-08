"""엑셀 내보내기."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterable, List

import pandas as pd

from app.common.logging import get_logger

LOGGER = get_logger(__name__)


def export_rows(rows: List[Dict[str, str]], out_path: str) -> None:
    """딕셔너리 목록을 엑셀로 저장."""
    if not rows:
        LOGGER.warning("내보낼 데이터가 없습니다.")
        rows = []
    columns = _collect_columns(rows)
    dataset = [{column: row.get(column, "") for column in columns} for row in rows]
    df = pd.DataFrame(dataset, columns=columns)
    output_path = Path(out_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_excel(output_path, index=False)
    LOGGER.info("엑셀 저장 완료: %s", output_path)


def _collect_columns(rows: Iterable[Dict[str, str]]) -> List[str]:
    columns: List[str] = []
    for row in rows:
        for key in row.keys():
            if key not in columns:
                columns.append(key)
    return columns
