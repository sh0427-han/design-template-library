"""Build both static Resize views and synchronize explicitly opted-in starter credits."""
import argparse
import hashlib
import html
import json
from pathlib import Path
import re
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / 'examples/lecture-scene'


def updated(path, data, check):
    if check:
        assert path.is_file() and path.read_bytes() == data, f'stale generated file: {path}'
    elif not path.is_file() or path.read_bytes() != data:
        path.write_bytes(data)


def build(check=False):
    fx = json.loads((EX / 'fixture.json').read_text())
    author = json.loads((ROOT / 'templates/author.json').read_text())['author']
    assert isinstance(author, str) and author.strip()
    author = html.escape(author)
    image = EX / 'assets' / fx['sourceName']
    assert hashlib.sha256(image.read_bytes()).hexdigest() == fx['sourceSHA256']
    with Image.open(image) as source:
        ow, oh = source.size
        x1, y1, x2, y2 = fx['sourceCrop']
        assert 0 <= x1 < x2 <= ow and 0 <= y1 < y2 <= oh
        base = source.convert('RGB').crop((x1, y1, x2, y2))
    lw, lh = fx['lowSize']
    hw, hh = fx['highSize']
    assert hw > lw and hw % lw == 0 and hw * lh == hh * lw and lw * base.height == lh * base.width
    k = hw // lw
    lx, ly, lp, lq = fx['roiLow']
    assert 0 < lp == lq and 0 <= lx <= lw-lp and 0 <= ly <= lh-lp
    fx['roiHigh'] = [n*k for n in fx['roiLow']]
    hx, hy, hp, hq = fx['roiHigh']
    for name, dims in [('low', (lw, lh)), ('high', (hw, hh))]:
        path = EX / 'assets' / (name + '.png')
        expected = base.resize(dims, Image.Resampling.LANCZOS)
        if check:
            with Image.open(path) as actual:
                assert actual.size == dims and actual.convert('RGB').tobytes() == expected.tobytes(), path
        else:
            expected.save(path)
    # The overview is illustrative only; measurements come from the two lossless PNGs above.
    if not check:
        base.save(EX/'assets/overview.webp', quality=86)
    else:
        with Image.open(EX/'assets/overview.webp') as overview:
            assert overview.size == base.size
    credit = '<footer class="author-credit"><span data-template-author>' + author + '</span></footer>'
    html_in = (EX/'scene.html.in').read_text()
    coords = ' '.join(map(str, fx['roiLow']))
    rect = f'x="{lx}" y="{ly}" width="{lp}" height="{lq}"'
    subs = dict(ROI=coords, RECT=rect, LW=lw, LH=lh, HW=hw, HH=hh, LX=lx, LY=ly, LP=lp,
                HX=hx, HY=hy, HP=hp, OW=ow, OH=oh, CW=base.width, CH=base.height, SCALE=k,
                AREA=k*k, FIXTURE=json.dumps(fx, ensure_ascii=False).replace('<',r'\u003c'))
    for mode, f in [('study', 'scroll'), ('slide', 'slides')]:
        study = mode == 'study'
        tags = dict(subs, MODE=mode, STUDY='aria-current="page"' if study else '',
                    SLIDE='' if study else 'aria-current="page"', STUDYFOOT=credit if study else '',
                    SLIDEFOOT='' if study else credit)
        out = re.sub(r'@([A-Z]+)@', lambda m: str(tags[m[1]]), html_in)
        updated(EX/(f+'.html'), out.encode(), check)
    sync_repository_starters(ROOT/'templates/starters', author, check)


def sync_repository_starters(starters, escaped_author, check=False):
    """Only sync the six library-owned examples, never renamed/copy-created decks."""
    enrolled = {
        'lecture': ('concept', 'worked-example', 'practice'),
        'report': ('summary', 'evidence', 'actions'),
    }
    for deck, pages in enrolled.items():
        for name in pages:
            path = starters / deck / (name + '.html')
            before = path.read_text()
            after, count = re.subn(r'(<span data-template-author>)[^<]*(</span>)',
                                   lambda m: m[1]+escaped_author+m[2], before)
            assert count == 1, f'exactly one default credit required: {path}'
            updated(path, after.encode(), check)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check', action='store_true', help='validate the committed outputs without rewriting')
    build(cli.parse_args().check)
