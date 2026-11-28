"""Render and verify starter and authored decks in both HTML views."""
from argparse import ArgumentParser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from shutil import copytree
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import quote

from playwright.sync_api import expect, sync_playwright

from reference_validation import GEOMETRY, browser_options
from verify_dual_mode import SIZES, bounds, fonts

ROOT = Path(__file__).resolve().parents[1]
STARTERS = ROOT / 'templates/starters'
DECKS = {
    'report': ('summary', 'evidence', 'actions'),
    'lecture': ('concept', 'worked-example', 'practice'),
}
MODES = ('scroll', 'slides')


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def open_frame(page, deck_url, mode, page_id):
    page.goto(f'{deck_url}/{mode}.html#ref-{page_id}')
    section = page.locator(f'#ref-{page_id}')
    expect(section).to_have_attribute('data-ready', 'true')
    if mode == 'slides':
        expect(section).to_have_attribute('aria-hidden', 'false')
    else:
        expect(page.locator('#toc-list [aria-current]')).to_have_attribute('href', f'#ref-{page_id}')
    frame = section.locator('iframe').element_handle().content_frame()
    expect(frame.locator('h1')).to_be_visible()
    return frame


def check_geometry(frame, label):
    geometry = frame.evaluate(GEOMETRY)
    assert geometry['slide']['width'] == 1440 and geometry['slide']['height'] == 810, (label, geometry)
    for issue in ('outside', 'overflow', 'footerOverlap', 'spacing', 'clippedText'):
        assert not geometry[issue], (label, issue, geometry[issue])
    assert geometry['titleLines'] == 1, (label, geometry['titleLines'])
    assert geometry['pageWidth'] == 1440, (label, geometry)
    roles = frame.locator('h1, .ref-h, .ref-k').evaluate_all("""elements => elements.map(element => ({
        role: element.classList.contains('ref-k') ? 'label' : 'heading',
        color: getComputedStyle(element).color,
    }))""")
    for role in roles:
        expected = 'rgb(49, 104, 200)' if role['role'] == 'label' else 'rgb(18, 35, 63)'
        assert role['color'] == expected, (label, role)
    arrows = frame.locator('.starter-arrow').evaluate_all("""elements => {
        const center = e => { const r = e.getBoundingClientRect(); return r.top + r.height / 2; };
        return elements.map(e => [center(e), center(e.previousElementSibling), center(e.nextElementSibling)]);
    }""")
    assert all(max(row) - min(row) <= 1 for row in arrows), (label, arrows)


def check_surface(page, frame, page_id, label):
    surface = """element => {
        const style = getComputedStyle(element);
        return {background: style.backgroundColor, radius: style.borderRadius, shadow: style.boxShadow};
    }"""
    viewer = page.locator('body').evaluate(surface)
    toolbar = page.locator('.mode-bar').evaluate(surface)
    viewport = page.locator(f'#ref-{page_id} .reference-viewport').evaluate(surface)
    source = frame.locator('.starter-slide').evaluate(surface)
    assert len({layer['background'] for layer in (viewer, toolbar, viewport, source)}) == 1, (
        label, viewer, toolbar, viewport, source
    )
    for layer in (viewport, source):
        assert layer['radius'] == '0px' and layer['shadow'] == 'none', (label, layer)


def check_content(frame, page_id):
    values = frame.locator('[data-value]').evaluate_all(
        'elements => Object.fromEntries(elements.map(e => [e.dataset.value, e.textContent]))'
    )
    assert all(value and value != 'undefined' for value in values.values()), (page_id, values)
    if page_id == 'summary':
        assert values['candidate-missed'] == '2건' and values['candidate-falseAlarms'] == '8건', values
        assert values['missedDelta'] in ('-3건', '−3건') and values['falseAlarmDelta'] == '+5건', values
    elif page_id == 'evidence':
        assert values['baseline-recall'] == '75.0%' and values['candidate-recall'] == '90.0%', values
        assert values['baseline-normalAccepted'] == '77건' and values['candidate-normalAccepted'] == '72건', values
        for prefix in ('baseline', 'candidate'):
            assert sum(int(values[f'{prefix}-{key}'].removesuffix('건'))
                       for key in ('detected', 'missed', 'falseAlarms', 'normalAccepted')) == 100, values
    elif page_id == 'actions':
        assert values['candidate-threshold'] == '0.50' and values['maxMissed'] == '2건', values
    elif page_id == 'concept':
        assert frame.locator('math.math').count() == 3
    elif page_id == 'worked-example':
        assert frame.locator('tbody tr').count() == 4
        assert frame.locator('tbody .is-error').all_text_contents() == ['오탐']
        assert values['example-missed'] == '0' and values['example-false'] == '1', values
    elif page_id == 'practice':
        summary = frame.locator('summary')
        expect(frame.locator('.starter-answer .ref-desc')).to_be_hidden()
        summary.press('Space')
        expect(frame.locator('.starter-answer .ref-desc')).to_be_visible()
        assert values['changed'] == '0.67, 0.55' and values['practice-missed'] == '1', values
        assert values['practice-false'] == '0', values


def check_navigation(page, base, deck, page_ids):
    first, middle, last = page_ids
    open_frame(page, f'{base}/templates/starters/{deck}', 'scroll', first)
    page.locator(f'#ref-{middle}').evaluate('element => element.scrollIntoView()')
    expect(page).to_have_url(f'{base}/templates/starters/{deck}/scroll.html#ref-{middle}')
    page.reload()
    expect(page.locator('#toc-list [aria-current]')).to_have_attribute('href', f'#ref-{middle}')
    page.locator('.mode-link').click()
    expect(page.locator(f'#ref-{middle}')).to_have_attribute('aria-hidden', 'false')
    expect(page.locator('#progress')).to_have_text('2 / 3')

    page.locator('#next').click()
    expect(page.locator('#next')).to_be_disabled()
    expect(page.locator(f'#ref-{last}')).to_have_attribute('aria-hidden', 'false')
    page.reload()
    expect(page.locator(f'#ref-{last}')).to_have_attribute('aria-hidden', 'false')
    page.locator(f'#ref-{last} iframe').content_frame.locator('h1').click()
    page.keyboard.press('Home')
    expect(page.locator(f'#ref-{first}')).to_have_attribute('aria-hidden', 'false')
    expect(page.locator('#prev')).to_be_disabled()

    page.keyboard.press('ArrowRight')
    expect(page.locator(f'#ref-{middle}')).to_have_attribute('aria-hidden', 'false')
    page.locator('.mode-link').click()
    expect(page.locator('#toc-list [aria-current]')).to_have_attribute('href', f'#ref-{middle}')


def check_copy(page, base):
    with TemporaryDirectory(dir=STARTERS, prefix='test-copy-') as folder:
        destination = Path(folder)
        copytree(STARTERS / 'lecture', destination, dirs_exist_ok=True, ignore=lambda *_: ['previews'])
        source = destination / 'practice.html'
        source.write_text(source.read_text(encoding='utf-8').replace(
            '임계값 변경 실습', '복사본 임계값 실습'), encoding='utf-8')
        data = destination / 'data.js'
        data.write_text(data.read_text(encoding='utf-8').replace('score: 0.67', 'score: 0.75'), encoding='utf-8')
        manifest = destination / 'deck.js'
        original = manifest.read_text(encoding='utf-8').splitlines()
        reordered = [original[0], original[3], *original[1:3], original[4]]
        manifest.write_text('\n'.join(reordered).replace(
            '임계값 변경 실습', '복사본 임계값 실습') + '\n', encoding='utf-8')
        for mode in MODES:
            page.goto(f'{base}/templates/starters/{destination.name}/{mode}.html')
            expect(page.locator('#ref-practice')).to_have_attribute('data-ready', 'true')
            expect(page.locator('.reference-section').first).to_have_attribute('id', 'ref-practice')
            frame = page.locator('#ref-practice iframe').content_frame
            expect(frame.locator('h1')).to_have_text('복사본 임계값 실습')
            frame.locator('summary').click()
            expect(frame.locator('[data-value="changed"]')).to_have_text('0.55')
            expect(frame.locator('[data-value="practice-missed"]')).to_have_text('0')

        # A duplicate ID would make deep links and mode switches ambiguous.
        # Use a fresh URL so a same-second rewrite cannot reuse the original module.
        reordered.insert(1, reordered[1])
        (destination / 'invalid-deck.js').write_text('\n'.join(reordered) + '\n', encoding='utf-8')
        invalid_view = (destination / 'slides.html').read_text(encoding='utf-8')
        (destination / 'invalid.html').write_text(
            invalid_view.replace('./deck.js', './invalid-deck.js'), encoding='utf-8'
        )
        page.goto(f'{base}/templates/starters/{destination.name}/invalid.html')
        expect(page.locator('#deck-status')).to_be_visible()
        expect(page.locator('.reference-section')).to_have_count(0)


STYLE_PROPERTIES = ('font-size', 'font-weight', 'line-height')


def read_style_rules(deck):
    spec = json.loads((deck / 'typography.json').read_text(encoding='utf-8'))
    if not isinstance(spec, dict) or set(spec) != {'common', 'pages'}:
        raise ValueError('typography.json needs common and pages objects')
    common, pages = spec['common'], spec['pages']
    if not isinstance(common, dict) or not isinstance(pages, dict) or any(
        not isinstance(rules, dict) for rules in pages.values()
    ):
        raise ValueError('Style rules must be selector objects')
    for rules in (common, *pages.values()):
        for selector, values in rules.items():
            if not selector.strip() or not isinstance(values, list) or len(values) != 3:
                raise ValueError(f'Expected [size, weight, line-height] for {selector!r}')
            size, weight, height = values
            if (type(size) not in (int, float) or not 0 < size < 1000
                    or type(weight) is not int or not 1 <= weight <= 1000
                    or not (height == 'normal' or type(height) in (int, float) and 0 < height < 1000)):
                raise ValueError(f'Invalid style values for {selector!r}: {values}')
    return common, pages


def inspect_typography(frame, rules, label):
    rows = frame.evaluate("""selectors => {
        // Test the element that paints each text run, including nested spans.
        return [...document.querySelectorAll('.reference-slide *')].flatMap(el => {
            const bounds = el.getBoundingClientRect();
            const style = getComputedStyle(el);
            if (!bounds.width || !bounds.height || style.visibility !== 'visible' ||
                el.closest('.sr-only, details:not([open]) > :not(summary)') ||
                el.matches('script, style')) return [];
            const ownText = [...el.childNodes].filter(node => node.nodeType === 3)
                .map(node => node.textContent).join(' ').trim();
            const control = el.matches('button, input:not([type="hidden"]), select, textarea, summary');
            if (!ownText && !control) return [];
            return [{
                selector: selectors.findLast(selector => el.matches(selector)) ?? null,
                element: el.tagName.toLowerCase(),
                text: (ownText || el.getAttribute('aria-label') || '').slice(0, 80),
                actual: [
                    parseFloat(style.fontSize),
                    Number(style.fontWeight),
                    style.lineHeight === 'normal' ? 'normal' : parseFloat(style.lineHeight)
                ],
                tracking: style.letterSpacing,
                controlFont: control ? style.fontFamily : null,
            }];
        });
    }""", list(rules))
    assert rows, f'{label}: no visible text found'
    for row in rows:
        name = f'{label}: {row["element"]} {row["text"]!r}'
        assert row['selector'] is not None, f'{name}: no typography rule matches'
        expected = rules[row['selector']]
        tracking = row['tracking']
        assert tracking.endswith('px') and abs(float(tracking.removesuffix('px')) + 4 / 3) < .02, (
            f'{name}: letter-spacing expected -1pt, got {tracking}'
        )
        if row['controlFont']:
            assert row['controlFont'].split(',')[0].strip('"\\\'') == 'Pretendard Variable', (
                f'{name}: control font expected Pretendard Variable, got {row["controlFont"]}'
            )
        for prop, wanted, actual in zip(STYLE_PROPERTIES, expected, row['actual']):
            matches = wanted == actual or (
                prop != 'font-weight' and isinstance(wanted, (int, float))
                and isinstance(actual, (int, float)) and abs(wanted - actual) <= .03
            )
            assert matches, f'{name}: {prop} expected {wanted}, got {actual} ({row["selector"]})'
        row['expected'] = expected
    return rows


def check_authored_deck(page, deck_url, spec, evidence):
    common, overrides = spec
    page_ids = {}
    for mode in MODES:
        page.goto(f'{deck_url}/{mode}.html')
        sections = page.locator('.reference-section')
        sections.first.wait_for(state='attached')
        page_ids[mode] = sections.evaluate_all("sections => sections.map(section => section.id.slice(4))")
    assert page_ids['scroll'] == page_ids['slides'], 'Scroll and Slide page lists differ'
    assert set(overrides) <= set(page_ids['scroll']), f'Unknown page IDs: {set(overrides) - set(page_ids["scroll"])}'

    records = []
    sources = {}
    for width, height in SIZES:
        page.set_viewport_size({'width': width, 'height': height})
        for mode in MODES:
            for page_id in page_ids[mode]:
                label = f'{mode}/{page_id} {width}×{height}'
                frame = open_frame(page, deck_url, mode, page_id)
                source = sources.setdefault(page_id, frame.url)
                assert frame.url == source, f'{label}: both views must load {source}'
                # Reinsert overridden selectors at the end of the matching order.
                page_rules = overrides.get(page_id, {})
                rules = {key: value for key, value in common.items() if key not in page_rules} | page_rules
                states = [('initial', False)]
                if frame.locator('.reference-slide details:not([open])').count():
                    states.append(('expanded', True))
                for state, expand in states:
                    if expand:
                        frame.locator('.reference-slide details').evaluate_all(
                            'details => details.forEach(element => { element.open = true; })'
                        )
                    frame.evaluate("""async () => {
                        await document.fonts.ready;
                        await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
                    }""")
                    state_label = f'{label} {state}'
                    styles = inspect_typography(frame, rules, state_label)
                    geometry = frame.evaluate(GEOMETRY)
                    assert (geometry['slide']['width'], geometry['slide']['height']) == (1440, 810), (
                        state_label, geometry['slide']
                    )
                    for issue in ('outside', 'overflow', 'footerOverlap', 'clippedText', 'arrowErrors'):
                        assert not geometry[issue], (state_label, issue, geometry[issue])
                    font_info = fonts(page, frame, math_family='STIX Two Math')
                    bounds(page, page_id, mode)
                    if evidence:
                        page.screenshot(path=evidence / f'{mode}-{page_id}-{width}x{height}-{state}.png')
                    records.append({'page': page_id, 'mode': mode, 'viewport': [width, height],
                                    'state': state, 'fonts': font_info, 'styles': styles})
    return records


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--evidence-dir', type=Path, help='Optional directory for all viewport captures')
    parser.add_argument('--update-previews', action='store_true', help='Refresh the four starter previews')
    parser.add_argument('--deck', type=Path, help='Repository-relative folder of an authored Scroll/Slide deck')
    parser.add_argument('--report', type=Path, help='Write computed typography evidence for --deck')
    args = parser.parse_args()
    if (args.report and not args.deck) or (args.deck and args.update_previews):
        parser.error('--report requires --deck; --update-previews applies to the built-in starters')
    if args.deck:
        deck = (ROOT / args.deck).resolve()
        if not deck.is_relative_to(ROOT) or not all(
            (deck / file).is_file() for file in ('scroll.html', 'slides.html', 'typography.json')
        ):
            parser.error('--deck must point inside the repository to scroll.html, slides.html and typography.json')
        try:
            spec = read_style_rules(deck)
        except (ValueError, OSError) as error:
            parser.error(str(error))
    if args.evidence_dir:
        args.evidence_dir.mkdir(parents=True, exist_ok=True)

    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=str(ROOT)))
    Thread(target=server.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{server.server_port}'
    recorded = 0
    errors = []
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(**browser_options())
            page = browser.new_page(device_scale_factor=1)
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.on('response', lambda response: errors.append(f'{response.status} {response.url}')
                    if response.status >= 400 and not response.url.endswith('/favicon.ico') else None)
            if args.deck:
                deck_url = f'{base}/{quote(deck.relative_to(ROOT).as_posix())}'
                report = check_authored_deck(page, deck_url, spec, args.evidence_dir)
                assert not errors, errors
                if args.report:
                    args.report.parent.mkdir(parents=True, exist_ok=True)
                    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
                print(f'PASS {len(report)} deck renders; role typography, tracking, actual fonts and bounds')
                return
            for width, height in SIZES:
                page.set_viewport_size({'width': width, 'height': height})
                for deck, page_ids in DECKS.items():
                    for mode in MODES:
                        for page_id in page_ids:
                            frame = open_frame(page, f'{base}/templates/starters/{deck}', mode, page_id)
                            label = f'{deck}/{mode}/{page_id} {width}×{height}'
                            check_content(frame, page_id)
                            check_geometry(frame, label)
                            check_surface(page, frame, page_id, label)
                            fonts(page, frame, math_family='STIX Two Math' if page_id == 'concept' else None)
                            bounds(page, page_id, mode)
                            if args.evidence_dir:
                                page.screenshot(path=args.evidence_dir / f'{deck}-{mode}-{page_id}-{width}x{height}.jpg')
                            if args.update_previews and width == 1600 and page_id == page_ids[0]:
                                preview = STARTERS / deck / 'previews' / f'{mode}.jpg'
                                preview.parent.mkdir(exist_ok=True)
                                page.screenshot(path=preview, quality=92)
                            recorded += 1
            for deck, page_ids in DECKS.items():
                check_navigation(page, base, deck, page_ids)
            check_copy(page, base)
            assert not errors, errors
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    print(f'PASS {recorded} starter layouts; fonts, content, navigation, practice and copy/reorder')


if __name__ == '__main__':
    try:
        main()
    except AssertionError as error:
        print(f'FAIL {error}', file=sys.stderr)
        sys.exit(1)
