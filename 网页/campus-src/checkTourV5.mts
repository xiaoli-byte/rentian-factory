/** node 网页/campus-src/checkTourV5.mts <V5 或 V6 ZIP> [--browser]
 * 默认运行资源检查。交互测试另需 Windows/macOS Chrome 与 Python playwright。
 */
import {execFileSync} from 'node:child_process';
import path from 'node:path';
const test=String.raw`
import base64,gzip,io,json,re,struct,sys,zipfile
from pathlib import Path
with zipfile.ZipFile(sys.argv[1]) as z:
    assert z.testzip() is None
    html=z.read("index.html")
def data(key):
    k=('id="'+key+'">').encode()
    offset=html.index(k)+len(k)
    return base64.b64decode(html[offset:html.index(b'</script>',offset)],validate=True)
def glb(key):
    raw=gzip.decompress(data(key))
    assert struct.unpack('<4sII',raw[:12])==(b'glTF',2,len(raw)),key
    obj=json.loads(raw[20:20+struct.unpack('<I',raw[12:16])[0]])
    assert len(obj['meshes'])>0,key
    assert all('uri' not in buf for buf in obj['buffers']),key
for k in ('asis','eco','s1','s2','s3'):glb('model/'+k+'.json')
for k in ('26-2F','26-3F','28-2F','28-3F'):
    glb('floors/'+k+'.json');glb('v5-'+k)
for k in ('press','dual','oht','agv','crane','initial'):glb('v5-'+k)
assert len(json.loads(gzip.decompress(data('v5-caps'))))==23
for i in range(1,24):assert data('v5-pic'+str(i))[:2]==bytes([255,216])
print('OK: 19 GLB / 23 renders')
if '--browser' not in sys.argv:sys.exit(0)
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
import threading
from playwright.sync_api import sync_playwright
class Route(BaseHTTPRequestHandler):
    def do_GET(self):
        if 'favicon' in self.path:self.send_response(204);self.end_headers();return
        self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Content-Length',str(len(html)));self.end_headers();self.wfile.write(html)
with ThreadingHTTPServer(('127.0.0.1',0),Route) as server, sync_playwright() as pw:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(channel='chrome',headless=True,args=['--enable-unsafe-swiftshader'])
    p=browser.new_page(viewport={'width':1180,'height':740})
    p.set_default_timeout(50000)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.on('console',lambda m:errors.append(m.text[:700]) if m.type=='error' else None)
    p.goto('http://127.0.0.1:'+str(server.server_port)+'/',wait_until='domcontentloaded')
    def click(sel):p.locator(sel).first.click()
    def view(name):
        p.wait_for_function('s=>document.body.dataset.shot===s',arg=name)
        assert not errors,errors
    def go(name):
        key='shot' if name in 'site gate press warehouse sewing production packing office'.split() else 'jump'
        click('[data-'+key+'="'+name+'"]');view(name)
    study='三维漫游 V6.1'.encode() in html
    if study:
        view('observation')
        def count_panes(expected):
            click(f'[data-panes="{expected}"]')
            assert p.evaluate("""() => {
              const root=__c.scene.getObjectByName('26栋1F_东侧观察窗方案');
              let total=0;
              root.traverseVisible(o=>{if(o.name==='观察窗玻璃')total+=o.count});
              return total;
            }""")==expected
        assert p.locator('[data-panes="7"]').get_attribute('aria-pressed')=='true'
        for n in [0,2,7]:count_panes(n)
        go('windowFeed');go('windowStore');go('windowDetail')
        click('#doc-interface')
        p.wait_for_function("!document.body.classList.contains('doc')")
        count_panes(2)
        click('#doc-back');view('windowDetail')
        assert p.locator('[data-panes="2"]').get_attribute('aria-pressed')=='true'
        count_panes(7)
        go('site')
        assert p.locator('#compare61').is_hidden()
        print('OK: 0 / 2 / 7 new windows in the same wall, tour and floor views')
    view('site')
    click('[data-zone=press]');view('press')
    go('dual')
    before=p.evaluate('__c.cam.position.toArray()')
    click('[data-jump=inspect]')
    frame=p.frame_locator('iframe')
    frame.locator('body[data-model=dual]').wait_for()
    frame.locator('#parts').click()
    assert '射台' in frame.locator('#dialog').inner_text()
    click('#return5')
    assert p.evaluate('__c.cam.position.toArray().every((a,i)=>Math.abs(a-'+str(before)+'[i])<.001)')
    for k in 'bridge warehouse dock racks agv sewing thread rail26 oht rail28 production trial test office packing belt line site gate south'.split():go(k)
    count=26 if study else 22
    if '三维漫游 V6'.encode() in html:
        assert p.locator('#doc-level').inner_text()==('V6.1' if study else 'V6')
        menu=p.locator('#details6')
        assert menu.locator('option').count()==(13 if study else 9)
        for name in 'entrance fenestration inside cassette linear hardware conveyor lift'.split():
            menu.select_option(value=name);view(name)
            assert p.locator('#heading5').inner_text().strip()
            assert p.evaluate('__c.cam.position.toArray().every(Number.isFinite)')
            count+=1
        click('#doc-interface')
        p.wait_for_function("!document.body.classList.contains('doc')")
        click('#doc-back');view('lift')
        p.set_viewport_size({'width':390,'height':844})
        go('site')
        assert p.locator('.doc-tools').evaluate("""el=>[...el.children].every(
          e=>e.getBoundingClientRect().left>=0 && e.getBoundingClientRect().right<=innerWidth+1)""")
        menu.select_option(value='cassette');view('cassette')
        assert p.locator('#tools5').evaluate('el=>el.getBoundingClientRect().bottom<innerHeight*.30')
        if study:
            menu.select_option(value='observation');view('observation')
            assert p.locator('#compare61').evaluate('el=>el.getBoundingClientRect().right<=innerWidth')
        print('OK: V6 details / layer return / portrait')
    assert not errors,errors
    browser.close();server.shutdown()
    print('OK:',count,'views / inspection / return')
`;
const file=process.argv[2] || path.join(import.meta.dirname,'../稔田厂区_整厂三维漫游V5.zip');
execFileSync('python',['-X','utf8','-c',test,path.resolve(file),...process.argv.slice(3)],{stdio:'inherit'});
