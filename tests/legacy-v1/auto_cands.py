import base64, sys
from playwright.sync_api import sync_playwright
ROOT='/workspace/texto-no-traco'; PHOTO='/workspace/referencias/webdiet/foto-prato-teste.jpg'
fmt=sys.argv[1]; tag=sys.argv[2]
with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--no-sandbox'])
    page=br.new_context(viewport={'width':390,'height':844}).new_page()
    page.goto('file://'+ROOT+'/index.html#texto'); page.wait_for_selector('#cv')
    page.click(f'[data-f={fmt}]'); page.set_input_files('#file',PHOTO); page.wait_for_timeout(800)
    page.click('[data-tab=texto]'); page.fill('#text','Comida de verdade, feita com calma.'); page.click('[data-tab=fundo]')
    page.dispatch_event('#bAuto','click'); page.wait_for_timeout(1500)
    ids=page.evaluate("__tnt.getAuto().cands.map(c=>c.id)"); print(ids)
    for shape in (['convex']):
      page.dispatch_event(f'#acShape [data-s={shape}]','click'); page.wait_for_timeout(300)
      for i in ids:
        if page.locator(f'.acchip[data-id={i}]').count()==0: continue
        page.dispatch_event(f'.acchip[data-id={i}]','click'); page.wait_for_timeout(200)
        d=page.evaluate("async()=>{const b=await __tnt.renderPNG();const a=new Uint8Array(await b.arrayBuffer());let s='';for(let i=0;i<a.length;i+=0x8000)s+=String.fromCharCode.apply(null,a.subarray(i,i+0x8000));return btoa(s)}")
        open(f'/tmp/c_{tag}_{fmt}_{shape}_{i}.png','wb').write(base64.b64decode(d))
    br.close()
