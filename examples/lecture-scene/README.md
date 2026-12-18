# 같은 장면으로 설명하는 해상도

[공부 노트](scroll.html) · [강의 슬라이드](slides.html)

사과 꼭지를 같은 크기로 확대했는데 왜 한쪽 윤곽만 거칠까요? 한 사진의 같은 자리를 유지하면서 **해상도 한 가지**만 바꿉니다. 결과는 처음부터 보이고, ‘확대 과정 보기’는 그 결과가 어디서 왔는지 확인하는 선택 사항입니다.

- **새 자료 만들기:** [장면 제작법](../../docs/LECTURE_SCENE_RECIPE.md). 디자인·레이아웃·측정 조건은 [설계 노트](DESIGN.md), 확인한 범위는 [검증 기록](VALIDATION.md).
- **수정 위치:** 데이터·좌표는 [fixture.json](fixture.json), 두 화면의 글과 마크업은 [scene.html.in](scene.html.in), 스타일과 움직임은 [scene.css](scene.css)와 [scene.js](scene.js). HTML 출력물을 따로 고치지 않습니다.
- **만들기:** 저장소 루트에서 `python scripts/build_lecture_scene.py` (Python 3, Pillow). `--check`로 산출물과 수치를 대조합니다. 로컬 글꼴을 포함한 저장소 루트에서 `python -m http.server 8000`으로 열거나 생성된 HTML을 직접 엽니다.
- **작성자 변경:** [작성자 기본 설정](../../templates/author.json)의 `author` 하나를 수정하고 다시 생성합니다. 강의·공부 모드와 명시적으로 기본값을 사용하는 강의/보고용 스타터에 반영됩니다. 새 자료로 복사할 때 프로젝트 작성자로 변경할 수 있습니다. 원본 이미지·외부 저작물 표시는 별도로 유지합니다.
