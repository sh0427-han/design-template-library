"""Independent scalar mathematics, real Chromium fonts, layout and PC4 x two modes.
Run from any directory: python scripts/verify_gradient_descent.py
Does not import or read any logistic-regression implementation or verifier.
"""
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import hashlib
import json
import math
import subprocess
import threading
from playwright.sync_api import sync_playwright
from reference_validation import browser_options
from check_document_roles import preserved_body

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / 'examples/gradient-descent'
EVIDENCE = Path('/tmp/gradient-descent-review')
SIZES = ((1600, 950), (1440, 810), (1366, 768), (1280, 720))
BASE = '878b9f0fe75723bb74f0a2180fdf6dfb7effd437'

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass
    def do_GET(self):
        if self.path == '/favicon.ico':
            self.send_response(204)
            self.end_headers()
        else:
            super().do_GET()

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def find_document(node, url):
    if node.get('documentURL') == url:
        return node
    for child in node.get('children', []) + ([node['contentDocument']] if 'contentDocument' in node else []):
        result = find_document(child, url)
        if result:
            return result

def fonts(page, frame, selector):
    """Use common CDP audit method, resolving iframe document and math roles."""
    entries = frame.evaluate('''selector => [...document.querySelectorAll(selector)].filter(e=>
      getComputedStyle(e).display!=='none' && e.getBoundingClientRect().width && e.getBoundingClientRect().height &&
      [...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()) && !e.closest('.gd-failure,.frame-status')
    ).map((e,i)=>{e.dataset.gdFont=String(i);return {id:i,text:[...e.childNodes].filter(n=>n.nodeType===3).map(n=>n.textContent).join(''),
      spacing:getComputedStyle(e).letterSpacing,weight:getComputedStyle(e).fontWeight,expected:e.closest('math.math,.math-number')?'STIX Two Math':'Pretendard Variable'}})''', selector)
    cdp = page.context.new_cdp_session(page)
    cdp.send('DOM.enable'); cdp.send('CSS.enable')
    try:
        doc = find_document(cdp.send('DOM.getDocument', {'depth': -1, 'pierce': True})['root'], frame.url)
        assert doc
        counts = {}
        for e in entries:
            assert abs(float(e['spacing'].removesuffix('px')) + 4/3) < .02, e
            if e['expected']=='STIX Two Math':assert e['weight']=='400',('math must use regular 400',e)
            node = cdp.send('DOM.querySelector', {'nodeId': doc['nodeId'], 'selector': f'[data-gd-font="{e["id"]}"]'})['nodeId']
            actual = cdp.send('CSS.getPlatformFontsForNode', {'nodeId': node})['fonts']
            assert actual, ('unpainted', e)
            for f in actual:
                assert f['familyName'] == e['expected'] and f['isCustomFont'], (e, f)
                counts[f['familyName']] = counts.get(f['familyName'], 0) + f['glyphCount']
        loads = frame.evaluate('''async()=>{const body=await Promise.all([400,700,800].map(w=>document.fonts.load(`${w} 20px "Pretendard Variable"`,'한글 ABC 0123')));
          const math=await document.fonts.load('400 24px "STIX Two Math"','𝜃𝑡𝐿η′−0123');await document.fonts.ready;
          return {body:body.map(x=>x.length),math:math.length,faces:[...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family)}}''')
        assert all(loads['body']) and (loads['math'] or selector == 'body *'), loads
        return dict(text_nodes=len(entries), glyphs=counts, loaded=loads, tracking='-1pt', fallback=0)
    finally:
        cdp.detach()
        frame.evaluate("document.querySelectorAll('[data-gd-font]').forEach(e=>e.removeAttribute('data-gd-font'))")

SNAPSHOT = '''()=>[...document.querySelectorAll('.gd-slide,.gd-slide *')].filter(e=>e.getBoundingClientRect().width&&e.getBoundingClientRect().height&&getComputedStyle(e).display!=='none').map(e=>{
 const r=e.getBoundingClientRect(),origin=document.querySelector('.gd-slide').getBoundingClientRect(),s=getComputedStyle(e);return {tag:e.tagName,cls:e.getAttribute('class'),box:[r.x-origin.x,r.y-origin.y,r.width,r.height],
 style:['fontFamily','fontSize','fontWeight','lineHeight','letterSpacing','color','backgroundColor','padding','borderRadius'].map(k=>s[k])}})'''

GEOMETRY = '''()=>{
 const box=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,right:r.right,bottom:r.bottom,w:r.width,h:r.height}};
 const q=s=>document.querySelector(s), slide=q('.gd-slide'),panel=q('.gd-panel'),footer=q('.footer');
 const overflow=[],outside=[],clipped=[],overlaps=[];
 for(const e of slide.querySelectorAll('*')){
   if(!e.getBoundingClientRect().width||getComputedStyle(e).display==='none'||e.closest('math'))continue;
   const r=box(e),p=box(panel),s=box(slide);
   if(r.x<s.x-1||r.right>s.right+1||r.y<s.y-1||r.bottom>s.bottom+1)outside.push(e.id||e.className||e.tagName);
   if(e instanceof HTMLElement&&e.scrollWidth>e.clientWidth+1)overflow.push(e.className);
   if(e instanceof HTMLElement&&!e.closest('.gd-failure')){
     for(const n of e.childNodes){if(n.nodeType!==3||!n.textContent.trim())continue;
       const range=document.createRange();range.selectNodeContents(n);
       for(const t of range.getClientRects())if(t.left<r.x-1||t.right>r.right+1)clipped.push(e.className||e.tagName);
     }
   }
 }
 if(box(q('.gd-steps ol')).bottom>box(q('.gd-definitions')).y-8)overlaps.push('steps vs definitions');
 if(box(q('#loss-plot')).bottom>box(panel).bottom-parseFloat(getComputedStyle(panel).paddingBottom)-1)overlaps.push('plot vs panel padding');
 if(box(q('.gd-takeaway')).bottom>box(footer).y-10)overlaps.push('takeaway/footer');
 const plot=q('#loss-plot'),vb=plot.viewBox.baseVal,ink=[];
 const rootBox=plot.getBoundingClientRect(),sx=rootBox.width/vb.width,sy=rootBox.height/vb.height;
 const inkBox=e=>{const r=e.getBoundingClientRect();return {x:(r.x-rootBox.x)/sx,y:(r.y-rootBox.y)/sy,width:r.width/sx,height:r.height/sy}};
 for(const e of plot.querySelectorAll('text')){
   const b=inkBox(e);ink.push({id:e.id,x:b.x,y:b.y,right:b.x+b.width,bottom:b.y+b.height});
   if(b.x<-.05||b.y<-.05||b.x+b.width>vb.width+.05||b.y+b.height>vb.height+.05)clipped.push(e.id);
 }
 const collisions=[];for(let i=0;i<ink.length;i++)for(let j=i+1;j<ink.length;j++){
   const a=ink[i],b=ink[j];if(Math.min(a.right,b.right)-Math.max(a.x,b.x)>1&&Math.min(a.bottom,b.bottom)-Math.max(a.y,b.y)>1)collisions.push([a.id,b.id]);
 }
 const dataCollisions=[];
 const curve=q('#loss-curve');
 for(const text of plot.querySelectorAll('text')){
   const b=inkBox(text),pad=2;
   const inside=(x,y)=>x>=b.x-pad&&x<=b.x+b.width+pad&&y>=b.y-pad&&y<=b.y+b.height+pad;
   for(const circle of plot.querySelectorAll('circle')){
     const x=+circle.getAttribute('cx'),y=+circle.getAttribute('cy'),r=+circle.getAttribute('r');
     const nearX=Math.max(b.x-pad,Math.min(x,b.x+b.width+pad)),nearY=Math.max(b.y-pad,Math.min(y,b.y+b.height+pad));
     if(Math.hypot(x-nearX,y-nearY)<=r)dataCollisions.push([text.id,circle.id]);
   }
   for(const line of [curve,q('#current-guide'),q('#next-guide')].filter(Boolean)){const length=line.getTotalLength(),samples=Math.ceil(length*2);for(let i=0;i<=samples;i++){const p=line.getPointAtLength(i/samples*length);if(inside(p.x,p.y)){dataCollisions.push([text.id,line.id]);break;}}}
 }
 const math=[...slide.querySelectorAll('math')].map(e=>({text:e.textContent,display:getComputedStyle(e).fontFamily,box:box(e)}));
 for(const e of slide.querySelectorAll('math')){const r=box(e),p=box(e.parentElement);if(r.x<p.x-1||r.right>p.right+1||r.y<box(panel).y||r.bottom>box(panel).bottom)clipped.push('math '+e.textContent);} 
 const yt=inkBox(q('#gd-y-title')),xt=inkBox(q('#gd-x-title'));const axisAlignment={yCenterError:Math.abs(yt.y+yt.height/2-241.5),yGap:48-yt.x-yt.width,xCenterError:Math.abs(xt.x+xt.width/2-176.5),xGap:xt.y-454,yRotation:q('#gd-y-title').getAttribute('transform')};
 return {axisAlignment,outside,overflow,clipped,overlaps,collisions,dataCollisions,ink,math,slide:box(slide),panel:box(panel),main:box(q('.gd-main')),steps:box(q('.gd-steps')),definitions:box(q('.gd-definitions')),takeaway:box(q('.gd-takeaway')),footer:box(footer)};
}'''

def technical(frame):
    data = frame.evaluate('window.gradientDescentEvidence')
    assert data
    # Independent specification: do not take equation, rate or expected answer from rendered labels.
    expected = [2.8 * .72**i for i in range(6)]
    px = lambda theta: 48 + (theta + 3.4) / 6.8 * 242
    py = lambda loss: 454 - loss / 6.5 * 434
    for state, theta in zip(data['states'], expected):
        loss = theta**2/2
        derivative = (((theta+1e-5)**2/2)-((theta-1e-5)**2/2))/(2e-5)
        assert math.isclose(state['theta'], theta, abs_tol=1e-12)
        assert math.isclose(state['gradient'], derivative, abs_tol=1e-9)
        assert math.isclose(state['loss'], loss, abs_tol=1e-12)
        assert abs(state['x']-px(theta)) < 1e-9 and abs(state['y']-py(loss)) < 1e-9
    assert len(data['states']) == 6 and len(data['points']) == 161
    assert frame.locator('#loss-plot').evaluate('e=>e.getBoundingClientRect().width')==345
    assert frame.locator('#loss-plot').evaluate('e=>e.getBoundingClientRect().height')==482
    assert frame.locator('#plot-context').count()==0
    for i, point in enumerate(data['points']):
        theta = -3.4 + 6.8*i/160
        assert abs(point['theta']-theta) < 1e-12
        assert abs(point['x']-px(theta)) < 1e-9 and abs(point['y']-py(theta**2/2)) < 1e-9
    assert all(a['loss'] > b['loss'] for a,b in zip(data['states'], data['states'][1:]))
    for t, delta in zip(data['tangent'], (-.55,.40)):
        assert abs(t['x']-px(2.8+delta)) < 1e-9
        assert abs(t['y']-py(2.8**2/2+2.8*delta)) < 1e-9
    # Check the actual painted path/points, not just a data API carrying correct answers.
    rendered = frame.evaluate('''()=>({states:[...document.querySelectorAll('#plot-art circle')].map(e=>({x:+e.getAttribute('cx'),y:+e.getAttribute('cy')})),
      path:document.querySelector('#loss-curve').getAttribute('d'),tangent:document.querySelector('#tangent').getAttribute('d'),arrow:document.querySelector('#update-arrow').getAttribute('d'),
      formula:document.querySelector('.gd-update math').textContent,
      labels:[...document.querySelectorAll('#plot-art text')].map(e=>e.textContent)})''')
    import re
    coords = [float(s) for s in re.findall(r'-?\d+(?:\.\d+)?(?:e[+-]?\d+)?', rendered['path'])]
    assert len(coords) == 322
    for i in range(161):
        theta = -3.4+6.8*i/160
        assert abs(coords[2*i]-px(theta)) < 1e-9 and abs(coords[2*i+1]-py(theta**2/2)) < 1e-9
    for p, theta in zip(rendered['states'], expected):
        assert abs(p['x']-px(theta)) < 1e-9 and abs(p['y']-py(theta**2/2)) < 1e-9
    tangent_nums = [float(s) for s in re.findall(r'-?\d+(?:\.\d+)?',rendered['tangent'])]
    for i,delta in enumerate((-.55,.40)):
        assert abs(tangent_nums[2*i]-px(2.8+delta)) < 1e-9
        assert abs(tangent_nums[2*i+1]-py(2.8**2/2+2.8*delta)) < 1e-9
    arrow_nums = [float(s) for s in re.findall(r'-?\d+(?:\.\d+)?',rendered['arrow'])]
    assert abs(arrow_nums[0]-(px(2.8)-3.5))<1e-9 and abs(arrow_nums[2]-(px(expected[1])+3.5))<1e-9
    assert arrow_nums[0]>arrow_nums[2] and arrow_nums[1]==arrow_nums[3]==394
    assert len(arrow_nums)==10 and arrow_nums[6:8]==arrow_nums[2:4], 'arrow head and body do not share tip'
    assert rendered['formula']=='θt+1=θt−ηL′(θt)'
    assert not any(re.search(r'\d[.,]\d', label) for label in rendered['labels'])
    # Boundary/counterexample: loss does not necessarily decrease for an arbitrary positive rate.
    signs=[]
    for theta in (-2.8,0.,2.8):
        for rate in (.05,.28,1.,2.,2.1):
            next_theta=theta-rate*theta
            if theta: assert (next_theta-theta)*theta < 0
            if theta and rate>2: assert next_theta**2/2>theta**2/2
            if rate==2: assert math.isclose(next_theta**2/2,theta**2/2,abs_tol=1e-12)
            signs.append(dict(theta=theta,rate=rate,next=next_theta))
    return {'curve_points':161,'states':6,'finite_difference':True,'painted_geometry':True,'symbolic_formula':True,'counterexamples':len(signs)}

def compare(a,b):
    assert len(a)==len(b),(len(a),len(b))
    maximum=0
    for left,right in zip(a,b):
        assert (left['tag'],left['cls'],left['style'])==(right['tag'],right['cls'],right['style'])
        error=max(abs(x-y) for x,y in zip(left['box'],right['box']))
        assert error<.3,(left,right,error)
        maximum=max(maximum,error)
    return {'elements':len(a),'styles_equal':True,'max_box_error_px':maximum}

def main():
    EVIDENCE.mkdir(exist_ok=True)
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/examples/gradient-descent/'
    report={'baseline_main':BASE,'scope':'one concept page, PC4 x Scroll/Slide; not all-pattern independent reuse','cases':[]}
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(**browser_options())
            report['chromium']=browser.version
            direct=browser.new_page(viewport={'width':1600,'height':950},device_scale_factor=1)
            direct.goto(url+'content.html');direct.wait_for_selector('.gd-slide[data-ready=true]')
            reference=direct.evaluate(SNAPSHOT)
            direct.close()
            for width,height in SIZES:
                for mode in ('scroll','slides'):
                    page=browser.new_page(viewport={'width':width,'height':height},device_scale_factor=1)
                    errors=[];failed=[]
                    page.on('pageerror',lambda e:errors.append(str(e)))
                    page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
                    page.on('requestfailed',lambda r:failed.append(r.url))
                    page.on('response',lambda r:failed.append(f'{r.status} {r.url}') if r.status>=400 else None)
                    page.goto(url+mode+'.html')
                    page.wait_for_selector('.reference-viewport[data-ready=true]')
                    frame=page.locator('iframe').element_handle().content_frame()
                    audit=fonts(page,frame,'.gd-slide *')
                    ui=fonts(page,page.main_frame,'body *')
                    geometry=frame.evaluate(GEOMETRY)
                    output=EVIDENCE/f'{mode}-{width}x{height}.png';page.screenshot(path=str(output),full_page=mode=='scroll')
                    if width==1600:page.screenshot(path=str(CASE/'previews'/('slide.png' if mode=='slides' else 'scroll.png')))
                    assert not any(geometry[k] for k in ('outside','overflow','clipped','overlaps','collisions','dataCollisions')),geometry
                    assert geometry['slide']['w']==1440 and geometry['slide']['h']==810
                    ax=geometry['axisAlignment'];assert ax['yCenterError']<.1 and ax['xCenterError']<.1 and abs(ax['yGap']-8)<.1 and abs(ax['xGap']-8)<.1,ax
                    assert 'rotate(-90)' in ax['yRotation']
                    shot=frame.evaluate(SNAPSHOT)
                    identity=compare(shot,reference)
                    outer=page.evaluate('''()=>{const a=document.querySelector('.reference-viewport').getBoundingClientRect(),b=document.querySelector('iframe').getBoundingClientRect();
                      return {w:a.width,h:a.height,x:a.x,right:a.right,frame:[b.x,b.y,b.width,b.height],overflow:document.documentElement.scrollWidth>innerWidth,
                        ready:document.querySelector('.reference-viewport').dataset.ready,pages:document.querySelectorAll('iframe').length,
                        buttons:document.querySelectorAll('button').length,links:[...document.querySelectorAll('.mode-links a')].map(e=>e.getAttribute('href'))}}''')
                    assert not outer['overflow'] and outer['pages']==1 and outer['buttons']==0
                    assert outer['x']>=0 and outer['right']<=width and abs(outer['w']/outer['h']-16/9)<.002
                    assert abs(outer['w']-outer['frame'][2])<1 and abs(outer['h']-outer['frame'][3])<1
                    math_result=technical(frame)
                    assert not errors and not failed,(errors,failed)
                    output=EVIDENCE/f'{mode}-{width}x{height}.png'
                    if mode=='scroll':
                        page.evaluate('window.scrollTo(0,document.documentElement.scrollHeight)')
                        end=page.locator('.mode-status').bounding_box()
                        assert end and end['y']+end['height']<=height+1
                        page.evaluate('window.scrollTo(0,0)')
                    else:
                        assert outer['frame'][1]>=44 and outer['frame'][1]+outer['frame'][3]<=height-44+1
                    page.screenshot(path=str(output),full_page=mode=='scroll')
                    if width==1600:page.screenshot(path=str(CASE/'previews'/('slide.png' if mode=='slides' else 'scroll.png')))
                    report['cases'].append(dict(mode=mode,viewport=[width,height],fonts=audit,ui_fonts=ui,geometry=geometry,mode_identity=identity,outer=outer,math=math_result,console_errors=errors,request_failures=failed,evidence=str(output)))
                    page.close()
            # Mode round-trip + reload + keyboard activation, no hidden extra pages.
            page=browser.new_page(viewport={'width':1280,'height':720})
            page.goto(url+'scroll.html');page.wait_for_selector('[data-ready=true]')
            page.get_by_role('link',name='Slide',exact=True).focus();page.keyboard.press('Enter')
            page.wait_for_url('**/slides.html');page.wait_for_selector('[data-ready=true]')
            for key in ('ArrowRight','PageDown','End','Home'):
                page.keyboard.press(key)
            assert page.locator('iframe').count()==1
            page.reload();page.wait_for_selector('[data-ready=true]')
            page.get_by_role('link',name='Scroll',exact=True).click();page.wait_for_selector('[data-ready=true]')
            assert page.url.endswith('scroll.html')
            page.close()
            # Broken script must show a failure, never a successful empty preview.
            page=browser.new_page()
            page.route('**/gradient-descent.js',lambda route:route.abort())
            page.goto(url+'slides.html')
            page.wait_for_selector('[data-ready=error]',timeout=15000)
            assert '불러오지 못했습니다' in page.locator('.frame-status').text_content()
            report['behavior']={'mode_round_trip':True,'keyboard_links':True,'reload':True,'single_page_boundary':True,'script_failure_message':True}
            browser.close()
    finally:
        server.shutdown();server.server_close()
    # The pinned baseline retains its contributor guide. The current guide is
    # checked by check_documentation.py, independently of this rendering trial.
    paths=['DESIGN_SYSTEM.md','docs/DESIGN_COMPONENT_RECIPES.md','docs/REFERENCE_PAGE_SPECS.md']
    paths += subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'templates/html'],cwd=ROOT,text=True).splitlines()
    heading_paths={'templates/html/comparison-reference.css','templates/html/interactive.html','templates/html/experiment.html','templates/html/executive-summary.html','templates/html/architecture.html','templates/html/concept.html'}
    heading_scope=json.loads((ROOT/'previews/heading-review/change-scope.json').read_text())
    assert heading_scope['baseline']=='a5ea4b64f2df6945f0f40eb88de99179a190dc3b'
    documented_paths={'DESIGN_SYSTEM.md','docs/DESIGN_COMPONENT_RECIPES.md','docs/REFERENCE_PAGE_SPECS.md'}
    changed=[];heading_changes=[];documentation_changes=[]
    for path in paths:
        old=subprocess.check_output(['git','show',f'{BASE}:{path}'],cwd=ROOT)
        # Compare historical approval against exact checked documentation migrations.
        current_digest = hashlib.sha256(preserved_body(path, (ROOT/path).read_bytes())).hexdigest() if path in documented_paths else digest(ROOT/path)
        if hashlib.sha256(old).hexdigest()!=current_digest:
            if path in heading_paths:
                expected=heading_scope['changes'][path]
                before=subprocess.check_output(['git','show',f"{heading_scope['baseline']}:{path}"],cwd=ROOT)
                assert hashlib.sha256(before).hexdigest()==expected['before_sha256']
                assert digest(ROOT/path)==expected['after_sha256']
                heading_changes.append(path)
            elif path in documented_paths:
                approval=heading_scope['documentation_approval']
                assert approval['user_approved'] and approval['baseline']=='ce840a68b423ae7508381dc2745e3e7e12ebd41a'
                expected=heading_scope['documentation_changes'][path]
                before=subprocess.check_output(['git','show',f"{approval['baseline']}:{path}"],cwd=ROOT)
                assert hashlib.sha256(before).hexdigest()==expected['before_sha256']==hashlib.sha256(old).hexdigest()
                assert current_digest==expected['after_sha256']
                documentation_changes.append(path)
            else:changed.append(path)
    assert not changed,changed
    report['canonical_sources_unchanged']=not heading_changes and not documentation_changes
    report['authorized_heading_preview_changes']=heading_changes
    report['authorized_documentation_changes']=documentation_changes
    report['heading_review_status']=heading_scope['status']
    report['other_canonical_sources_unchanged']=True
    report['new_shared_axis_module']='templates/html/graph-annotations.js'
    report['intentional_common_rule_change']='Axis-title contract plus user-approved heading roles/owned-card documentation; exact SHA exceptions only'
    source_paths=[p for p in CASE.iterdir() if p.suffix in ('.html','.css','.js')]+[Path(__file__),ROOT/'templates/html/styles.css',ROOT/'templates/html/reference-layout.css',ROOT/'templates/html/math-typography.css',ROOT/'scripts/reference_validation.py',ROOT/'templates/html/graph-annotations.js']
    report['source_sha256']={str(p.relative_to(ROOT)):digest(p) for p in source_paths}
    report['font_sha256']={str(p.relative_to(ROOT)):digest(p) for p in (ROOT/'templates/html/assets/fonts').rglob('*.woff2')}
    report['design_sha256']=digest(CASE/'DESIGN.md')
    report['preview_sha256']={p.name:digest(p) for p in (CASE/'previews').glob('*.png')}
    report.update(status='passed',created_utc=datetime.now(timezone.utc).isoformat())
    (CASE/'previews/validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print('PASS: independent mathematics, actual fonts, geometry, PC4 x two modes (8 screens), failure handling; scoped heading preview changes recorded')

if __name__=='__main__':
    main()
