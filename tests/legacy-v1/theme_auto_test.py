import base64, json, os, sys, math
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
OUT=os.path.join(ROOT,'samples'); os.makedirs(OUT,exist_ok=True)
PHOTO='/workspace/referencias/webdiet/foto-prato-teste.jpg'
errs=[]; results={}
def png(page,name):
    data=page.evaluate("async()=>{const b=await __tnt.renderPNG();const a=new Uint8Array(await b.arrayBuffer());let s='';for(let i=0;i<a.length;i+=0x8000)s+=String.fromCharCode.apply(null,a.subarray(i,i+0x8000));return btoa(s)}")
    open(os.path.join(OUT,name),'wb').write(base64.b64decode(data)); return os.path.join(OUT,name)
def setr(page,id,v): page.evaluate("([id,v])=>{const s=document.getElementById(id);s.value=v;s.dispatchEvent(new Event('input'))}",[id,v])
with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--no-sandbox'])
    ctx=br.new_context(viewport={'width':390,'height':844},device_scale_factor=2)
    page=ctx.new_page()
    page.on('pageerror',lambda e:errs.append(str(e)))
    page.on('console',lambda m: errs.append('console.error: '+m.text) if m.type=='error' and 'fonts.g' not in m.text and 'ERR_' not in m.text and 'Failed to load resource' not in m.text else None)
    page.goto('file://'+os.path.join(ROOT,'index.html')+'#texto'); page.wait_for_selector('#cv'); page.wait_for_timeout(500); page.evaluate("document.querySelector('[data-tab=fundo]').click()")
    results['badge']=page.inner_text('#badge')
    # ---- tema WebDiet (marca): variantes, logo embutido, arroba
    page.click('[data-f=post]')
    page.dispatch_event('#theme [data-t=webdiet]','click'); page.wait_for_timeout(400)
    page.dispatch_event('#wdLay [data-y=limpo]','click'); page.wait_for_timeout(300)
    results['theme_state']=page.evaluate("(({theme,wdVariant,layout,mode,font,frame,bgStyle,color,bgColor,accent,logoOn,logoMode,signature,handle})=>({theme,wdVariant,layout,mode,font,frame,bgStyle,color,bgColor,accent,logoOn,logoMode,signature,handle}))(__tnt.state)")
    page.click('[data-tab=texto]')
    REF='Qual seu plano para os *próximos* meses?'; SIL='A gente escreve o que o *silêncio* não diz.'
    def go(fmt):
        page.click('[data-tab=fundo]'); page.click(f'[data-f={fmt}]'); page.wait_for_timeout(300); page.click('[data-tab=texto]')
    page.fill('#text',REF); page.wait_for_timeout(500)
    results['grafite_post_ref']=png(page,'webdiet-post-grafite-ref.png')
    page.screenshot(path='/tmp/tnt-ui-webdiet.png',full_page=False)
    page.fill('#text',SIL); page.wait_for_timeout(300)
    results['grafite_post_sil']=png(page,'webdiet-post-grafite-silencio.png')
    go('story')
    results['grafite_story_sil']=png(page,'webdiet-story-grafite-silencio.png')
    page.fill('#text',REF); results['grafite_story_ref']=png(page,'webdiet-story-grafite-ref.png')
    go('post')
    for v,txt in (('lima','É verdade, *Nutri:* a rotina exige muitas decisões diárias!'),('verde','Então, que tal *3 meses* para botar isso em prática?'),('claro','Há *8 anos* com você, Nutri!')):
        page.click('[data-tab=fundo]'); page.dispatch_event(f'#wdVar [data-v={v}]','click'); page.click('[data-tab=texto]'); page.fill('#text',txt); page.wait_for_timeout(400)
        results[v+'_post']=png(page,f'webdiet-post-{v}.png')
    page.click('[data-tab=fundo]'); page.dispatch_event('#wdVar [data-v=lima]','click'); go('story'); page.fill('#text',SIL)
    results['lima_story']=png(page,'webdiet-story-lima.png')
    # logo trocado (upload) e voltar
    page.set_input_files('#logoFile','/workspace/referencias/webdiet/logo-320q.png'); page.wait_for_timeout(500)
    results['custom_logo_set']=page.evaluate("!!localStorage.getItem('tnt.project.v1.logo')")
    page.dispatch_event('#bLogoReset','click'); page.wait_for_timeout(200)
    results['custom_logo_reset']=page.evaluate("!localStorage.getItem('tnt.project.v1.logo')")
    # cor lisa (já renderizada acima) + foto de teste em cada layout
    page.click('[data-tab=fundo]'); page.dispatch_event('#wdVar [data-v=grafite]','click'); go('post')
    page.click('[data-tab=texto]'); page.fill('#text','Comida de verdade, feita com *calma*.'); page.wait_for_timeout(200)
    page.click('[data-tab=fundo]'); page.set_input_files('#file',PHOTO); page.wait_for_timeout(800)
    for lay in ('sobre','cartao','faixa','limpo'):
        page.dispatch_event(f'#wdLay [data-y={lay}]','click'); page.wait_for_timeout(400)
        results['foto_'+lay]=png(page,f'webdiet-foto-{lay}.png')
        results['foto_'+lay+'_state']=page.evaluate("(({layout,font,color,bgColor,logoOn,mode,frame})=>({layout,font,color,bgColor,logoOn,mode,frame}))(__tnt.state)")
    # auto-contorno no tema WebDiet (fonte e cor do tema)
    page.dispatch_event('#wdLay [data-y=sobre]','click')
    page.click('[data-tab=texto]'); page.fill('#text','Comida de verdade, feita com calma.')
    page.click('[data-tab=fundo]'); page.dispatch_event('#bAuto','click'); page.wait_for_timeout(1800)
    info=page.evaluate("(()=>{const A=__tnt.getAuto();return A?{shape:A.shape,cands:A.cands.map(c=>c.id),area:+A.cl.area.toFixed(3)}:null})()")
    results['wd_auto_post']=info
    if info:
        cid=info['cands'][0]
        page.dispatch_event(f'.acchip[data-id={cid}]','click'); page.wait_for_timeout(300)
        results['wd_auto_post_file']=png(page,'webdiet-foto-auto-post.png')
        results['wd_auto_post_st']=page.evaluate("(({font,color,mode,size})=>({font,color,mode,size:Math.round(size)}))(__tnt.state)")
    page.click('[data-f=story]'); page.wait_for_timeout(300)
    page.dispatch_event('#bClear','click'); page.dispatch_event('#bClear','click')
    page.set_input_files('#file',PHOTO); page.wait_for_timeout(800)
    page.click('[data-tab=texto]'); page.fill('#text','Comida de verdade, feita com calma.')
    page.click('[data-tab=fundo]'); page.dispatch_event('#bAuto','click'); page.wait_for_timeout(1800)
    info2=page.evaluate("(()=>{const A=__tnt.getAuto();return A?{cands:A.cands.map(c=>c.id)}:null})()")
    results['wd_auto_story']=info2
    if info2 and info2['cands']:
        page.dispatch_event(f".acchip[data-id={info2['cands'][0]}]",'click'); page.wait_for_timeout(300)
        results['wd_auto_story_file']=png(page,'webdiet-foto-auto-story.png')
    # troca de tema inverte a identidade inteira
    page.dispatch_event('#bNoImg','click'); page.wait_for_timeout(200)
    page.dispatch_event('#theme [data-t=nanquim]','click'); page.wait_for_timeout(300)
    results['nanquim_state']=page.evaluate("(({theme,mode,font,frame,color,bgColor,logoOn,signature,handle})=>({theme,mode,font,frame,color,bgColor,logoOn,signature,handle}))(__tnt.state)")
    results['nanquim_png']=png(page,'nanquim-tema-vazio.png')
    # curva por cima do tema WebDiet
    page.dispatch_event('#theme [data-t=webdiet]','click'); page.click('[data-tab=fundo]'); page.dispatch_event('#wdVar [data-v=grafite]','click'); go('post')
    page.dispatch_event('#tmode [data-m=curve]','click')
    page.fill('#text','A gente escreve o que o silêncio não diz.')
    box=page.locator('#cv').bounding_box()
    def ab(p): return (box['x']+p[0]*box['width']/1080, box['y']+p[1]*box['height']/1350)
    pts=[(120+840*t/60, 760+160*math.sin(t/60*math.pi*1.6)-t*3) for t in range(61)]
    x,y=ab(pts[0]); page.mouse.move(x,y); page.mouse.down()
    for p in pts[1:]:
        x,y=ab(p); page.mouse.move(x,y)
    page.mouse.up(); page.wait_for_timeout(300)
    page.evaluate("()=>{const s=document.getElementById('size');s.value=64;s.dispatchEvent(new Event('input'))}")
    results['curve_on_theme']=png(page,'webdiet-post-curva.png')
    results['strokes']=page.evaluate("__tnt.state.strokes.length")
    # ---- Auto-contorno na foto de teste (prato)
    PHOTO='/workspace/referencias/webdiet/foto-prato-teste.jpg'
    page.dispatch_event('#theme [data-t=nanquim]','click')
    for fmt in ('post','story'):
        page.click('[data-tab=fundo]'); page.click(f'[data-f={fmt}]'); page.wait_for_timeout(200)
        page.dispatch_event('#bClear','click'); page.dispatch_event('#bClear','click')
        page.set_input_files('#file',PHOTO); page.wait_for_timeout(800)
        page.click('[data-tab=texto]'); page.fill('#text','Comida de verdade, feita com calma.')
        page.click('[data-tab=fundo]'); page.dispatch_event('#bAuto','click'); page.wait_for_timeout(1800)
        info=page.evaluate("(()=>{const A=__tnt.getAuto();return A?{shape:A.shape,cands:A.cands.map(c=>c.id),area:+A.cl.area.toFixed(3),solidity:+A.solidity.toFixed(2),ell:!!A.ell}:null})()")
        results['auto_'+fmt]=info
        if not info: continue
        for cid in info['cands']:
            page.dispatch_event(f'.acchip[data-id={cid}]','click'); page.wait_for_timeout(250)
            st=page.evaluate("(({size,color,shadow,repeat})=>({size:Math.round(size),color,shadow,repeat}))(__tnt.state)")
            results[f'auto_{fmt}_{cid}']={'file':png(page,f'auto-{fmt}-{cid}.png'),**st}
        page.screenshot(path=os.path.join(OUT,f'auto-ui-{fmt}.png'))
    # a margem muda o contorno ao vivo; animação do traço automático
    page.evaluate("()=>{const s=document.getElementById('acMargin');s.value=70;s.dispatchEvent(new Event('input'))}"); page.wait_for_timeout(500)
    results['auto_margin_strokes']=page.evaluate("__tnt.state.strokes.length")
    page.click('[data-tab=animar]'); page.evaluate("()=>{const s=document.getElementById('dur');s.value=4;s.dispatchEvent(new Event('input'))}"); page.dispatch_event('#qual [data-q="720"]','click')
    page.dispatch_event('#amode [data-m=write]','click'); page.dispatch_event('#bRec','click'); page.wait_for_selector('#sheet.on',timeout=25000)
    results['auto_video_size']=page.evaluate("document.querySelector('#pv video')?1:0"); page.click('#sClose')
    page.dispatch_event('#bUndo','click'); results['auto_undo_strokes']=page.evaluate("__tnt.state.strokes.length")
    results['js_errors']=errs
    br.close()
print(json.dumps(results,indent=1,ensure_ascii=False))
