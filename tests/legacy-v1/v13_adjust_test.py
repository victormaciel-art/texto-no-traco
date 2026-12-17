# v1.3: auto-contorno liso + ajuste manual (alças, controles, desfazer, reajustar, persistência, exportação)
import base64, json, os, sys, math
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
OUT=os.path.join(ROOT,'samples'); os.makedirs(OUT,exist_ok=True)
PHOTO='/workspace/referencias/webdiet/foto-prato-teste.jpg'; ROUND='/workspace/referencias/webdiet/foto-prato-redondo.jpg'
TXT='Comida de verdade, feita com calma.'
errs=[]; R={}; fails=[]
def check(name,cond,info=''):
    R[name]=info if info!='' else bool(cond)
    if not cond: fails.append(f'{name}: {info}')
def png(page,name):
    data=page.evaluate("async()=>{const b=await __tnt.renderPNG();const a=new Uint8Array(await b.arrayBuffer());let s='';for(let i=0;i<a.length;i+=0x8000)s+=String.fromCharCode.apply(null,a.subarray(i,i+0x8000));return btoa(s)}")
    open(os.path.join(OUT,name),'wb').write(base64.b64decode(data)); return 'samples/'+name
# métricas da curva do texto: salto de ângulo entre glifos vizinhos e 2ª diferença (zigue-zague)
METRICS="""()=>{const g=__tnt.debugGlyphs().pop(); if(!g) return null; const L=g.glyphs; const a=[],S=[];let prev=null,off=0;
 for(const q of L){let v=q.a+off; if(prev!==null){while(v-prev>Math.PI){off-=2*Math.PI;v-=2*Math.PI} while(v-prev<-Math.PI){off+=2*Math.PI;v+=2*Math.PI}} a.push(v);S.push(q.s);prev=v}
 const k=[],d1=[];for(let i=1;i<a.length;i++){k.push((a[i]-a[i-1])/Math.max(1e-6,S[i]-S[i-1]));d1.push((a[i]-a[i-1])*180/Math.PI)}
 const dev=[];for(let i=0;i<k.length;i++){let s=0,n=0;for(let j=Math.max(0,i-2);j<=Math.min(k.length-1,i+2);j++)if(j!==i){s+=k[j];n++} dev.push(k[i]-s/n)}
 const rms=x=>Math.sqrt(x.reduce((s,v)=>s+v*v,0)/Math.max(1,x.length));
 return {n:L.length,maxStep:Math.max(...d1.map(Math.abs)),kjit:rms(dev)*1000,kmax:Math.max(...k.map(Math.abs))*1000,size:__tnt.state.size,spacing:__tnt.state.spacing}}"""
def mouse_drag(page,fr,to,steps=8):
    box=page.locator('#cv').bounding_box(); W,H=page.evaluate("[__tnt.state.format==='story'?1080:1080, __tnt.state.format==='story'?1920:__tnt.state.format==='post'?1350:1080]")
    f=lambda p:(box['x']+p[0]*box['width']/W, box['y']+p[1]*box['height']/H)
    x,y=f(fr); page.mouse.move(x,y); page.mouse.down()
    for i in range(1,steps+1):
        t=i/steps; x,y=f((fr[0]+(to[0]-fr[0])*t, fr[1]+(to[1]-fr[1])*t)); page.mouse.move(x,y)
    page.mouse.up(); page.wait_for_timeout(120)
def setr(page,id,v): page.evaluate("([id,v])=>{const s=document.getElementById(id);s.value=v;s.dispatchEvent(new Event('input'));s.dispatchEvent(new Event('change'))}",[id,v])
def handles(page): return page.evaluate("__tnt.autoHandleList(__tnt.curAm())")
def setup(page,fmt,photo):
    page.click(f'[data-f={fmt}]'); page.dispatch_event('#theme [data-t=webdiet]','click'); page.wait_for_timeout(250)
    page.dispatch_event('#wdLay [data-y=sobre]','click'); page.click('[data-tab=texto]'); page.fill('#text',TXT)
    page.click('[data-tab=fundo]'); page.set_input_files('#file',photo); page.wait_for_timeout(800)
    page.dispatch_event('#bAuto','click'); page.wait_for_timeout(2000)
with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--no-sandbox'])
    ctx=br.new_context(viewport={'width':390,'height':844},device_scale_factor=2); page=ctx.new_page()
    page.on('pageerror',lambda e:errs.append(str(e)))
    page.on('console',lambda m: errs.append('console.error: '+m.text) if m.type=='error' and 'fonts.g' not in m.text and 'ERR_' not in m.text and 'Failed to load resource' not in m.text else None)
    page.goto('file://'+ROOT+'/index.html#texto'); page.wait_for_selector('#cv'); page.wait_for_timeout(500); page.evaluate("document.querySelector('[data-tab=fundo]').click()")
    check('badge',page.inner_text('#badge')=='v1.10',page.inner_text('#badge'))
    # ---------- auto sobre a foto real (post)
    setup(page,'post',PHOTO)
    info=page.evaluate("(()=>{const A=__tnt.getAuto(),am=__tnt.curAm();return {shape:A.shape,cands:A.cands.map(c=>c.id),ell:!!A.ell,nk:am.k.length,hist:am.hist.length}})()")
    check('auto_model',info['nk']==8 and info['shape']=='ellipse' and 'loop' in info['cands'],json.dumps(info))
    m=page.evaluate(METRICS); R['metrics_real_post']=m
    check('smooth_real_post',m and m['kjit']<0.35 and m['maxStep']<14,json.dumps(m))
    R['auto_post_png']=png(page,'webdiet-foto-auto-v13-post.png')
    page.screenshot(path='/tmp/v13/ui-post.png')
    # distância ao contorno: centro dos glifos = gap + 0,37*tamanho do objeto (elipse) — desvio pequeno
    dev=page.evaluate("""()=>{const A=__tnt.getAuto(),g=__tnt.debugGlyphs().pop().glyphs,e=A.ell,c=Math.cos(e.th),s=Math.sin(e.th);const ds=[];
      for(const q of g){let best=1e9;for(let i=0;i<720;i++){const t=i/720*2*Math.PI,x=e.a*Math.cos(t),y=e.b*Math.sin(t),X=e.cx+x*c-y*s,Y=e.cy+x*s+y*c;best=Math.min(best,Math.hypot(q.x-X,q.y-Y))} ds.push(best-0.37*__tnt.state.size-__tnt.state.acMargin)}
      const mean=ds.reduce((a,b)=>a+b,0)/ds.length;return {mean,sd:Math.sqrt(ds.reduce((a,b)=>a+(b-mean)**2,0)/ds.length),max:Math.max(...ds.map(Math.abs))}}""")
    check('gap_consistent',abs(dev['mean'])<6 and dev['sd']<6 and dev['max']<14,json.dumps(dev))
    # ---------- alças: existem, estão dentro da tela, arrastar muda a curva, desfazer restaura
    H=handles(page); check('handles_visible',len([h for h in H if h['t']=='k'])>=4 and any(h['t']=='m' for h in H),str(len(H)))
    before=page.evaluate("JSON.stringify(__tnt.curAm().k)"); raw0=page.evaluate("__tnt.state.strokes.at(-1).raw.length")
    k=[h for h in H if h['t']=='k'][1]
    mouse_drag(page,(k['x'],k['y']),(k['x']+10,k['y']+90))
    after=page.evaluate("JSON.stringify(__tnt.curAm().k)")
    st=page.evaluate("(()=>{const am=__tnt.curAm();return {edited:am.edited,hist:am.hist.length,strokes:__tnt.state.strokes.length}})()")
    check('drag_changes_curve',before!=after and st['edited'] and st['hist']==1 and st['strokes']==1,json.dumps(st))
    m2=page.evaluate(METRICS); check('smooth_after_drag',m2['kjit']<0.6,json.dumps(m2))
    page.dispatch_event('#bUndo','click'); page.wait_for_timeout(200)
    check('undo_restores',page.evaluate("JSON.stringify(__tnt.curAm().k)")==before)
    # arrasta de novo e usa Reajustar automático
    mouse_drag(page,(k['x'],k['y']),(k['x']-30,k['y']+60))
    page.click('[data-tab=fundo]'); page.dispatch_event('#bAcReset','click'); page.wait_for_timeout(300)
    check('reajustar_volta',page.evaluate("JSON.stringify(__tnt.curAm().k)")==before and not page.evaluate("__tnt.curAm().edited"))
    page.dispatch_event('#bUndo','click'); page.wait_for_timeout(200)  # desfaz o reajuste
    check('undo_reajuste',page.evaluate("JSON.stringify(__tnt.curAm().k)")!=before)
    page.dispatch_event('#bAcReset','click'); page.wait_for_timeout(300)
    # ---------- controles: posição, tamanho, espaçamento, distância
    s0=page.evaluate("[__tnt.state.size,__tnt.state.spacing,__tnt.state.strokes.at(-1).shift]")
    setr(page,'acSize',112); s1=page.evaluate("[__tnt.state.size,__tnt.state.spacing,__tnt.state.strokes.at(-1).shift]")
    check('slider_size',s1[0]>s0[0]*1.08,json.dumps([s0,s1]))
    setr(page,'acSp',9); s2=page.evaluate("[__tnt.state.size,__tnt.state.spacing]")
    check('slider_spacing',abs(s2[1]-0.09*s2[0])<0.6,json.dumps(s2))
    setr(page,'acPos',100); sh=page.evaluate("__tnt.state.strokes.at(-1).shift"); setr(page,'acPos',0); sh0=page.evaluate("__tnt.state.strokes.at(-1).shift")
    check('slider_pos',sh>=sh0,json.dumps([sh0,sh]))
    g0=page.evaluate("JSON.stringify(__tnt.curAm().k)"); setr(page,'acMargin',70)
    check('slider_gap',page.evaluate("JSON.stringify(__tnt.curAm().k)")!=g0)
    # desfaz tudo: cada ajuste é um passo
    n=page.evaluate("__tnt.curAm().hist.length"); R['hist_len']=n
    for i in range(n): page.dispatch_event('#bUndo','click'); page.wait_for_timeout(60)
    page.wait_for_timeout(200); check('undo_all',page.evaluate("(()=>{const a=__tnt.curAm();return a.hist.length===0&&a.sz===1&&a.sp===null&&a.pos===null&&__tnt.state.acMargin===30})()"))
    # ---------- amostra ajustada à mão (story): puxa o arco para acompanhar o aro e acerta o texto
    page.click('[data-tab=fundo]'); page.click('[data-f=story]'); page.wait_for_timeout(400)
    page.dispatch_event('#bNoImg','click'); page.set_input_files('#file',PHOTO); page.wait_for_timeout(800)
    page.dispatch_event('#bAuto','click'); page.wait_for_timeout(2000)
    R['auto_story_png']=png(page,'webdiet-foto-auto-v13-story.png')
    H=handles(page); ks=sorted([h for h in H if h['t']=='k'],key=lambda h:h['x'])
    R['story_handles']=[(round(h['x']),round(h['y'])) for h in ks]
    mm=page.evaluate(METRICS); R['metrics_story_auto']=mm
    # alça do meio sobe um pouco e as das pontas descem junto ao aro
    mouse_drag(page,(ks[0]['x'],ks[0]['y']),(ks[0]['x']+4,ks[0]['y']+70))
    H=handles(page); ks=sorted([h for h in H if h['t']=='k'],key=lambda h:h['x']); mid=ks[len(ks)//2]
    mouse_drag(page,(mid['x'],mid['y']),(mid['x']+10,mid['y']-45))
    H=handles(page); ks=sorted([h for h in H if h['t']=='k'],key=lambda h:h['x'])
    mouse_drag(page,(ks[-1]['x'],ks[-1]['y']),(ks[-1]['x']-6,ks[-1]['y']+55))
    page.click('[data-tab=fundo]'); setr(page,'acSize',90); setr(page,'acSp',5); setr(page,'acPos',60)
    mm2=page.evaluate(METRICS); R['metrics_story_manual']=mm2
    check('smooth_manual',mm2['kjit']<0.6,json.dumps(mm2))
    page.screenshot(path='/tmp/v13/ui-story-manual.png')
    R['manual_png']=png(page,'webdiet-foto-auto-v13-manual.png')
    # persistência: recarrega a página — o modelo e as alças voltam
    pre=page.evaluate("JSON.stringify(__tnt.curAm().k)"); page.wait_for_timeout(500)
    page.reload(); page.wait_for_selector('#cv'); page.wait_for_timeout(1200)
    post=page.evaluate("(()=>{const a=__tnt.curAm();return a?JSON.stringify(a.k):null})()")
    check('persist_model',post is not None and max(abs(a['x']-b['x'])+abs(a['y']-b['y']) for a,b in zip(json.loads(pre),json.loads(post)))<0.2,str(post)[:60])
    check('persist_handles',len(handles(page))>=5)
    check('persist_sliders',page.evaluate("document.getElementById('acAdj').hidden===false && +document.getElementById('acSize').value===90"))
    # arrastar depois de recarregar também funciona (sem a análise da foto), e Reajustar refaz a análise
    H=handles(page); k=[h for h in H if h['t']=='k'][1]; b4=page.evaluate("JSON.stringify(__tnt.curAm().k)")
    mouse_drag(page,(k['x'],k['y']),(k['x'],k['y']+30)); check('drag_after_reload',page.evaluate("JSON.stringify(__tnt.curAm().k)")!=b4)
    page.click('[data-tab=fundo]'); page.dispatch_event('#bAcReset','click'); page.wait_for_timeout(1500)
    check('reajustar_after_reload',page.evaluate("(()=>{const a=__tnt.curAm();return !!a&&!a.edited&&a.sz===1})()"))
    # ---------- tolerância do traço (validateTrace): caminho automático/ajustado passa; arrasto que o destrói é recusado
    ok=page.evaluate("(()=>{const s=__tnt.state.strokes.at(-1),p=__tnt.geometry.buildPath(s.raw);return __tnt.geometry.validateTrace(p,{size:__tnt.state.size,spacing:__tnt.state.spacing}).ok})()")
    check('auto_path_passes_validate',ok)
    H=handles(page); k=[h for h in H if h['t']=='k'][2]; b4=page.evaluate("JSON.stringify(__tnt.curAm().k)")
    nb=[h for h in H if h['t']=='k'][3]
    mouse_drag(page,(k['x'],k['y']),(nb['x']+4,nb['y']+4),steps=10)  # joga um nó em cima do vizinho: laço apertado
    af=page.evaluate("JSON.stringify(__tnt.curAm().k)")
    ok2=page.evaluate("(()=>{const s=__tnt.state.strokes.at(-1),p=__tnt.geometry.buildPath(s.raw);return __tnt.geometry.validateTrace(p,{size:__tnt.state.size,spacing:__tnt.state.spacing}).ok})()")
    check('drag_never_breaks_text',ok2)
    # traço desenhado à mão, apertado demais: não entra e mostra o motivo
    ns=page.evaluate("__tnt.state.strokes.length"); page.click('[data-tab=texto]')
    box=page.locator('#cv').bounding_box()
    pts=[(300+40*math.cos(t/40*2*math.pi), 700+40*math.sin(t/40*2*math.pi)) for t in range(41)]
    f=lambda p:(box['x']+p[0]*box['width']/1080, box['y']+p[1]*box['height']/page.evaluate("__tnt.state.format==='story'?1920:1350"))
    x,y=f(pts[0]); page.mouse.move(x,y); page.mouse.down()
    for q in pts[1:]: x,y=f(q); page.mouse.move(x,y)
    page.mouse.up(); page.wait_for_timeout(300)
    check('tight_trace_rejected',page.evaluate("__tnt.state.strokes.length")==ns)
    toast=page.evaluate("(document.querySelector('#toast')||{}).textContent||''"); R['tight_toast']=toast
    check('tight_trace_reason',('fechada' in toast) or ('brusca' in toast) or ('perto' in toast),toast)
    # ---------- exportação usa o caminho ajustado: PNG e vídeo; as alças não vão para o PNG
    page.dispatch_event('#bAcReset','click'); page.wait_for_timeout(500)
    H=handles(page); k=[h for h in H if h['t']=='k'][2]; mouse_drag(page,(k['x'],k['y']),(k['x']+5,k['y']+60))
    page.click('[data-tab=animar]'); page.evaluate("()=>{const s=document.getElementById('dur');s.value=3;s.dispatchEvent(new Event('input'))}"); page.dispatch_event('#qual [data-q="720"]','click')
    page.dispatch_event('#amode [data-m=write]','click'); page.dispatch_event('#bRec','click'); page.wait_for_selector('#sheet.on',timeout=30000)
    check('video_export',page.evaluate("!!document.querySelector('#pv video')")); page.click('#sClose')
    src=open(os.path.join(ROOT,'index.html'),encoding='utf8').read()
    check('handles_only_on_screen',src.count('drawAutoHandles(ctx)')==1 and 'drawAutoHandles(c)' not in src.split('function drawScene')[1].split('function renderMain')[0])
    # ---------- laço fechado (prato redondo): emenda uniforme
    page.click('[data-tab=fundo]'); page.click('[data-f=post]'); page.wait_for_timeout(300)
    page.dispatch_event('#bNoImg','click'); page.set_input_files('#file',ROUND); page.wait_for_timeout(800)
    page.dispatch_event('#bAuto','click'); page.wait_for_timeout(2000)
    cj=page.evaluate("(()=>{const A=__tnt.getAuto();return A.cands.map(c=>[c.id,c.closed])})()")
    check('closed_loop',cj[0][1]==True,json.dumps(cj))
    seam=page.evaluate("""()=>{const g=__tnt.debugGlyphs().pop(),G=g.glyphs;const gaps=[];for(let i=1;i<G.length;i++)gaps.push((G[i].s-G[i-1].s)-(G[i].w+G[i-1].w)/2);
      const mean=gaps.reduce((a,b)=>a+b,0)/gaps.length;return {n:G.length,mean,sd:Math.sqrt(gaps.reduce((a,b)=>a+(b-mean)**2,0)/gaps.length),total:g.total}}""")
    check('closed_even',seam['sd']<0.6,json.dumps(seam))
    mc=page.evaluate(METRICS); R['metrics_round_loop']=mc; check('smooth_round_loop',mc['kjit']<0.2,json.dumps(mc))
    R['round_loop_png']=png(page,'webdiet-foto-auto-v13-redondo-loop.png')
    page.dispatch_event('.acchip[data-id=top]','click'); page.wait_for_timeout(300)
    mt=page.evaluate(METRICS); R['metrics_round_top']=mt; check('smooth_round_top',mt['kjit']<0.2,json.dumps(mt))
    R['round_top_png']=png(page,'webdiet-foto-auto-v13-redondo-top.png')
    R['js_errors']=errs; check('no_js_errors',not errs,json.dumps(errs))
    br.close()
print(json.dumps(R,indent=1,ensure_ascii=False))
if fails: print('FALHAS:',*fails,sep='\n - '); sys.exit(1)
print('v13 adjust test: OK')
