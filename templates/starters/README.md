# 보고·강의용 HTML 시작 예제

이미지 검사 임계값이라는 같은 주제를 두 가지 순서로 구성했습니다. 편집 가능한 HTML 한 벌을 Scroll과 Slide에서 열 수 있습니다.

| 용도 | 구성 | 보기 | 브라우저 미리보기 |
| --- | --- | --- | --- |
| 기술 보고 | 결론 → 비교 근거 → 후속 조치 | [Scroll](report/scroll.html) · [Slide](report/slides.html) | [Scroll JPG](report/previews/scroll.jpg) · [Slide JPG](report/previews/slides.jpg) |
| 기술 강의 | 개념 → 풀이 → 실습 | [Scroll](lecture/scroll.html) · [Slide](lecture/slides.html) | [Scroll JPG](lecture/previews/scroll.jpg) · [Slide JPG](lecture/previews/slides.jpg) |

[설계와 패턴 출처](DESIGN.md) · [검증 결과](VALIDATION.md) · [8종 패턴 카탈로그](../../TEMPLATE_CATALOG.md)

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

시작 예제의 브라우저 검사는 저장소 루트에서 실행합니다.

```bash
python -m pip install playwright
python -m playwright install chromium
python scripts/verify_starters.py
```

기준 미리보기를 다시 만들 때는 검사 명령에 `--update-previews`를 붙입니다.
