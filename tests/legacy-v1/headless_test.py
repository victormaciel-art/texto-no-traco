import base64, json, sys, os, subprocess
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
OUT=os.path.join(ROOT,'samples'); os.makedirs(OUT,exist_ok=True)
errs=[]; results={}

def curve(cx,cy,n=70,kind='wave',w=300,h=120):
    pts=[]
    import math
    for i in range(n):
        t=i/(n-1)
        if kind=='wave': pts.append((cx-w+2*w*t, cy+h*math.sin(t*math.pi*2.2)*(1-0.3*t)))
        else: pts.append((cx-w*math.cos(t*3.6)*1.0*(1-.35*t), cy-h*2+ t*h*3.4 + 40*math.sin(t*7)))
    return pts

def stroke(page, pts):
    box=page.locator('#cv').bounding_box()
    # coordenadas relativas ao canvas exibido
    def abs_(p): return (box['x']+p[0]*box['width']/PW, box['y']+p[1]*box['height']/PH)
    x,y=abs_(pts[0]); page.mouse.move(x,y); page.mouse.down()
    for p in pts[1:]:
        x,y=abs_(p); page.mouse.move(x,y)
    page.mouse.up()

def png(page, name):
    data=page.evaluate("async()=>{const b=await __tnt.renderPNG();const a=new Uint8Array(await b.arrayBuffer());let s='';for(let i=0;i<a.length;i+=0x8000)s+=String.fromCharCode.apply(null,a.subarray(i,i+0x8000));return btoa(s)}")
    open(os.path.join(OUT,name),'wb').write(base64.b64decode(data))

with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
    ctx=br.new_context(viewport={'width':390,'height':844},device_scale_factor=2,has_touch=False)
    page=ctx.new_page()
    page.on('pageerror',lambda e:errs.append(str(e)))
    page.on('console',lambda m: errs.append('console.error: '+m.text) if m.type=='error' and 'fonts.g' not in m.text and 'ERR_' not in m.text and 'Failed to load resource' not in m.text else None)
    page.goto('file://'+os.path.join(ROOT,'index.html')+'#texto'); page.wait_for_selector('#cv'); page.evaluate("document.querySelector('[data-tab=fundo]').click()")
    page.wait_for_selector('#cv')
    page.evaluate("__tnt.applyTheme('nanquim')"); page.wait_for_timeout(300)  # v1.4: o app abre em WebDiet; estes exemplos são do tema Nanquim
    results['badge']=page.inner_text('#badge')
    # --- amostra 1: creme + manuscrita, curva em onda, 1080x1350
    page.click('[data-f=post]'); PW,PH=1080,1350
    page.click('[data-tab=texto]')
    page.fill('#text','a gente escreve o que o silêncio não dá conta')
    page.dispatch_event('.chip[data-id=caveat]','click')
    page.click('[data-tab=estilo]')
    page.evaluate("()=>{const s=document.getElementById('size');s.value=110;s.dispatchEvent(new Event('input'))}")
    page.dispatch_event('#sig','click')
    page.wait_for_timeout(600)
    stroke(page, curve(540,640,80,'wave',400,170))
    page.wait_for_timeout(300)
    results['strokes1']=page.evaluate("__tnt.state.strokes.length")
    png(page,'01-creme-manuscrita-onda.png')
    page.screenshot(path=os.path.join(OUT,'00-ui-iphone.png'))
    # persistência
    page.wait_for_timeout(500)
    page.reload(); page.wait_for_selector('#cv'); page.wait_for_timeout(500)
    results['persist_strokes']=page.evaluate("__tnt.state.strokes.length")
    results['persist_text']=page.evaluate("__tnt.state.text")
    # --- amostra 2: foto, story, serifa itálica branca com sombra, 2 traços
    page.set_input_files('#file',os.path.join(HERE,'photo-sintetica.jpg')); page.wait_for_timeout(800)
    page.click('[data-tab=fundo]'); page.click('[data-f=story]'); PW,PH=1080,1920
    page.click('[data-tab=texto]'); page.fill('#text','o tempo é o desenho que a mão esquece')
    page.dispatch_event('.chip[data-id=playfair]','click')
    page.click('[data-tab=estilo]')
    page.dispatch_event('#colSw button[data-c="#FFFFFF"]','click'); page.dispatch_event('#shadow','click')
    page.evaluate("()=>{const s=document.getElementById('size');s.value=84;s.dispatchEvent(new Event('input'))}")
    page.dispatch_event('#bClear','click'); page.dispatch_event('#bClear','click')
    page.wait_for_timeout(600)
    stroke(page, curve(540,760,80,'s',330,150))
    stroke(page, curve(540,1280,60,'wave',380,90))
    page.wait_for_timeout(300)
    results['strokes2']=page.evaluate("__tnt.state.strokes.length")
    png(page,'02-foto-serifa-branca.png')
    # --- amostra 3: bebas vermelha, passada única, creme
    page.click('[data-tab=fundo]'); page.click('[data-f=square]'); PW,PH=1080,1080
    page.dispatch_event('#bNoImg','click')
    page.click('[data-tab=texto]'); page.fill('#text','pausa'); page.dispatch_event('.chip[data-id=bebas]','click'); page.dispatch_event('#repeat','click')
    page.click('[data-tab=estilo]'); page.dispatch_event('#colSw button[data-c="#C8102E"]','click'); page.dispatch_event('#shadow','click')
    page.evaluate("()=>{const s=document.getElementById('size');s.value=150;s.dispatchEvent(new Event('input'));const p=document.getElementById('spacing');p.value=22;p.dispatchEvent(new Event('input'))}")
    page.dispatch_event('#bClear','click'); page.dispatch_event('#bClear','click'); page.wait_for_timeout(500)
    stroke(page, curve(540,540,70,'wave',420,60))
    page.wait_for_timeout(300)
    png(page,'03-creme-bebas-vermelho-passada-unica.png')
    # --- easter egg
    page.click('[data-tab=texto]'); page.fill('#text',''); page.type('#text','martela'); page.wait_for_timeout(200)
    results['egg_text_cleared']=page.input_value('#text')==''
    # --- vídeo
    page.fill('#text','a gente escreve o que o silêncio não dá conta'); page.dispatch_event('#repeat','click'); page.dispatch_event('.chip[data-id=belle]','click')
    page.click('[data-tab=animar]')
    page.evaluate("()=>{const s=document.getElementById('dur');s.value=4;s.dispatchEvent(new Event('input'))}")
    page.dispatch_event('#qual [data-q="720"]','click')
    results['mime']=page.evaluate("__tnt.pickMime()")
    for mode in ('write','flow'):
        page.dispatch_event(f'#amode [data-m={mode}]','click')
        page.dispatch_event('#bRec','click')
        page.wait_for_selector('#sheet.on',timeout=20000)
        info=page.evaluate("async()=>{const v=document.querySelector('#pv video');const r=await fetch(v.src);const b=await r.blob();const a=new Uint8Array(await b.arrayBuffer());let s='';for(let i=0;i<a.length;i+=0x8000)s+=String.fromCharCode.apply(null,a.subarray(i,i+0x8000));return {type:b.type,size:b.size,b64:btoa(s),name:document.getElementById('sDl').download}}")
        ext=info['name'].split('.')[-1]
        fn=f'/tmp/tnt-anim-{mode}.{ext}'; open(fn,'wb').write(base64.b64decode(info['b64']))
        results['video_'+mode]={'type':info['type'],'size':info['size'],'file':fn}
        page.click('#sClose')
    page.screenshot(path='/tmp/tnt-ui-animar.png')
    br.close()
results['js_errors']=errs
print(json.dumps(results,indent=1,ensure_ascii=False))
