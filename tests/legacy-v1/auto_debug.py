import base64, json, os, sys
from playwright.sync_api import sync_playwright
ROOT='/workspace/texto-no-traco'; PHOTO='/workspace/referencias/webdiet/foto-prato-teste.jpg'
fmt=sys.argv[1] if len(sys.argv)>1 else 'post'
with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--no-sandbox'])
    page=br.new_context(viewport={'width':390,'height':844},device_scale_factor=1).new_page()
    errs=[]; page.on('pageerror',lambda e:errs.append(str(e)))
    page.goto('file://'+ROOT+'/index.html#texto'); page.wait_for_selector('#cv')
    page.click(f'[data-f={fmt}]')
    page.set_input_files('#file',PHOTO); page.wait_for_timeout(800)
    page.click('[data-tab=texto]'); page.fill('#text','Comida de verdade, feita com calma.')
    page.click('[data-tab=fundo]')
    page.dispatch_event('#bAuto','click'); page.wait_for_timeout(1500)
    info=page.evaluate("""()=>{const A=__tnt.getAuto(); if(!A) return null; const s=A.s;
      const c=document.createElement('canvas'); c.width=s.sw;c.height=s.sh; const x=c.getContext('2d'); const im=x.createImageData(s.sw,s.sh);
      for(let i=0;i<s.sw*s.sh;i++){const v=A.cl.mask[i]?255:0; const d=Math.min(255,A.sal.dist[i]*3); im.data[4*i]=v;im.data[4*i+1]=d;im.data[4*i+2]=0;im.data[4*i+3]=255}
      x.putImageData(im,0,0);
      return {area:A.cl.area, thr:A.sal.thr, bgc:A.sal.bgClusters, ell:A.ell, shape:A.shape, cands:A.cands.map(c=>({id:c.id,label:c.label,n:c.pts.length,closed:c.closed})), sel:A.sel, mask:c.toDataURL(), st:{size:__tnt.state.size,color:__tnt.state.color,repeat:__tnt.state.repeat,strokes:__tnt.state.strokes.length,shadow:__tnt.state.shadow}}}""")
    if info:
        open('/tmp/mask_%s.png'%fmt,'wb').write(base64.b64decode(info.pop('mask').split(',')[1]))
    print(json.dumps(info,indent=1)); print(errs)
    data=page.evaluate("async()=>{const b=await __tnt.renderPNG();const a=new Uint8Array(await b.arrayBuffer());let s='';for(let i=0;i<a.length;i+=0x8000)s+=String.fromCharCode.apply(null,a.subarray(i,i+0x8000));return btoa(s)}")
    open('/tmp/auto_%s.png'%fmt,'wb').write(base64.b64decode(data))
    page.screenshot(path='/tmp/auto_ui_%s.png'%fmt)
    br.close()
