const byId = id => document.getElementById(id);
const signed = value => String(value).replace('-', '−');
const input = [[1, 2, 3, 1, 0], [4, 5, 6, 2, 1], [7, 8, 9, 3, 1], [2, 1, 0, 4, 2], [1, 3, 2, 1, 0]];
const kernel = [[1, 0, -1], [1, 0, -1], [1, 0, -1]];
const productsAt = (row, column) => kernel.map((line, y) => line.map((value, x) => value * input[row + y][column + x]));
const sum = rows => rows.flat().reduce((total, value) => total + value, 0);

function matrix(id, rows, render) {
  const body = byId(id).tBodies[0];
  body.replaceChildren();
  rows.forEach((line, row) => line.forEach((value, column) => {
    const cell = (column === 0 ? body.insertRow() : body.rows[row]).insertCell();
    cell.textContent = signed(value);
    render?.(cell, value, row, column);
  }));
}

function selectOutput(row, column) {
  matrix('conv-input', input, (cell, _, y, x) => {
    cell.classList.toggle('window', y >= row && y < row + 3 && x >= column && x < column + 3);
  });
  const products = productsAt(row, column);
  matrix('conv-products', products);
  byId('conv-output').querySelectorAll('button').forEach((button, index) => {
    button.setAttribute('aria-pressed', String(index === row * 3 + column));
  });
  byId('conv-result').value = `출력 (${row + 1}, ${column + 1}) = ${signed(sum(products))} · 입력 ${row + 1}–${row + 3}행, ${column + 1}–${column + 3}열`;
}

matrix('conv-kernel', kernel);
matrix('conv-output', input.slice(0, 3).map((line, row) =>
  line.slice(0, 3).map((_, column) => sum(productsAt(row, column)))), (cell, value, row, column) => {
  const button = document.createElement('button');
  button.type = 'button';
  button.textContent = signed(value);
  button.setAttribute('aria-label', `출력 ${row + 1}행 ${column + 1}열, ${signed(value)}`);
  button.addEventListener('click', () => selectOutput(row, column));
  cell.replaceChildren(button);
});
selectOutput(0, 0);

const samples = [[0.15, false], [0.32, true], [0.5, true], [0.67, false], [0.82, true], [0.94, false]];
const actualPositives = samples.filter(([, positive]) => positive).length;
const formatPercent = value => value === null ? '정의 불가' : `${(100 * value).toFixed(1)}%`;
const thresholdInput = byId('threshold');

function plotMetrics() {
  const selected = Number(thresholdInput.value);
  const points = Array.from(thresholdInput.options, option => Number(option.value)).map(threshold => {
    const predictions = samples.filter(([score]) => score >= threshold);
    const tp = predictions.filter(([, positive]) => positive).length;
    return { threshold, precision: predictions.length ? tp / predictions.length : null, recall: actualPositives ? tp / actualPositives : null };
  });
  const x = value => 56 + 454 * value;
  const y = value => 176 - 140 * value;
  const ticks = [0, 0.25, 0.5, 0.75, 1];
  byId('metric-plot').innerHTML = `
    <rect class="selected-threshold" x="${x(selected) - 13}" y="30" width="26" height="147"/>
    ${ticks.map(value => `<line class="gridline" x1="56" x2="525" y1="${y(value)}" y2="${y(value)}"/>
      <text class="axis-label" x="46" y="${y(value) + 5}" text-anchor="end">${100 * value}%</text>`).join('')}
    ${points.map(({ threshold, precision, recall }) => `<text class="axis-label" x="${x(threshold)}" y="200" text-anchor="middle">${threshold.toFixed(2)}</text>
      ${precision === null ? '' : `<circle class="precision-mark" cx="${x(threshold) - 6}" cy="${y(precision)}" r="5"/>`}
      ${recall === null ? '' : `<rect class="recall-mark" x="${x(threshold) + 1}" y="${y(recall) - 5}" width="10" height="10"/>`}`).join('')}
    <text class="axis-label" x="525" y="222" text-anchor="end">판정 기준</text>`;
  const point = points.find(({ threshold }) => threshold === selected);
  byId('metric-result').value = `기준 ${selected.toFixed(2)} · 정밀도 ${formatPercent(point.precision)} · 재현율 ${formatPercent(point.recall)}`;
}

thresholdInput.addEventListener('change', plotMetrics);
plotMetrics();

// Diagram Design scatter layout: equal scales, quiet axes, one highlighted distance.
const memory = [[1, 2], [2, 1], [3, 2], [2, 4], [4, 4], [1, 3]];
const patches = { A: [3, 3], B: [8, 7] };
const patchInput = byId('patch');
const project = ([x, y]) => [84 + 27 * x, 252 - 27 * y];
function nearest([x, y]) {
  return memory.map(point => ({ point, distance: Math.hypot(x - point[0], y - point[1]) }))
    .reduce((closest, candidate) => candidate.distance < closest.distance ? candidate : closest);
}

function plotPatches() {
  const active = patchInput.value;
  const match = nearest(patches[active]);
  const [x1, y1] = project(patches[active]);
  const [x2, y2] = project(match.point);
  const scores = Object.values(patches).map(patch => nearest(patch).distance);
  const imageScore = Math.max(...scores).toFixed(2);
  byId('patch-plot').innerHTML = `
    ${[0, 2, 4, 6, 8].map(value => {
      const [x, y] = project([value, value]);
      return `<path class="gridline" d="M84 ${y}H327 M${x} 36V252"/>
        <text class="axis-label" x="${x}" y="273" text-anchor="middle">${value}</text>
        <text class="axis-label" x="73" y="${y + 5}" text-anchor="end">${value}</text>`;
    }).join('')}
    <path class="axis" d="M84 36V252H327" fill="none"/>
    <text class="axis-label" x="84" y="24">특징 2</text>
    <text class="axis-label" x="327" y="296" text-anchor="end">특징 1</text>
    <line class="distance" x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}"/>
    ${memory.map(point => {
      const [x, y] = project(point);
      return `<circle class="memory-mark" cx="${x}" cy="${y}" r="5"/>`;
    }).join('')}
    ${Object.entries(patches).map(([name, point]) => {
      const [x, y] = project(point);
      return `<path class="query-mark ${name === active ? 'active' : ''}" d="M${x} ${y - 7}l7 7-7 7-7-7Z"/>
        <text class="axis-label" x="${x + 10}" y="${y - 7}">${name}</text>`;
    }).join('')}
    <text class="axis-label" x="378" y="90">패치 A의 최단 거리 · ${scores[0].toFixed(2)}</text>
    <text class="axis-label" x="378" y="120">패치 B의 최단 거리 · ${scores[1].toFixed(2)}</text>
    <text class="axis-label" x="378" y="164">두 거리 중 최댓값 · ${imageScore}</text>`;
  byId('patch-result').value = `패치 ${active} · 가장 가까운 정상 특징 (${match.point.join(', ')}) · 거리 ${match.distance.toFixed(2)} · 이미지 점수 ${imageScore}`;
}

patchInput.addEventListener('change', plotPatches);
plotPatches();
