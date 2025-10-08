# School OCR

교사용 스캔 문서를 EasyOCR와 OpenCV로 인식해 엑셀로 내보내는 Windows 데스크톱 앱입니다.

## 주요 기능
- 템플릿 이미지에 ROI(필드) 지정 및 저장
- 템플릿-스캔본 정합(ORB + RANSAC)
- EasyOCR 기반 필드별 텍스트/전화번호/체크박스 인식
- 여러 이미지/PDF 일괄 처리 및 진행률 표시
- 엑셀(xlsx) 파일로 결과 내보내기
- 최근 템플릿/폴더/DPI 자동 기억

## 설치
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## 실행
```powershell
.venv\Scripts\python -m app.main
```

## 3분 사용 가이드
1. **템플릿 필드 지정**: 메뉴에서 `템플릿 편집기 열기`를 눌러 샘플 양식(`assets/templates/sample_a4_form.png`)을 열고 ROI를 지정하거나 새 템플릿을 생성합니다.
2. **스캔본 일괄 처리**: 마법사 3단계에서 PDF/이미지 파일을 선택하고 `처리 시작`을 누르면 정합 및 OCR이 진행됩니다.
3. **엑셀 저장**: 마법사 4단계에서 결과를 확인한 뒤 `엑셀로 내보내기` 버튼으로 `result.xlsx`를 생성합니다.

## 설정 및 데이터 경로
- 사용자 데이터: `%LOCALAPPDATA%\SchoolOCR` (없을 경우 `~/.SchoolOCR`)
- 템플릿 저장소: `%LOCALAPPDATA%\SchoolOCR\templates\templates.json`
- 로그 파일: `%LOCALAPPDATA%\SchoolOCR\logs\app.log`
- 설정 파일: `%LOCALAPPDATA%\SchoolOCR\settings.json`

## PyInstaller 빌드
```powershell
.venv\Scripts\activate
pip install pyinstaller
pyinstaller build.spec
```
빌드 결과는 `dist/SchoolOCR` 폴더에 생성됩니다.

## Inno Setup 패키징
1. PyInstaller로 `dist/SchoolOCR` 폴더를 생성합니다.
2. Inno Setup을 설치 후 `installer/setup.iss`를 열어 컴파일합니다.
3. 생성된 설치 프로그램으로 배포합니다.

## 개발 노트
- PyQt6 기반 GUI, EasyOCR/Opencv/pdf2image/pandas 활용
- 로그는 `logs/app.log`에 순환 저장되며 UI에서 오류 요약 메시지를 제공합니다.
- 설정은 자동으로 생성되며 최근 템플릿/폴더/DPI 값을 유지합니다.

## 품질 체크리스트
- [ ] 한글 경로/파일명에서 문제 없는가
- [ ] PDF/이미지 혼합 업로드에서 정상 처리되는가
- [ ] 정합 실패 시 사용자 안내/로그 충분한가
- [ ] 전화번호/학년 후처리 규칙 정상 동작
- [ ] CHECK(동의) 필드 판정 정확도(샘플 5장)
- [ ] 엑셀 헤더는 템플릿 필드명과 일치하는가
- [ ] PyInstaller 결과에서 첫 실행 속도/모델 캐시 문제 없는가
- [ ] Inno Setup 설치/제거가 문제 없는가
- [ ] README ‘3분 가이드’로 비전공자 테스트 통과?
