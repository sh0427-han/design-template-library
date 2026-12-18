# 검증

저장소 루트에서 다음 명령을 실행합니다.

- `python scripts/build_lecture_scene.py --check`: 공통 원본 SHA·두 PNG의 모든 픽셀·좌표 대응·생성된 두 화면과 스타터 작성자 동기화.
- `python scripts/check_lecture_scene.py`: 두 페이지의 네 PC 크기와 390px 화면, 동일 ROI의 중간·끝 프레임, 키보드 재생, 모션 축소, JavaScript 없는 결과, 푸터 위치·오버플로.
- `python scripts/validate_references.py --update-previews --evidence-dir /tmp/reference-review --report /tmp/reference-review/report.json`: 변경 대상이 아닌 기존 8종 레퍼런스의 회귀 검사.

검사 결과: 두 보기의 4개 PC 크기·390px 화면, 키보드 재생/즉시 끝내기, 모션 축소, 무자바스크립트, 로컬 HTML 직접 열기를 통과했습니다. 기존 8종 48개 화면과 강의/보고용 스타터 48개 레이아웃도 통과했습니다. [두 실제 화면](preview.webp).

검사 대상은 데스크톱 Chromium과 좁은 브라우저 뷰포트입니다. 별도 폴더에 복사해 변경한 작성자가 다시 생성해도 유지되는지와 기본 스타터만 바뀌는지도 검사합니다. 실제 휴대폰·프로젝터 실측은 아닙니다.
