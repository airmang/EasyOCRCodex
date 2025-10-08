좋아요! 아래는 **Codex(코딩 에이전트)**에게 그대로 붙여 넣어 실행시키기 좋은, 단계별 프롬프트 세트입니다. 각 프롬프트는 “무엇을 만들지–어떤 제약으로–어떤 파일을 생성할지–검증 방법”까지 포함합니다. 순서대로 진행하면 **EasyOCR + OpenCV + PyQt** 기반의 윈도우 설치형 앱이 완성됩니다.

---

## 0) 공통 가드레일 (모든 단계 프롬프트 앞에 항상 포함)

```
역할: 당신은 시니어 파이썬/Qt 애플리케이션 개발자입니다.
목표: 교사용 스캔 문서를 EasyOCR로 인식하고, 템플릿(필드 ROI) 기반으로 값 추출, 엑셀로 내보내는 Windows 데스크톱 앱을 만듭니다.
언어: Python 3.10+, PyQt6, OpenCV, EasyOCR, pdf2image, pandas/openpyxl 사용.
요구: 한글 파일 경로/문자 처리 안정화. 주석은 한국어로 간결하게. PEP8.
출력: 명시한 파일들을 정확한 경로로 생성/수정하는 전체 코드. 불필요한 설명 금지.
테스트: 각 단계 끝에 “로컬 실행/검증 방법”을 Shell 명령으로 제시.
```

---

## 1) 프로젝트 스캐폴딩 생성

```
[목표]
다음 구조의 파이썬 앱 스캐폴딩을 생성하고 기본 의존성/런처를 준비하라.

[파일/폴더 구조]
project/
  app/
    __init__.py
    main.py                 # PyQt 진입점 (간단한 창)
    ui/
      __init__.py
      wizard.py             # 마법사형 UI (빈 골격)
    ocr/
      __init__.py
      engine.py             # EasyOCR 래퍼 (스텁)
    template/
      __init__.py
      model.py              # 템플릿/필드 데이터 모델
      store.py              # JSON/SQLite 저장소(우선 JSON)
      annotator.py          # 이미지 ROI 드래그 지정 도구 (스텁)
      align.py              # 템플릿-스캔 정합 (스텁)
    batch/
      __init__.py
      processor.py          # 다중 파일 일괄 처리 (스텁)
    export/
      __init__.py
      excel.py              # 엑셀 내보내기 (스텁)
    common/
      __init__.py
      logging.py            # 로거 설정
      config.py             # 경로/설정 상수
  assets/
    templates/              # 샘플 템플릿 이미지/PDF
    output/
  tests/
    test_smoke.py           # 임시 스모크
  requirements.txt
  README.md
  .gitignore

[요구/제약]
- requirements.txt에: easyocr, opencv-python, pyqt6, pdf2image, pillow, pandas, openpyxl, numpy, pydantic, python-dotenv 추가.
- README.md에 간단 설치/실행 방법 작성.
- main.py는 빈 창 + 메뉴 “파일 > 종료”만. F5 실행 가능.
- common/logging.py: 회전/정합/ocr 단계별 로그 준비.
- Windows 경로/한글 안전: pathlib 사용.

[출력]
위 모든 파일의 실제 코드.

[검증]
Shell:
  python -m venv .venv
  .venv\Scripts\pip install -r requirements.txt
  .venv\Scripts\python -m app.main
```

---

## 2) 템플릿 데이터 모델 & 저장소 구현

```
[목표]
템플릿(단일 페이지 기준)과 필드(사각형 ROI) 모델, JSON 기반 저장/로드 구현.

[상세]
- template/model.py:
  - Pydantic 모델:
    - FieldDef { id(str), name(str), rect(x,y,w,h), type(enum: TEXT|PHONE|GRADE|ADDRESS|CHECK) }
    - TemplateDef { id, name, base_image_path, dpi(int), page_size("A4"), fields[List[FieldDef]] }
- Rect 좌표는 템플릿 이미지 픽셀 기준.
- template/store.py:
  - templates.json에 저장: {templates: [TemplateDef...]}
  - CRUD: list, get, add/update, remove.
  - 경로: ./assets/templates/templates.json (없으면 생성)

[출력]
model.py, store.py 실제 코드 + 예제 템플릿 1개를 templates.json에 작성(더미 경로 허용).

[검증]
Shell:
  .venv\Scripts\python - <<'PY'
from app.template.store import TemplateStore
s=TemplateStore()
print(len(s.list()))
PY
```

---

## 3) ROI 드래그 어노테이터(단일 이미지) 구현

```
[목표]
PyQt6 기반 이미지 뷰어에서 마우스로 드래그해 직사각형 필드 생성/수정/삭제 및 필드 이름/타입 설정 UI.

[상세]
- template/annotator.py:
  - QMainWindow: 좌측은 이미지 캔버스, 우측은 필드 목록(QTableView) + “필드 추가/삭제/이름/타입 편집” 패널.
  - 마우스 드래그로 ROI 추가(고무밴드), 선택/이동/크기 조절(간단히: 생성/삭제/재생성만 지원해도 됨).
  - 메뉴: “템플릿 이미지 열기”, “저장”(TemplateStore에 반영: TemplateDef 생성).
  - 필드 타입 셀렉터: TEXT/PHONE/GRADE/ADDRESS/CHECK.
  - 좌표는 이미지 픽셀 기준, 배율 표시(줌 인/아웃).
- ui/wizard.py에 임시 버튼 “템플릿 편집기 열기” -> annotator 창 실행.

[출력]
annotator.py, wizard.py 업데이트.

[검증]
Shell:
  .venv\Scripts\python - <<'PY'
from app.template.annotator import main
main()
PY
(이미지 열기 -> ROI 추가 -> 저장까지 수동 확인)
```

---

## 4) 템플릿-스캔 정합 모듈(Homography) 구현

```
[목표]
스캔 이미지(약간 회전/이동)에 대해 템플릿 이미지와 정합하여 템플릿 좌표계로 투영 변환.

[상세]
- template/align.py:
  - 함수 align_to_template(template_image: np.ndarray, scan_image: np.ndarray) -> (aligned_scan: np.ndarray, H: np.ndarray|None)
  - 절차: 그레이스케일 -> ORB 특징점 -> BF매처 -> 좋은 매칭 선택 -> findHomography(RANSAC) -> warpPerspective.
  - 실패 시 None 반환, 로그 남김.
  - DPI/스케일 차이는 ORB 매칭으로 흡수. 템플릿과 스캔의 크기 동일한 크기로 warp.
- common/config.py에 ORB 파라미터/매칭 제한 상수.

[출력]
align.py 실제 코드 + 간단 테스트 스니펫 주석.

[검증]
나중에 batch에서 통합 테스트.
```

---

## 5) OCR 엔진 래퍼 구현(EasyOCR)

```
[목표]
필드 타입별 전처리(+ allowlist)와 EasyOCR 호출을 캡슐화.

[상세]
- ocr/engine.py:
  - 클래스 OCREngine(lang=["ko","en"]) – reader를 싱글턴/캐시.
  - read_roi(image, field_type):
     - 공통 전처리: 바이너리/미세 블러 등 가벼운 처리 옵션.
     - 타입별:
       - PHONE: allowlist="0123456789-+() " + 하이픈 정규화
       - GRADE: allowlist="0123456789학년반 " -> “3학년 2반” 같은 패턴 후처리
       - CHECK(동의 여부): 작은 체크박스는 픽셀 채움 비율로 판정(문자 OCR 대신 이진화 후 비율>threshold => “동의”/True)
       - ADDRESS/TEXT: 일반 OCR (ko 우선)
     - EasyOCR readtext(detail=0) 또는 detail=1에서 최대 신뢰 텍스트 선택.
  - 숫자/전화번호 정규식 후처리 함수 포함.

[출력]
engine.py 실제 코드.

[검증]
Shell (임시 ROI 이미지로):
  .venv\Scripts\python - <<'PY'
from app.ocr.engine import OCREngine
import cv2, numpy as np
img = np.full((80,300),255,np.uint8); cv2.putText(img,"010-1234-5678",(5,50),cv2.FONT_HERSHEY_SIMPLEX,0.8,0,2)
print(OCREngine().read_roi(img,"PHONE"))
PY
```

---

## 6) PDF/이미지 일괄 처리기 구현

```
[목표]
여러 JPG/PNG/PDF를 한 번에 불러와 템플릿 정합 -> 각 필드 ROI crop -> OCR -> 결과 누적.

[상세]
- batch/processor.py:
  - from_paths(paths: List[str], template: TemplateDef) -> List[Dict[str,str]]
  - PDF는 pdf2image로 첫 페이지만 변환(단일 페이지 폼 가정).
  - 이미지 전처리: 자동 회전 추정(optional), align.align_to_template로 투영 보정.
  - 각 field rect로 crop -> ocr.engine.read_roi -> dict[field_name]=value.
  - 실패/미매칭은 빈 문자열, 로그 경고.
  - 반환: 문서마다 dict, 총 리스트.

[출력]
processor.py 실제 코드.

[검증]
임시 이미지 2~3장으로 수동 호출 테스트 스니펫 포함.
```

---

## 7) 결과 엑셀 내보내기 구현

```
[목표]
리스트[dict]를 .xlsx 한 파일로 저장.

[상세]
- export/excel.py:
  - export_rows(rows: List[Dict[str,str]], out_path: str) -> None
  - 모든 dict 키를 합집합 컬럼으로 정렬, pandas -> to_excel(index=False)
  - out_path 디렉터리 자동 생성(없으면).

[출력]
excel.py 실제 코드.

[검증]
Shell:
  .venv\Scripts\python - <<'PY'
from app.export.excel import export_rows
export_rows([{'이름':'홍길동','학년':'3'},{'이름':'김철수','동의 여부':'예'}],'assets/output/result.xlsx')
print("OK")
PY
```

---

## 8) 마법사형 UI 구현 (완전 동작)

```
[목표]
PyQt6 마법사 UI에서 전 과정을 4단계로 실행:
1) 템플릿 선택/편집기 열기
2) 필드 목록 확인
3) 문서 파일 다중 선택 및 처리 실행
4) 결과 미리보기 및 엑셀 저장

[상세]
- ui/wizard.py:
  - QWizard 또는 QStackedWidget으로 단계 구현.
  - (1) 템플릿 로드/신규(Annotator 띄워 저장 후 자동 갱신)
  - (2) 필드 테이블/간단 미리보기
  - (3) 파일 다중 선택(QFileDialog), 처리 버튼 클릭 시 batch.processor 실행 + 진행률 바
  - (4) 결과 QTableView로 보여주고 “엑셀로 내보내기” 버튼
- main.py: 위 마법사 실행.

[출력]
wizard.py, main.py 갱신 코드 전체.

[검증]
Shell:
  .venv\Scripts\python -m app.main
(템플릿 선택→필드 확인→문서 선택→처리→엑셀 저장)
```

---

## 9) 로깅, 예외, 사용자 메시지 보완

```
[목표]
실패 케이스에 대한 사용자 친화적 알림, 로그 파일 출력.

[상세]
- common/logging.py: RotatingFileHandler, logs/app.log
- 실패 유형 메시지:
  - 템플릿/스캔 정합 실패 -> “스캔 각도가 크거나 화질이 낮습니다. 다시 스캔해 주세요.”
  - OCR 결과 없음 -> 빈칸 처리 + 경고 아이콘
- wizard.py에서 QMessageBox 일관 사용.

[출력]
logging.py, wizard.py 업데이트.

[검증]
일부러 엉뚱한 이미지로 정합 시도 → 메시지/로그 확인.
```

---

## 10) 설정 및 퍼시스턴스

```
[목표]
최근 사용 템플릿, 최근 폴더, 기본 DPI 등 설정을 .env 또는 config.json에 저장/복원.

[상세]
- common/config.py:
  - APP_DATA_DIR(%LOCALAPPDATA%/SchoolOCR)
  - paths: templates.json, logs, output 기본 폴더
  - settings.json: {recent_template_id, last_open_dir, pdf_dpi}
- 처음 실행 시 폴더/파일 자동 생성.

[출력]
config.py, 관련 경로 사용하는 코드 전체 반영.

[검증]
앱 종료/재실행 후 상태 유지 확인.
```

---

## 11) 간단 스모크 테스트

```
[목표]
템플릿 로드 → (정합 스킵) ROI OCR → 엑셀 저장까지 최소 경로 자동화 테스트.

[상세]
- tests/test_smoke.py:
  - 임의 흑백 이미지 생성, ROI에 “홍길동” 텍스트 렌더 → OCR → 엑셀 저장.

[출력]
test_smoke.py 갱신.

[검증]
Shell:
  .venv\Scripts\python -m pytest -q
```

---

## 12) PyInstaller 빌드 스크립트

```
[목표]
단일 폴더 배포용 PyInstaller 구성.

[상세]
- 루트에 build.spec 또는 build.py 생성:
  - --noconsole, icon(optional), datas: assets 폴더 포함
  - hiddenimports: easyocr 관련
- README에 빌드 방법 문서화.

[출력]
build.spec 또는 build.py + README 업데이트.

[검증]
Shell:
  .venv\Scripts\pip install pyinstaller
  .venv\Scripts\pyinstaller build.spec
  dist\project\project.exe 실행
```

---

## 13) Inno Setup 설치 프로그램 스크립트

```
[목표]
Windows Installer(.exe) 생성 스크립트 작성.

[상세]
- /installer/setup.iss:
  - AppName=School OCR
  - AppVersion=0.1.0
  - DefaultDirName={localappdata}\SchoolOCR
  - Files: dist\project\*.* 포함
  - Icons: 시작 메뉴/바탕화면
- README에 Inno Setup 설치법/빌드법 추가.

[출력]
installer/setup.iss + README 업데이트.

[검증]
Inno Setup에서 setup.iss 빌드 → 설치 → 실행.
```

---

## 14) 샘플 템플릿/가이드 추가

```
[목표]
사용자(교사)를 위한 1페이지 가이드와 샘플 템플릿/샘플 결과 제공.

[상세]
- assets/templates/sample_a4_form.png (간단 양식 이미지 생성: 이름/학년/연락처/동의)
- assets/templates/templates.json에 해당 템플릿 예시 추가
- README에 “3분 사용 가이드” 섹션:
  1) 템플릿 편집기로 필드 지정
  2) 스캔본 일괄 처리
  3) 엑셀 저장

[출력]
샘플 이미지 생성 코드(필요 시), README 보강.

[검증]
마법사로 샘플 처리→result.xlsx 생성.
```

---

## 15) 품질 체크리스트(마지막 점검 프롬프트)

```
[목표]
릴리즈 전 점검 항목 자동/수동 체크.

[체크리스트]
- [ ] 한글 경로/파일명에서 문제 없는가
- [ ] PDF/이미지 혼합 업로드에서 정상 처리되는가
- [ ] 정합 실패 시 사용자 안내/로그 충분한가
- [ ] 전화번호/학년 후처리 규칙 정상 동작
- [ ] CHECK(동의) 필드 픽셀 비율 판정 정확도(샘플 5장 테스트)
- [ ] 엑셀 헤더는 템플릿 필드명과 일치하는가
- [ ] PyInstaller 결과에서 첫 실행 속도/모델 캐시 문제 없는가
- [ ] Inno Setup 설치/제거가 문제 없는가
- [ ] README ‘3분 가이드’로 비전공자 테스트 통과?

[출력]
체크리스트 이슈 있으면 수정 커밋 내용과 패치.
```

---

필요하면 위 프롬프트를 더 쪼개거나 합칠 수 있어요. 우선 **0 → 1 단계부터 순서대로** Codex에 붙여넣고 진행하세요. 중간에 막히면 해당 단계의 프롬프트를 약간 구체화해 다시 실행하면 됩니다.
