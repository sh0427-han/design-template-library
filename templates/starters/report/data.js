// Replace the example counts with measurements from the same evaluation set.
const total = 100;
const actualDefects = 20;
const baseline = { threshold: 0.75, missed: 5, falseAlarms: 3 };
const candidate = { threshold: 0.50, missed: 2, falseAlarms: 8 };
const maxMissed = 2;

function results({ threshold, missed, falseAlarms }) {
  const detected = actualDefects - missed;
  const normalAccepted = total - actualDefects - falseAlarms;
  return {
    threshold: threshold.toFixed(2),
    missed: `${missed}건`,
    falseAlarms: `${falseAlarms}건`,
    detected: `${detected}건`,
    normalAccepted: `${normalAccepted}건`,
    recall: actualDefects ? `${(100 * detected / actualDefects).toFixed(1)}%` : '정의 불가',
  };
}

const signedCount = new Intl.NumberFormat('ko-KR', { signDisplay: 'exceptZero' });
const values = {
  ...Object.fromEntries(Object.entries(results(baseline)).map(([key, value]) => [`baseline-${key}`, value])),
  ...Object.fromEntries(Object.entries(results(candidate)).map(([key, value]) => [`candidate-${key}`, value])),
  total: String(total),
  actualDefects: String(actualDefects),
  actualNormal: String(total - actualDefects),
  maxMissed: `${maxMissed}건`,
  missedDelta: `${signedCount.format(candidate.missed - baseline.missed)}건`,
  falseAlarmDelta: `${signedCount.format(candidate.falseAlarms - baseline.falseAlarms)}건`,
};

for (const element of document.querySelectorAll('[data-value]')) {
  element.textContent = values[element.dataset.value];
}
