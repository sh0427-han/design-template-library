import { currentReference, loadDeck } from './lesson.js';
import { updateModeLink, setReference } from './state.js';
import { renderReferences, ensureFrame, bindKeyboard } from './render.js';

const deck = await loadDeck();
if (deck) startSlides(deck);

function startSlides(deck) {
  const { references } = deck;
  const referenceIndex = () => references.indexOf(currentReference(deck));
  let current = referenceIndex();
  const prev = document.getElementById('prev');
  const next = document.getElementById('next');
  const progress = document.getElementById('progress');
  const title = document.getElementById('current-title');
  const navigate = action => goto(action === 'first' ? 0 : action === 'last' ? references.length - 1 : current + action);
  const sections = renderReferences(document.getElementById('slide-root'), 'slides', deck, navigate);

  function goto(index, save = true) {
    current = Math.max(0, Math.min(references.length - 1, index));
    sections.forEach((section, i) => section.setAttribute('aria-hidden', String(i !== current)));
    ensureFrame(sections[current], navigate);
    const ref = references[current];
    progress.textContent = `${current + 1} / ${references.length}`;
    title.textContent = ref.name;
    prev.disabled = current === 0;
    next.disabled = current === references.length - 1;
    if (save) setReference(ref.id);
    else updateModeLink(ref.id);
    document.title = `${ref.name} | Slide`;
  }

  prev.addEventListener('click', () => navigate(-1));
  next.addEventListener('click', () => navigate(1));
  bindKeyboard(document, navigate);
  window.addEventListener('hashchange', () => goto(referenceIndex(), false));
  window.addEventListener('referencestatechange', () => updateModeLink(references[current].id));
  goto(current);
}
