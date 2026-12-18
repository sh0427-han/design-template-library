# 보고·강의용 HTML 시작 예제

이미지 검사 임계값이라는 같은 주제를 두 가지 순서로 구성했습니다. 편집 가능한 HTML 한 벌을 Scroll과 Slide에서 열 수 있습니다.

| 용도 | 구성 | 보기 | 브라우저 미리보기 |
| --- | --- | --- | --- |
| 기술 보고 | 결론 → 비교 근거 → 후속 조치 | [Scroll](report/scroll.html) · [Slide](report/slides.html) | [Scroll JPG](report/previews/scroll.jpg) · [Slide JPG](report/previews/slides.jpg) |
| 기술 강의 | 개념 → 풀이 → 실습 | [Scroll](lecture/scroll.html) · [Slide](lecture/slides.html) | [Scroll JPG](lecture/previews/scroll.jpg) · [Slide JPG](lecture/previews/slides.jpg) |

[설계와 패턴 출처](DESIGN.md) · [검증 결과](VALIDATION.md) · [8종 패턴 카탈로그](../../TEMPLATE_CATALOG.md)

첨부 강의의 제작과 수정은 [서식·검증을 포함한 작업 가이드](../../docs/REFERENCE_REUSE_WORKFLOW.md#첨부-강의를-새로-만들거나-수정할-때)를 기준으로 진행합니다.

## 열기

저장소 루트에서 다음 명령을 실행합니다.

```bash
python -m http.server 8000
```

브라우저에서 `http://localhost:8000/templates/starters/report/scroll.html` 또는 `http://localhost:8000/templates/starters/lecture/scroll.html`을 엽니다. 상단 메뉴에서 보기를 바꿉니다. Slide에서는 이전·다음 버튼, 좌우 방향키, Home과 End로 이동합니다.

## 복사해서 새 자료 만들기

1. `templates/starters/report/` 또는 `templates/starters/lecture/` 폴더를 같은 `templates/starters/` 아래 새 이름으로 복사합니다. 같은 깊이에 두면 공통 CSS와 뷰어 경로를 그대로 쓸 수 있습니다.
2. 각 페이지 HTML의 제목·설명·도식과 두 진입점의 자료 이름을 바꿉니다. 보고용 집계와 허용 기준은 [보고 데이터](report/data.js)에서, 강의용 점수·실제 상태·임계값은 [강의 데이터](lecture/data.js)에서 수정합니다. 지표나 풀이와 직접 관련된 설명도 새 데이터에 맞춥니다.
3. `deck.js`의 `pages` 배열에서 페이지를 추가하거나 순서를 바꿉니다. `id`는 소문자 영문·숫자와 하이픈으로 만든 고유한 값입니다. `name`은 목차·진행 표시용 이름, `title`은 페이지 설명, `file`은 자료 폴더 기준의 HTML 경로입니다. 공유 링크에는 `#ref-페이지ID`가 붙습니다.
4. 두 보기에서 각각 열어 내용, 화면, 페이지 이동을 확인합니다. [공통 검토 가이드](../../docs/REFERENCE_REVIEW_GUIDE.md)에 PC 화면과 검사 절차가 있습니다.

## 화면 크기와 사용자 조작에 대응하는 페이지 만들기

### 16:9 페이지와 화면 크기

- Scroll과 Slide는 같은 **1440×810** HTML 페이지를 표시합니다. 브라우저가 작아지면 뷰어가 페이지 전체를 비례 축소합니다. 페이지 내부의 `@media`는 1440px 캔버스 폭을 기준으로 평가됩니다. 좁은 화면에서 카드가 세로로 재배치되어야 한다면, 같은 콘텐츠와 계산을 공유하는 유동형 Scroll 레이아웃을 별도로 설계합니다. [두 보기의 배율과 상태](../dual-mode-learning/MODES.md)
- Slidev처럼 페이지 목록과 반복 레이아웃을 분리합니다. `deck.js`에서 장 순서를 정하고, 공통 카드·표·흐름도는 `starter.css`의 클래스를 재사용합니다. 페이지마다 핵심 메시지를 하나로 잡고, 긴 표나 해설은 장을 나눕니다. [공통 CSS](starter.css) · [Slidev 레이아웃](https://sli.dev/guide/layout) · [Slidev 캔버스 크기](https://sli.dev/features/canvas-size)
- 브라우저 네 크기(1600×950, 1440×810, 1366×768, 1280×720)에서 두 보기를 열어 제목·표·그림·푸터가 화면에 들어오는지 확인합니다. 해설이나 추가 정보는 펼친 상태로도 확인합니다. [PC 검토 기준](../../docs/REFERENCE_REVIEW_GUIDE.md)

### 클릭으로 설명을 열거나 입력으로 결과 바꾸기

- 핵심 내용은 처음 열었을 때 보이게 두고, 풀이·해설처럼 선택해서 읽을 부분은 `<details>`와 `<summary>`로 구성합니다. 발표자가 단계별로 설명해야 할 만큼 분량이 늘어나면 단계를 여러 장으로 나누고 `deck.js`에 순서를 기록합니다. [강의 실습 HTML](lecture/practice.html) · [Slidev 클릭 공개](https://sli.dev/guide/animations#click-animation)
- 입력에 따라 표·수치가 바뀌는 경우, 예제처럼 페이지 안의 HTML 조작부와 공통 JavaScript 계산을 연결합니다. 입력의 기본값과 경계값을 정하고, 두 보기에서 동일한 입력이 같은 결과를 내는지 확인합니다. [조작 가능한 임계값 예제](../html/interactive.html) · [계산과 입력 이벤트](../html/interactive-reference.js)
- Tab으로 조작부에 도달하는지, 키보드와 포인터에서 조작되는지 확인합니다. 현재 페이지는 `#ref-페이지ID`로 복원됩니다. 개별 조작 상태도 공유해야 하는 자료라면 URL에 저장할 값과 기본값을 먼저 정합니다. 기존 임계값 예제는 `threshold` 쿼리를 사용합니다. [URL과 키보드 계약](../dual-mode-learning/MODES.md)

## 검증 명령

시작 예제의 브라우저 검사는 저장소 루트에서 실행합니다.

```bash
python -m pip install playwright
python -m playwright install chromium
python scripts/verify_starters.py
```

기준 미리보기를 다시 만들 때는 검사 명령에 `--update-previews`를 붙입니다.

새 강의와 보고서 오른쪽 아래에 [기본 작성자](../author.json)를 표시합니다. 값을 바꾼 뒤 저장소 루트에서 `python scripts/build_lecture_scene.py`를 실행하세요. 기존 자료의 출처와 작성자를 이 값으로 대체하지 않습니다.

템플릿을 새 폴더에 복사한 뒤에는 각 푸터의 작성자를 직접 교체해도 됩니다. 저장소 생성기는 기본 강의·보고 스타터 6장만 갱신하며 복사본의 개인 서명은 수정하지 않습니다.
