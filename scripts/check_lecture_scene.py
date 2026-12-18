"""Smoke-test the actual editable Resize hosts, not an exported screenshot."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import threading
import tempfile
import shutil
from build_lecture_scene import sync_repository_starters
from pathlib import Path
from PIL import Image, ImageStat
from playwright.sync_api import sync_playwright
from reference_validation import browser_options

ROOT = Path(__file__).resolve().parents[1]
SIZES = [(1600,950),(1440,810),(1366,768),(1280,720),(390,844)]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def inspect(page, host, width, height, author):
    page.set_viewport_size({'width': width, 'height': height})
    page.goto(host)
    page.evaluate('document.fonts.ready')
    assert page.locator('[data-template-author]').inner_text() == author
    assert page.locator('.pair .metric strong').all_inner_texts() == ['24', '96']
    assert page.locator('.host-nav [aria-current="page"]').count() == 1
    assert page.evaluate('document.documentElement.scrollWidth === innerWidth')
    assert page.locator('[data-template-author]').evaluate("""e => {
      const b=e.getBoundingClientRect(), p=e.parentElement.getBoundingClientRect();
      const a=document.querySelector('.slot').getBoundingClientRect();
      return Math.abs(b.right-p.right)<1 && b.left>=0 && b.top>=a.bottom && b.right<=innerWidth;
    }""")
    if host.endswith('slides.html') and width >= 820:
        frame = page.locator('#frame').bounding_box()
        assert abs(frame['width']/frame['height'] - 16/9) < .011, frame
        assert page.locator('[data-template-author]').bounding_box()['y'] < height
    assert page.locator('.pane').evaluate_all("v=>v.every(e=>e.getAttribute('viewBox')==='80 8 24 24')")
    for panel in ('low', 'high'):
        shot = Image.open(io.BytesIO(page.locator('.'+panel+' .art').screenshot())).convert('RGB')
        w, h = shot.size
        # Ignore the art border. In an empty rendering the inner area would be a flat pale color.
        assert max(ImageStat.Stat(shot.crop((w//4,h//4,3*w//4,3*h//4))).stddev) > 10
    print('PASS', host.split('/')[-1], width, height)


def main():
    author = json.loads((ROOT/'templates/author.json').read_text())['author']
    # Following the documented copy flow must never overwrite another author's signature.
    with tempfile.TemporaryDirectory() as tmp:
        host = Path(tmp)/'starters'
        for deck in ('lecture', 'report'):
            dest = host/deck
            dest.mkdir(parents=True)
            for src in (ROOT/'templates/starters'/deck).glob('*.html'):
                shutil.copy(src, dest/src.name)
        custom = host/'my-new-deck'
        custom.mkdir()
        target = custom/'concept.html'
        original = (host/'lecture/concept.html').read_text().replace(author, '별도 작성자')
        target.write_text(original)
        sync_repository_starters(host, '테스트 서명')
        assert target.read_text() == original
        assert '테스트 서명' in (host/'lecture/concept.html').read_text()
        sync_repository_starters(host, '테스트 서명', True)
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet,directory=ROOT))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    root = f'http://127.0.0.1:{server.server_port}/examples/lecture-scene/'
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(**browser_options())
            faults = []
            p = b.new_page()
            p.on('pageerror', lambda e:faults.append(str(e)))
            for file in ['scroll.html', 'slides.html']:
                for w, h in SIZES:
                    inspect(p, root+file, w, h, author)
            for key in ['Enter', 'Space']:
                p.locator('#replay').focus()
                p.keyboard.press(key)
                p.wait_for_function("Number(document.querySelector('#frame').dataset.progress)>.12 && Number(document.querySelector('#frame').dataset.progress)<.9")
                views = p.locator('.pane').evaluate_all("els=>els.map(e=>e.getAttribute('viewBox'))")
                assert views[0] == views[1] and 24 < float(views[0].split()[2]) < 160
                if key == 'Enter':
                    p.keyboard.press('Enter')
                p.wait_for_function("document.querySelector('#frame').dataset.progress==='1.000'")
                assert p.locator('#live').inner_text().startswith('확대 결과')
            p.emulate_media(reduced_motion='reduce')
            p.locator('#replay').click()
            assert p.locator('.pane').first.get_attribute('viewBox') == '80 8 24 24'
            nojs = b.new_context(java_script_enabled=False, viewport={'width':390,'height':844})
            for file in ['scroll.html','slides.html']:
                pg=nojs.new_page()
                inspect(pg, root+file, 390,844,author)
                assert pg.locator('noscript p').is_visible() and not pg.locator('#replay').is_visible()
                pg.close()
            # Both generated pages must be usable without a web server.
            file_page=b.new_page()
            for file in ['scroll.html','slides.html']:
                inspect(file_page,(ROOT/'examples/lecture-scene'/file).as_uri(),1280,720,author)
            assert not faults, faults
            b.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__ == '__main__':
    main()
