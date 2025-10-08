"""템플릿-스캔 정합 모듈."""
from __future__ import annotations

from typing import Tuple

import cv2
import numpy as np

from app.common.config import (
    HOMOGRAPHY_RANSAC_REPROJ_THRESHOLD,
    MATCH_RATIO_THRESHOLD,
    MIN_MATCH_COUNT,
    ORB_FEATURES,
    ORB_LEVELS,
    ORB_SCALE_FACTOR,
)
from app.common.logging import get_logger

LOGGER = get_logger(__name__)


def align_to_template(
    template_image: np.ndarray, scan_image: np.ndarray
) -> Tuple[np.ndarray | None, np.ndarray | None]:
    """스캔 이미지를 템플릿 좌표계로 정합한다."""
    if template_image is None or scan_image is None:
        LOGGER.error("이미지 입력이 유효하지 않습니다.")
        return None, None

    template_gray = cv2.cvtColor(template_image, cv2.COLOR_BGR2GRAY) if template_image.ndim == 3 else template_image
    scan_gray = cv2.cvtColor(scan_image, cv2.COLOR_BGR2GRAY) if scan_image.ndim == 3 else scan_image

    orb = cv2.ORB_create(nfeatures=ORB_FEATURES, scaleFactor=ORB_SCALE_FACTOR, nlevels=ORB_LEVELS)
    kp_template, des_template = orb.detectAndCompute(template_gray, None)
    kp_scan, des_scan = orb.detectAndCompute(scan_gray, None)

    if des_template is None or des_scan is None:
        LOGGER.warning("특징점 추출 실패")
        return None, None

    matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)
    matches = matcher.knnMatch(des_template, des_scan, k=2)

    good_matches = []
    for m, n in matches:
        if m.distance < MATCH_RATIO_THRESHOLD * n.distance:
            good_matches.append(m)

    if len(good_matches) < MIN_MATCH_COUNT:
        LOGGER.warning("정합에 필요한 최소 매칭 수 부족: %s", len(good_matches))
        return None, None

    template_pts = np.float32([kp_template[m.queryIdx].pt for m in good_matches]).reshape(-1, 1, 2)
    scan_pts = np.float32([kp_scan[m.trainIdx].pt for m in good_matches]).reshape(-1, 1, 2)

    H, mask = cv2.findHomography(scan_pts, template_pts, cv2.RANSAC, HOMOGRAPHY_RANSAC_REPROJ_THRESHOLD)
    if H is None or mask is None:
        LOGGER.warning("호모그래피 계산 실패")
        return None, None

    height, width = template_image.shape[:2]
    aligned = cv2.warpPerspective(scan_image, H, (width, height))
    LOGGER.debug("정합 성공: 유효 매칭 %d개", int(mask.sum()))
    return aligned, H


# 간단 테스트 예시
# if __name__ == "__main__":
#     import numpy as np
#     t = cv2.imread("template.png")
#     s = cv2.imread("scan.png")
#     aligned, H = align_to_template(t, s)
#     if aligned is not None:
#         cv2.imwrite("aligned.png", aligned)
