// Replace the four example scores and their independently labeled actual classes.
const samples = [
  { score: 0.82, defect: true },
  { score: 0.67, defect: true },
  { score: 0.55, defect: false },
  { score: 0.32, defect: false },
];

const thresholds = { example: 0.50, practice: 0.75 };

function evaluate(threshold) {
  return samples.map(({ score, defect }) => {
    const predicted = score >= threshold;
    const outcome = predicted === defect ? '정분류' : predicted ? '오탐' : '미탐';
    return { score, defect, predicted, outcome };
  });
}

const example = evaluate(thresholds.example);
const practice = evaluate(thresholds.practice);
const label = defect => defect ? '이상' : '정상';
const count = (results, outcome) => results.filter(sample => sample.outcome === outcome).length;
const changed = practice.flatMap((sample, index) => sample.predicted !== example[index].predicted ? [sample.score.toFixed(2)] : []);

const values = {
  count: String(samples.length),
  'example-threshold': thresholds.example.toFixed(2),
  'practice-threshold': thresholds.practice.toFixed(2),
  'example-false': String(count(example, '오탐')),
  'example-missed': String(count(example, '미탐')),
  'practice-false': String(count(practice, '오탐')),
  'practice-missed': String(count(practice, '미탐')),
  changed: changed.join(', ') || '없음',
};

for (const element of document.querySelectorAll('[data-value]')) {
  element.textContent = values[element.dataset.value];
}

const table = document.querySelector('[data-samples]');
if (table) {
  const showPrediction = table.dataset.samples === 'classified';
  example.forEach(({ score, defect, predicted, outcome }, index) => {
    const row = table.insertRow();
    const heading = document.createElement('th');
    heading.scope = 'row';
    heading.textContent = `검사 ${index + 1}`;
    row.append(heading);
    const columns = [score.toFixed(2), label(defect)];
    if (showPrediction) columns.push(label(predicted), outcome);
    for (const value of columns) {
      const cell = row.insertCell();
      cell.textContent = value;
      cell.classList.toggle('is-error', value === '오탐' || value === '미탐');
    }
  });
}
