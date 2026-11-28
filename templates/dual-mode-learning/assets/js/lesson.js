// The editable reference pages are the only source of figures, text and math.
const references = [
  { id:'concept', name:'Concept', title:'이미지와 픽셀', file:'concept.html' },
  { id:'process', name:'Process', title:'입력에서 예측까지', file:'process.html' },
  { id:'comparison', name:'Comparison', title:'규칙 기반과 머신러닝', file:'comparison.html' },
  { id:'step-by-step', name:'Step-by-Step', title:'필터의 곱셈과 합산', file:'step-by-step.html' },
  { id:'interactive', name:'Interactive', title:'임계값과 예측 변화', file:'interactive.html' },
  { id:'architecture', name:'Architecture', title:'CNN 구조와 차원', file:'architecture.html' },
  { id:'experiment', name:'Experiment', title:'혼동행렬과 평가 지표', file:'experiment.html' },
  { id:'executive-summary', name:'Executive Summary', title:'지표와 후속 조치', file:'executive-summary.html' },
];
const legacy = {
  motivation: 'concept',
  locality: 'step-by-step',
  pipeline: 'process',
  experiment: 'interactive',
  takeaway: 'comparison',
};

export async function loadDeck() {
  const modulePath = document.body.dataset.deck;
  if (!modulePath) {
    return { references, base: new URL('../html/', document.baseURI), isStarter: false };
  }

  try {
    const moduleUrl = new URL(modulePath, document.baseURI);
    const base = new URL('.', moduleUrl);
    const { pages } = await import(moduleUrl.href);
    if (!Array.isArray(pages) || pages.length === 0) throw new Error('Expected at least one page');
    const ids = new Set();
    for (const { id, name, title, file } of pages) {
      if (typeof id !== 'string' || !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(id) || ids.has(id)) {
        throw new Error('Page IDs must be unique lowercase slugs');
      }
      if (![name, title, file].every(value => typeof value === 'string' && value.trim())) {
        throw new Error('Each page needs a name, title and HTML file');
      }
      const source = new URL(file, base);
      if (source.origin !== location.origin || !source.pathname.startsWith(base.pathname)
          || !source.pathname.endsWith('.html')) {
        throw new Error('Page HTML must be inside the deck folder');
      }
      ids.add(id);
    }
    return { references: pages, base, isStarter: true };
  } catch (error) {
    document.getElementById('deck-status').hidden = false;
    console.warn('Deck could not be loaded:', error);
    return null;
  }
}

export function currentReference(deck) {
  const hash = location.hash.slice(1);
  const id = hash.startsWith('ref-') ? hash.slice(4) : (deck.isStarter ? hash : (legacy[hash] || hash));
  return deck.references.find(ref => ref.id === id) ?? deck.references[0];
}
