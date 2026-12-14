# Vision AI 시각화 예제

[브라우저에서 보기](index.html) · [검수 화면](preview.jpg) · [계산과 그림](figures.js) · [예제 스타일](figures.css)

저장소 루트에서 `python -m http.server 8000`을 실행한 뒤 `http://localhost:8000/examples/vision-visualizations/`을 엽니다. HTML은 그림과 상태의 구조를, JavaScript는 예시 데이터와 계산을 담당합니다. 복사할 때 공통 CSS와 로컬 폰트의 상대 경로를 유지합니다.

| 예제 | 재사용할 때 | 검증할 값 |
| --- | --- | --- |
| 커널 이동 | #4 Step-by-Step 패턴에 여러 출력 위치의 입력·곱·합을 연결할 때 | 출력 (1, 1)은 −6, (3, 1)은 −1. Stride 1, padding 0, bias 0과 뒤집지 않은 커널을 사용합니다. |
| 임계값별 평가 | #5 Interactive와 #7 Experiment 패턴에서 같은 대상의 판정 기준을 비교할 때 | 가상 검사 6건에서 점수와 기준이 0.50으로 같으면 이상으로 셉니다. 기준 0.50의 정밀도는 50.0%, 재현율은 66.7%입니다. 예측 양성이 0건인 기준 1.00의 정밀도는 정의되지 않습니다. |
| PatchCore | 특징 공간에서 정상 특징과 가장 가까운 검사 패치까지의 거리를 설명할 때 | 정상 메모리 6점과 검사 패치 2점으로 만든 2D 가상 예제입니다. 두 패치의 최단 거리는 1.00과 5.00이며, 예제 이미지 점수는 그 최댓값입니다. |

PatchCore 도식은 Diagram Design의 산점도 지침을 적용해 두 축에 같은 척도를 사용하고, 선택한 패치의 거리만 강조합니다. 실제 PatchCore는 정상 이미지에서 지역 특징을 추출한 뒤 대표 특징을 선별해 메모리를 만들고, 이미지 점수에 재가중을 적용합니다. 예제 좌표는 관련 원리를 설명하는 합성 데이터입니다. [Roth et al., CVPR 2022, §3.2–3.3](https://openaccess.thecvf.com/content/CVPR2022/html/Roth_Towards_Total_Recall_in_Industrial_Anomaly_Detection_CVPR_2022_paper.html)

브라우저에서는 키보드로 출력 칸을 선택하고, 기준과 패치 선택을 바꾼 뒤 상태 텍스트가 그림과 함께 바뀌는지 확인합니다. 계산 사례와 함께 1600×950, 1440×810, 1366×768, 1280×720에서 텍스트·축·조작부를 검수합니다.
