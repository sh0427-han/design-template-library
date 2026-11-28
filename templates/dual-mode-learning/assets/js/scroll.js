import { currentReference, loadDeck } from './lesson.js';
import { setReference, updateModeLink } from './state.js';
import { renderReferences } from './render.js';

const deck = await loadDeck();
if (deck) startScroll(deck);

function startScroll(deck) {
  const target = currentReference(deck).id;
  const sections = renderReferences(document.getElementById('lesson-root'), 'scroll', deck);
  const toc = document.getElementById('toc-list');
  const links = deck.references.map((ref, index) => {
    const link = document.createElement('a');
    link.href = `#ref-${ref.id}`;
    const number = document.createElement('span');
    number.textContent = String(index + 1).padStart(2, '0');
    const label = document.createElement('span');
    label.textContent = ref.name;
    link.append(number, label);
    toc.appendChild(link);
    return link;
  });

  let active = target;
  function update() {
    const reached = sections.filter(section => section.getBoundingClientRect().top <= 140);
    // Select the last page at the end even when it cannot reach the reading line.
    const atEnd = document.documentElement.scrollHeight - innerHeight - scrollY <= 2;
    active = (atEnd ? sections.at(-1) : (reached.at(-1) || sections[0])).id.slice(4);
    for (const link of links) {
      if (link.hash === `#ref-${active}`) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    }
    if (deck.isStarter) setReference(active);
    else updateModeLink(active);
  }

  let queued = false;
  window.addEventListener('scroll', () => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(() => {
      update();
      queued = false;
    });
  }, { passive: true });
  window.addEventListener('referencestatechange', () => updateModeLink(active));
  window.addEventListener('resize', update);
  requestAnimationFrame(() => {
    document.getElementById(`ref-${target}`).scrollIntoView();
    update();
  });
}
