import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
try:
    import numpy as np
except Exception:  # Python sem numpy: mantém o caminho vetorial antigo
    np = None
# uso: tinta-no-papel.py <papel.png> <saida.png> ["linha1|linha2|linha3"] [tamanho=112] [centro_y=0.44] [assinatura_y=0.675] [tinta=46] [assinatura.png]
src,out=sys.argv[1],sys.argv[2]
LINES=(sys.argv[3] if len(sys.argv)>3 else "Eu e você,|não é assim|tão complicado.").split("|")
SIZE=int(sys.argv[4]) if len(sys.argv)>4 else 112
YC=float(sys.argv[5]) if len(sys.argv)>5 else 0.44
SIGY=float(sys.argv[6]) if len(sys.argv)>6 else 0.675
INK=int(sys.argv[7]) if len(sys.argv)>7 else 46   # tom da tinta (menor = mais escuro)
SIGPATH=sys.argv[8] if len(sys.argv)>8 else '/Users/macbook/OpenBot/Agents/agent-8afc5ba7-708b-413d-911b-8bca49ab4cd1/referencias/assinatura-victor.png'
SKIP=float(sys.argv[9]) if len(sys.argv)>9 else 0.45   # quanto a fibra alta "come" a tinta (menor = traço mais firme)
GAIN_ARG=float(sys.argv[10]) if len(sys.argv)>10 else 0.0  # reforço extra de densidade (0 = padrão)
FLOOR=float(sys.argv[11]) if len(sys.argv)>11 else 0.0    # piso mínimo de tinta (0.5 = letra legível mesmo nos pelos)
bg=Image.open(src).convert("RGB");W,H=bg.size
gray=bg.convert("L")
low=gray.filter(ImageFilter.GaussianBlur(1.6))
# ---- mapa de deslocamento a partir do relevo do papel
K=0.45
if np is not None:
    # O mesmo mapa/reamostragem de antes, mas vetorizado: 3 remaps de
    # 1024x1280 caíam de ~1,3 s para poucas dezenas de ms.
    _low=np.asarray(low,dtype=np.float64)
    m=float(_low.mean())
    _gx=(_low[:,2:]-_low[:,:-2])*K
    _gy=(_low[2:,:]-_low[:-2,:])*K
    _dx=np.zeros_like(_low); _dx[:,1:-1]=np.clip(_gx,-3.0,3.0)
    _dy=np.zeros_like(_low); _dy[1:-1,:]=np.clip(_gy,-3.0,3.0)
    _xs=np.arange(W,dtype=np.float64)[None,:]
    _ys=np.arange(H,dtype=np.float64)[:,None]
    _sx=np.trunc(_xs+_dx+0.5).astype(np.int32)
    _sy=np.trunc(_ys+_dy+0.5).astype(np.int32)
    _ok=(_sx>=0)&(_sx<W)&(_sy>=0)&(_sy<H)
    _sx=np.clip(_sx,0,W-1); _sy=np.clip(_sy,0,H-1)
    def remap(img):
        a=np.asarray(img)
        o=a.copy()
        fonte=a[_sy,_sx]
        o[_ok]=fonte[_ok]
        return Image.fromarray(o, img.mode)
else:
    lowL=list(low.getdata()); m=sum(lowL)/len(lowL)
    dxs=[0.0]*(W*H); dys=[0.0]*(W*H)
    for y in range(1,H-1):
        r=y*W
        for x in range(1,W-1):
            i=r+x
            gx=(lowL[i+1]-lowL[i-1])*K; gy=(lowL[i+W]-lowL[i-W])*K
            dxs[i]=3.0 if gx>3 else (-3.0 if gx<-3 else gx)
            dys[i]=3.0 if gy>3 else (-3.0 if gy<-3 else gy)
    def remap(img):
        px=list(img.getdata()); o=list(px)
        for y in range(1,H-1):
            r=y*W
            for x in range(1,W-1):
                i=r+x
                sx=int(x+dxs[i]+0.5); sy=int(y+dys[i]+0.5)
                if 0<=sx<W and 0<=sy<H: o[i]=px[sy*W+sx]
        n=Image.new(img.mode,(W,H)); n.putdata(o); return n
# ---- camada de texto (supersample)
S=3
layer=Image.new("L",(W*S,H*S),0);d=ImageDraw.Draw(layer)
size=SIZE;f=ImageFont.truetype("/System/Library/Fonts/Supplemental/Bradley Hand Bold.ttf",size*S)
lh=int(size*S*1.3);tot=lh*len(LINES);y0=int(H*S*YC-tot/2)
for i,t in enumerate(LINES):
    w=d.textlength(t,font=f);d.text(((W*S-w)/2,y0+i*lh),t,font=f,fill=255)
layer=layer.rotate(1.2,resample=Image.BICUBIC,center=(W*S/2,H*S/2)).resize((W,H),Image.LANCZOS)
tmask=remap(layer).filter(ImageFilter.GaussianBlur(0.8))
# ---- assinatura reconstruída em alta resolução (6x) a partir da captura do Victor
import random
random.seed(7)
_im=Image.open(SIGPATH)
if _im.mode=='RGBA':                      # asset transparente do app: assenta sobre creme para detectar a tinta
    _cv=Image.new('RGB',_im.size,(243,239,231));_cv.paste(_im,(0,0),_im);sg=_cv
else: sg=_im.convert('RGB')
if np is not None:
    _sg=np.asarray(sg,dtype=np.float64); _b0=_sg[5,5]
    _dd=np.abs(_sg-_b0).sum(axis=2)
    _a=np.rint(np.clip((_dd-50)/150,0,1)*255).astype(np.uint8)
    _verm=_sg[:,:,0]-(_sg[:,:,1]+_sg[:,:,2])/2>55
    inkm=Image.fromarray((np.where(_verm,0,_a)).astype(np.uint8),'L')
    redm=Image.fromarray((np.where(_verm,_a,0)).astype(np.uint8),'L')
    _reds=_sg[_verm & (_a>240)]
    redc=tuple(int(_reds[:,i].mean()) for i in range(3)) if len(_reds) else (190,35,45)
else:
    b0=sg.getpixel((5,5));w,h=sg.size;px=sg.load()
    inkm=Image.new('L',(w,h),0);redm=Image.new('L',(w,h),0);ip=inkm.load();rp=redm.load();reds=[]
    for y in range(h):
        for x in range(w):
            r,g,b=px[x,y];dd=abs(r-b0[0])+abs(g-b0[1])+abs(b-b0[2])
            a_=int(max(0,min(1,(dd-50)/150))*255)
            if r-(g+b)/2>55: rp[x,y]=a_; reds.append((r,g,b)) if a_>240 else None
            else: ip[x,y]=a_
    redc=tuple(int(sum(c[i] for c in reds)/len(reds)) for i in range(3)) if reds else (190,35,45)
_all=ImageChops.lighter(inkm,redm).point(lambda v:255 if v>40 else 0).getbbox();_p=4
bb=(max(0,_all[0]-_p),max(0,_all[1]-_p),min(inkm.width,_all[2]+_p),min(inkm.height,_all[3]+_p))
inkm=inkm.crop(bb);redm=redm.crop(bb)
U=max(1,round(912/inkm.width));uw,uh=inkm.width*U,inkm.height*U
ink6=inkm.resize((uw,uh),Image.BICUBIC).filter(ImageFilter.GaussianBlur(4))
ink6=ink6.point(lambda v:max(0,min(255,int((v-128)*3.0))))
ink6=ink6.filter(ImageFilter.MinFilter(5))   # afina o traço para a espessura da caneta da frase
dil=ink6.filter(ImageFilter.MaxFilter(5));ero=ink6.filter(ImageFilter.MinFilter(5))
# campo de pressão de baixa frequência (0..255): onde alto o traço engrossa
pn=Image.effect_noise((14,10),70).resize((uw,uh),Image.BICUBIC).point(lambda v:max(0,min(255,int((v-128)*2.2+128))))
pressed=Image.composite(dil,ero,pn)
pressed=pressed.filter(ImageFilter.GaussianBlur(3.0)).point(lambda v:max(0,min(255,int((v-124)*6))))
red6=redm.resize((uw,uh),Image.BICUBIC).filter(ImageFilter.GaussianBlur(5)).point(lambda v:max(0,min(255,int((v-110)*3.0))))
k=1.15 if inkm.width<300 else 175.0/inkm.width;nw,nh=int(inkm.width*k),int(inkm.height*k)
inkA=pressed.resize((nw,nh),Image.LANCZOS);redA=red6.resize((nw,nh),Image.LANCZOS)
tile=Image.new('RGB',(nw,nh),(255,255,255))
tile=Image.composite(Image.new('RGB',(nw,nh),(24,22,22)),tile,inkA)
tile=Image.composite(Image.new('RGB',(nw,nh),redc),tile,redA)
sm=ImageChops.lighter(inkA,redA)
sg=tile

pos=((W-nw)//2,int(H*SIGY))
inkfull=Image.new('L',(W,H),0);inkfull.paste(inkA,pos)
redfull=Image.new('L',(W,H),0);redfull.paste(redA,pos)
inkfull=remap(inkfull).filter(ImageFilter.GaussianBlur(0.8))
redfull=remap(redfull).filter(ImageFilter.GaussianBlur(0.8))
tmask=ImageChops.lighter(tmask,inkfull)      # a assinatura entra na MESMA caneta da frase
# ---- fatores do papel
hp=ImageChops.subtract(ImageChops.add(gray,Image.new("L",(W,H),128)),gray.filter(ImageFilter.GaussianBlur(6)))
peak=hp.point(lambda v:max(0,min(255,int((v-132)*9))))              # fibras e picos claros
skip=peak.point(lambda v:int(255-SKIP*v))                            # tinta falha nos picos
valley=low.point(lambda v:max(150,min(255,int(228+(m-v)*2.2))))      # tinta acumula nas ranhuras
fac=ImageChops.multiply(skip,valley)
# bleed ao longo das fibras
halo=tmask.filter(ImageFilter.GaussianBlur(3.0)).point(lambda v:int(v*0.32))
halo=ImageChops.multiply(halo,peak.point(lambda v:int(90+v*0.65)))
alpha=ImageChops.lighter(tmask.point(lambda v:int(v*0.97)),halo)
alpha=ImageChops.multiply(alpha,fac)
GAIN=(1.22 if INK<30 else 1.0)+GAIN_ARG  # tinta mais cheia em papel liso/retrato
alpha=alpha.point(lambda v:min(255,int(v*GAIN)))
if FLOOR>0:                                  # piso de densidade: a fibra texturiza, mas não apaga a letra
    alpha=ImageChops.lighter(alpha,tmask.point(lambda v:int(v*FLOOR)))
# cor da tinta pega a luz e a sombra do papel
shade=low.point(lambda v:min(255,int(v*255/(m*1.06))))
shade_rgb=Image.merge("RGB",(shade,shade,shade))
inkc=ImageChops.multiply(Image.new("RGB",(W,H),(INK,max(0,INK-5),max(0,INK-7))),shade_rgb)
res=Image.composite(inkc,bg,alpha)
mult=ImageChops.multiply(bg,Image.composite(inkc,Image.new("RGB",(W,H),(255,255,255)),alpha))
res=Image.blend(res,mult,0.35)
# afundamento da caneta: sombra no lado de cima/esquerda e brilho embaixo/direita
a_sh=ImageChops.offset(alpha,-2,-2).filter(ImageFilter.GaussianBlur(1.2))
a_hl=ImageChops.offset(alpha,2,2).filter(ImageFilter.GaussianBlur(1.2))
sh=ImageChops.subtract(a_sh,alpha).point(lambda v:int(255-v*0.30))
res=ImageChops.multiply(res,Image.merge("RGB",(sh,sh,sh)))
hl=ImageChops.subtract(a_hl,alpha).point(lambda v:int(v*0.22))
res=Image.composite(Image.new("RGB",(W,H),(255,252,244)),res,hl)
# ponto vermelho: mesma regra de tinta (fibra, bleed, relevo), cor vermelha
halo_r=redfull.filter(ImageFilter.GaussianBlur(3.0)).point(lambda v:int(v*0.32))
halo_r=ImageChops.multiply(halo_r,peak.point(lambda v:int(90+v*0.65)))
alpha_r=ImageChops.lighter(redfull.point(lambda v:int(v*0.97)),halo_r)
alpha_r=ImageChops.multiply(alpha_r,fac)
red_rgb=ImageChops.multiply(Image.new("RGB",(W,H),redc),shade_rgb)
r1=Image.composite(red_rgb,res,alpha_r)
r2=ImageChops.multiply(res,Image.composite(red_rgb,Image.new("RGB",(W,H),(255,255,255)),alpha_r))
res=Image.blend(r1,r2,0.35)
res.save(out);print(out,res.size)
