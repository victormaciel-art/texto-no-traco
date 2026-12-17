#!/usr/bin/env python3
"""Workflows dedicados por marca — VivioMed, WebDiet, Rabisco (100% local).

Um caminho único e repetível por marca, acionado por um toque no app
(127.0.0.1:8765) ou por job do vigia. Regras que valem para os três:
- Geração só no Draw Things local (FLUX.2 klein, Cloud Compute OFF,
  API HTTP 127.0.0.1:7860). Nada de nuvem.
- Difusão NUNCA escreve texto nem assinatura. Frase/manchete entram na
  montagem com fonte real; a assinatura do Rabisco é o asset transparente
  dele (assets/assinatura-victor.png), nunca desenhada por código.
- Gate de qualidade antes de mostrar: reprovou, gera outra base.
- Jornada acompanhável PERMANENTE (Victor, 2026-12-10): toda produção
  escreve estado real em producao-atual.json via producao_estado.py a cada
  etapa; a tela 127.0.0.1:8765/producao.html mostra peça, etapa, motor,
  quadros e vídeo final. Nasce acompanhável, sem o Victor pedir.
- Regra sem MCP (2026-12-11): VivioMed sempre, local neste app;
  WebDiet é outro tema, só quando ele pedir. Nunca pedir reconectar
  WebDiet/MCP/convite para produzir peça, foto, reel ou acompanhar
  produção. Estudo Europe PMC/PubMed, foto motor local, link app local.
- Arte gerada é aproximação, nunca o traço/foto original.
"""
import base64, json, os, shutil, subprocess, time, urllib.request
try:  # direção de arte por marca: prompt completo e filtro de aparência
    import direcao_arte as direcao
except Exception:
    direcao = None
from datetime import datetime
from pathlib import Path

HOME = Path.home()
APP = Path(__file__).resolve().parent
SAIDAS = HOME / "IA-Local" / "saidas"
ASSET_ASSINATURA = APP / "assets" / "assinatura-victor.png"
DRAWTHINGS_URL = os.environ.get("DRAWTHINGS_URL", "http://127.0.0.1:7860")
# FLUX.2 klein 4B distilado: sempre explícito, independente da tela do app.
FLUX_AJUSTE = {"steps": 8, "sampler": "DDIM Trailing", "guidance_scale": 1, "shift": 3}
FONTES_CURSIVA = ["/System/Library/Fonts/Supplemental/SnellRoundhand.ttc",
                  "/System/Library/Fonts/Supplemental/Apple Chancery.ttf",
                  "/System/Library/Fonts/Supplemental/Zapfino.ttf"]
FONTES_SERIF = ["/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
                "/System/Library/Fonts/Supplemental/Georgia.ttf",
                "/Library/Fonts/Georgia.ttf"]
FONTES_SANS = ["/System/Library/Fonts/Helvetica.ttc",
               "/System/Library/Fonts/Supplemental/Arial.ttf"]


def _espelhar_na_raiz(arquivo):
    """Mantém a cópia histórica na raiz do app sem regravar a imagem.
    Hardlink quando o volume permite; senão, cópia."""
    origem = Path(arquivo)
    destino = APP / origem.name
    try:
        if not destino.exists():
            os.link(origem, destino)
    except OSError:
        shutil.copyfile(origem, destino)

# ------------------------------------------------------------------ presets
PRESETS = {
    "rabisco": {
        "nome": "Rabisco — poesia visual",
        "handle": "@vicmartellacci",
        "modelo": "FLUX.2 klein (Draw Things local, Cloud Compute OFF)",
        "formato": "retrato 4:5, entrega 1080x1350",
        "estrutura": "papel real fotografado + cena que conversa com a frase "
                     "(objeto que carrega a ideia) + frase e assinatura com tinta no papel",
        "prompt_base": (
            "minimalist visual poetry drawing on textured off-white paper, "
            "one single loose scribbled black pencil line, lots of empty "
            "blank paper around the drawing, quiet and contemplative, "
            "the small object drawn with a few simple strokes, its huge "
            "consequence drawn in dense scribbled pencil shading, strong "
            "contrast between the tiny object and the giant consequence, "
            "lower third of the paper completely clean and empty, "
            "no text, no letters, no signature"),
        "negativo": ("text, letters, words, signature, watermark, color, "
                     "photograph, people, horror, scary, nightmare, solid "
                     "black filling the whole page, melting, dripping ink, "
                     "cute, clean vector, minimal icon, big clean object, "
                     "generic scribble, cluttered"),
        "gate": ["nem fraco/genérico (objeto pequeno e limpo demais sem "
                 "tensão) nem horror (preto sólido tomando tudo)",
                 "respiro: papel em branco ao redor, terço inferior limpo",
                 "frase exata do Victor, palavra por palavra",
                 "assinatura-asset dele colada, nunca desenhada"],
    },
    "viviomed": {
        "nome": "VivioMed — ciência editorial",
        "handle": "@vivio.med",
        "modelo": "FLUX.2 klein (Draw Things local, Cloud Compute OFF)",
        "formato": "carrossel/cartão 4:5 1080x1350; Reels 9:16 1080x1920",
        "estrutura": "manchete direta, fato primeiro (jornalismo de saúde); "
                     "foto editorial distinta por tela; formato sempre "
                     "perguntado; intercalar carrossel/cartão/texto/Reels",
        "prompt_base": (
            "editorial close-up photograph of the theme object, shallow "
            "depth of field, clean blurred dark charcoal background "
            "#121418, premium soft light, subtle lime green #C6F432 "
            "accent light, generous negative space in the lower third "
            "for text, magazine cover quality, photorealistic, "
            "no text, no letters, no logo"),
        "negativo": ("text, letters, logo, watermark, smiling people, "
                     "generic stock pose, busy cluttered scene, amateur "
                     "street photo, cartoon, illustration, deformed hands"),
        "gate": ["foto distinta por tela, nunca repetida",
                 "close editorial do objeto, fundo limpo, respiro pro texto",
                 "manchete nunca promete mais que o estudo; sem clickbait",
                 "pessoa primeiro na copy, nunca rótulo clínico na pessoa",
                 "preto #121418 + lima #C6F432, Fraunces"],
    },
    "webdiet": {
        "nome": "WebDiet — ciência editorial",
        "handle": "@webdiet.com.br",
        "modelo": "FLUX.2 klein (Draw Things local, Cloud Compute OFF)",
        "formato": "carrossel/cartão 4:5 1080x1350; Reels 9:16 1080x1920",
        "estrutura": "pauta científica com fonte e número; só quando o "
                     "Victor pedir WebDiet explicitamente (padrão é VivioMed)",
        "prompt_base": (
            "editorial close-up photograph of the theme object, shallow "
            "depth of field, clean blurred graphite grey background, "
            "premium soft light, subtle coral accent light, generous "
            "negative space in the lower third for text, magazine cover "
            "quality, photorealistic, no text, no letters, no logo"),
        "negativo": ("text, letters, logo, watermark, smiling people, "
                     "generic stock pose, busy cluttered scene, amateur "
                     "street photo, cartoon, illustration, deformed hands"),
        "gate": ["foto distinta por tela, nunca repetida",
                 "fonte e número na peça, sem prometer além do estudo",
                 "grafite/cinza + coral, identidade WebDiet",
                 "close editorial do objeto, fundo limpo, respiro pro texto"],
    },
}

# ------------------------------------------------- biblioteca de conceitos
CONCEITOS_RABISCO = [
    {"id": "vela-sombra", "objeto": "uma velinha acesa",
     "cena": "a tiny lit candle drawn with a few simple strokes at the "
             "bottom, and behind it its giant dark shadow rising huge "
             "over the paper in dense scribbled pencil shading"},
    {"id": "semente-arvore", "objeto": "uma semente",
     "cena": "a tiny seed with one small sprout at the bottom, and above "
             "it the enormous tree it will become, drawn huge in loose "
             "scribbled pencil lines filling the upper paper"},
    {"id": "linha-caminho", "objeto": "uma linha",
     "cena": "one single loose pencil line starting small at the bottom "
             "and becoming a long winding path that crosses the whole "
             "paper toward a distant horizon"},
    {"id": "circulo-estrada", "objeto": "um círculo que abre",
     "cena": "a scribbled circle that opens at one point and unrolls "
             "into a long road drawn across the paper, the circle small, "
             "the road enormous"},
    {"id": "chave-porta-luz", "objeto": "uma chave",
     "cena": "a small key drawn in one loose line, and behind it a huge "
             "door of light opening over the paper, the doorway drawn "
             "with radiating scribbled lines"},
    {"id": "gota-rio", "objeto": "uma gota",
     "cena": "one tiny water drop at the top, and below it the wide "
             "river it becomes, flowing huge across the paper in dense "
             "wavy scribbled pencil lines"},
    {"id": "fio-constelacao", "objeto": "um fio",
     "cena": "a single thin thread rising from the bottom and opening "
             "into a huge web of stars and constellations scribbled "
             "across the upper paper"},
    {"id": "janela-ceu", "objeto": "uma janela pequena",
     "cena": "a tiny window drawn with simple strokes, and through and "
             "beyond it the entire sky with clouds and birds scribbled "
             "huge over the whole paper"},
    {"id": "passaro-voo", "objeto": "um passarinho",
     "cena": "a tiny bird on a thin branch at the bottom, and its huge "
             "flight path looping enormous across the paper in one "
             "continuous scribbled line"},
    {"id": "copo-mar", "objeto": "um copo",
     "cena": "a small glass of water drawn simply, and the sea pouring "
             "out of it huge across the paper in dense scribbled waves"},
]

CENAS_EDITORIAL = {  # objeto do tema -> cena editorial (VivioMed/WebDiet)
    "viviomed": ["GLP-1 injection pen close-up on dark surface",
                 "dumbbell and training shoe in premium light",
                 "sleep tracker watch on a bedside table at dawn",
                 "protein-rich meal bowl, editorial top light",
                 "blood glucose sensor on an arm, macro detail",
                 "running shoe laces and heart-rate monitor strap"],
    "webdiet": ["colorful low-FODMAP vegetable bowl, editorial light",
                "olive oil being poured over grilled fish, close-up",
                "fiber-rich breakfast bowl with seeds and berries",
                "herbal tea cup beside fresh ginger and mint",
                "fermented food jars on a clean kitchen counter",
                "balanced plate with vegetables, protein and grains"],
}

# ------------------------------------------------------------------ motores
def drawthings_disponivel(timeout=2):
    try:
        req = urllib.request.Request(DRAWTHINGS_URL + "/sdapi/v1/options")
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status == 200
    except Exception:
        return False

def garantir_drawthings(espera=90):
    # Fonte única do boot/espera curta (e do cache de falha) no midia_local;
    # evita manter duas cópias do mesmo loop de 90 s.
    try:
        import midia_local
        return midia_local.garantir_drawthings(espera)
    except Exception:
        return drawthings_disponivel()

def liberar_qwen(progresso=None):
    """Um modelo grande por vez: descarrega o Qwen (Ollama) antes do
    Draw Things trabalhar. Etapa visível, nunca mata processo alheio."""
    if progresso:
        progresso({"etapa": "motor",
                   "mensagem": "Desligando o Qwen pra liberar memória…"})
    try:
        req = urllib.request.Request(
            "http://127.0.0.1:11434/api/generate",
            data=json.dumps({"model": os.environ.get("EME_MODELO", "qwen4:35b"),
                             "keep_alive": 0}).encode(),
            headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=5).read()
    except Exception:
        pass
    # Splash é o modelo de texto padrão hoje (o Ollama é alternativa).
    # Libera os pesos sem matar o servidor; se ele estiver ocupado, o
    # próprio Splash recusa e o caminho segue. A aplicação em volta
    # (motor_pesado) já faz o mesmo com fila; isto cobre o watcher e
    # chamadas diretas aos workflows.
    try:
        req = urllib.request.Request(
            os.environ.get("SPLASH_URL", "http://127.0.0.1:8000") + "/v1/memory/release",
            data=b"{}", headers={"Content-Type": "application/json"}, method="POST")
        urllib.request.urlopen(req, timeout=10).read()
    except Exception:
        pass
    if progresso:
        progresso({"etapa": "motor",
                   "mensagem": "Memória liberada. Ligando o Draw Things…"})

def gerar_base(marca, cena, largura=1088, altura=1360, seed=-1, variacao=0):
    preset = PRESETS[marca]
    prompt, negativo = cena.rstrip(", ") + ", " + preset["prompt_base"], preset["negativo"]
    if direcao and marca in ("viviomed", "webdiet"):
        d = direcao.expandir(marca, cena, variacao=variacao)
        if d["expandido"]:  # roteiro de ensaio completo, sem "luz de acento" solta
            prompt, negativo = d["prompt"], d["negativo"] or negativo
    payload = {"prompt": prompt,
               "negative_prompt": ("" if float(FLUX_AJUSTE.get("guidance_scale", 1)) <= 1.0
                                   else negativo),
               "width": largura, "height": altura, "seed": int(seed),
               **FLUX_AJUSTE}
    if not garantir_drawthings():
        raise RuntimeError("Draw Things não respondeu na API local (127.0.0.1:7860). "
                           "Abra o Draw Things e ligue Settings → Advanced → API Server "
                           "(HTTP, porta 7860, 127.0.0.1).")
    req = urllib.request.Request(
        DRAWTHINGS_URL + "/sdapi/v1/txt2img",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as resp:
        resposta = json.loads(resp.read(60_000_000).decode("utf-8", "ignore"))
    bruto = resposta["images"][0]
    if bruto.startswith("data:"):
        bruto = bruto.split(",", 1)[1]
    SAIDAS.mkdir(parents=True, exist_ok=True)
    nome = f"{marca}-base-{datetime.now():%Y%m%d-%H%M%S%f}.png"
    arquivo = SAIDAS / nome
    arquivo.write_bytes(base64.b64decode(bruto))
    return arquivo

# ------------------------------------------------------------------ gate
def gate_rabisco(caminho):
    """Nem fraco nem horror, com respiro. Métricas simples sobre a base:
    fração de preto denso e respiro no terço inferior."""
    from PIL import Image
    img = Image.open(caminho).convert("L")
    w, h = img.size
    px = img.resize((272, 340))
    dados = list(px.getdata())
    escuro = sum(1 for v in dados if v < 90) / len(dados)
    tinta = sum(1 for v in dados if v < 180) / len(dados)  # traço de lápis
    inferior = list(px.crop((0, int(340 * 0.72), 272, 340)).getdata())
    respiro_inferior = sum(1 for v in inferior if v > 200) / len(inferior)
    motivos = []
    if tinta < 0.012:
        motivos.append("fraco: quase sem traço, não expressa")
    if escuro > 0.45:
        motivos.append("horror: preto demais tomando o papel")
    if respiro_inferior < 0.55:
        motivos.append("sem respiro no terço inferior pra frase")
    return {"aprovado": not motivos, "motivos": motivos,
            "fracao_escura": round(escuro, 3),
            "respiro_inferior": round(respiro_inferior, 3)}

def gate_editorial(caminho, hashes_vistos=(), marca=None):
    from PIL import Image
    import hashlib
    dados = Path(caminho).read_bytes()
    h = hashlib.sha256(dados).hexdigest()
    motivos = []
    if h in hashes_vistos:
        motivos.append("imagem repetida")
    img = Image.open(caminho)
    if min(img.size) < 800:
        motivos.append("resolução baixa pra entrega")
    if direcao and marca in ("viviomed", "webdiet"):
        try:
            motivos += direcao.avaliar_aparencia(caminho, marca)["motivos"]
        except Exception:
            pass  # sem filtro de aparência, o resto do gate segue
    return {"aprovado": not motivos, "motivos": motivos, "hash": h}

# ------------------------------------------------------------------ montagem
def _fonte(caminhos, tamanho):
    from PIL import ImageFont
    caminho = next((c for c in caminhos if os.path.exists(c)), None)
    if not caminho:
        raise RuntimeError("Fonte real não encontrada: " + ", ".join(caminhos))
    return ImageFont.truetype(caminho, tamanho)

def _quebrar(texto, fonte, largura_max, draw):
    linhas, atual = [], ""
    for palavra in texto.split():
        teste = (atual + " " + palavra).strip()
        b = draw.textbbox((0, 0), teste, font=fonte)
        if b[2] - b[0] <= largura_max or not atual:
            atual = teste
        else:
            linhas.append(atual); atual = palavra
    if atual:
        linhas.append(atual)
    return linhas

def montar_rabisco(base, frase, saida):
    """Frase exata em cursiva (fonte real) + assinatura-asset dele."""
    from PIL import Image, ImageDraw
    W, H = 1080, 1350
    img = Image.open(base).convert("RGB")
    alvo = W / H; w, h = img.size
    if w / h > alvo:
        nw = int(h * alvo); x = (w - nw) // 2; img = img.crop((x, 0, x + nw, h))
    else:
        nh = int(w / alvo); img = img.crop((0, 0, w, nh))  # preserva o topo
    img = img.resize((W, H), Image.LANCZOS).convert("RGBA")
    d = ImageDraw.Draw(img)
    fonte = _fonte(FONTES_CURSIVA, 58)
    linhas = _quebrar(frase, fonte, int(W * 0.84), d)
    y = int(H * 0.80) - (len(linhas) - 1) * 86  # assinatura nunca encosta
    for linha in linhas:
        b = d.textbbox((0, 0), linha, font=fonte)
        d.text(((W - (b[2] - b[0])) // 2 - b[0], y), linha,
               font=fonte, fill=(30, 28, 25, 255))
        y += 86
    if not ASSET_ASSINATURA.exists():
        raise RuntimeError("Asset da assinatura não encontrado: "
                           + str(ASSET_ASSINATURA))
    asset = Image.open(ASSET_ASSINATURA).convert("RGBA")
    largura_asset = 132
    asset = asset.resize(
        (largura_asset, int(asset.height * largura_asset / asset.width)),
        Image.LANCZOS)
    img.alpha_composite(asset, ((W - largura_asset) // 2, H - 58 - asset.height))
    saida = Path(saida); saida.parent.mkdir(parents=True, exist_ok=True)
    final = img.convert("RGB")
    final.save(saida)
    # reflete no app da mesa (cópia histórica; /midia já serve de SAIDAS)
    _espelhar_na_raiz(saida)
    return saida

def montar_editorial(marca, base, manchete, apoio, saida):
    """Cartão editorial: foto local + faixa da marca + manchete fonte real."""
    from PIL import Image, ImageDraw
    W, H = 1080, 1350
    cores = {"viviomed": ((18, 20, 24), (198, 244, 50), "@vivio.med"),
             "webdiet": ((52, 54, 58), (255, 107, 90), "@webdiet.com.br")}
    fundo, acento, handle = cores[marca]
    foto = Image.open(base).convert("RGB")
    alvo = W / int(H * 0.58); w, h = foto.size
    if w / h > alvo:
        nw = int(h * alvo); x = (w - nw) // 2; foto = foto.crop((x, 0, x + nw, h))
    else:
        nh = int(w / alvo); foto = foto.crop((0, 0, w, nh))
    foto = foto.resize((W, int(H * 0.58)), Image.LANCZOS)
    img = Image.new("RGB", (W, H), fundo)
    img.paste(foto, (0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([64, int(H * 0.58) + 48, 64 + 72, int(H * 0.58) + 58], fill=acento)
    fonte = _fonte(FONTES_SERIF, 64)
    y = int(H * 0.58) + 84
    for linha in _quebrar(manchete, fonte, W - 128, d)[:3]:
        d.text((64, y), linha, font=fonte, fill=(245, 245, 240)); y += 78
    if apoio:
        fonte_apoio = _fonte(FONTES_SANS, 34)
        y += 10
        for linha in _quebrar(apoio, fonte_apoio, W - 128, d)[:3]:
            d.text((64, y), linha, font=fonte_apoio, fill=(205, 208, 212)); y += 46
    fonte_handle = _fonte(FONTES_SANS, 30)
    d.text((64, H - 64), handle, font=fonte_handle, fill=acento)
    saida = Path(saida); saida.parent.mkdir(parents=True, exist_ok=True)
    img.save(saida)
    _espelhar_na_raiz(saida)
    return saida

# ------------------------------------------------------------------ workflow
def produzir_rabisco_legado(frase, conceito_id=None, tentativas=3, progresso=None):
    frase = str(frase or "").strip()
    if not frase:
        raise ValueError("Faltou a frase do Victor (exata, palavra por palavra).")
    conceito = next((c for c in CONCEITOS_RABISCO if c["id"] == conceito_id),
                    CONCEITOS_RABISCO[0])
    try:
        import producao_estado as _pe
        progresso = _pe.acompanhar(f"Arte Rabisco — “{frase}”",
                                   "Draw Things · FLUX.2 klein local", progresso)
    except Exception:
        _pe = None
    liberar_qwen(progresso)
    historico = []
    for i in range(tentativas):
        if progresso:
            progresso({"etapa": "imagem",
                       "mensagem": f"Draw Things desenhando: {conceito['objeto']} "
                                   f"(tentativa {i + 1})…"})
        base = gerar_base("rabisco", conceito["cena"])
        gate = gate_rabisco(base)
        historico.append({"base": str(base), **gate})
        if gate["aprovado"]:
            break
    else:
        raise RuntimeError("Gate reprovou todas as bases: "
                           + json.dumps(historico, ensure_ascii=False))
    if progresso:
        progresso({"etapa": "montagem",
                   "mensagem": "Base aprovada no gate. Frase e assinatura entrando…"})
    saida = SAIDAS / f"rabisco-{conceito['id']}-{datetime.now():%Y%m%d-%H%M%S}.png"
    montar_rabisco(base, frase, saida)
    if _pe:
        _pe.concluir("Arte Rabisco pronta, conferindo com você antes de publicar.",
                     imagem=saida)
    return {"ok": True, "marca": "rabisco", "preset": PRESETS["rabisco"]["nome"],
            "conceito": conceito, "frase": frase, "base": str(base),
            "arquivo": str(saida), "nome": saida.name,
            "url_local": "/" + saida.name, "gate": historico,
            "fonte": "Draw Things · FLUX.2 klein local"}

def produzir_rabisco(frase, conceito_id=None, tentativas=3, progresso=None, estilo=None, cena=None, seed=None):
    """Poesia Visual (padrão de 10/12/2026): papel real + frase e assinatura com tinta assentada.
    A cena conversa com a frase (cena/estilo opcionais; sem eles, a direção de cena escolhe). O fluxo
    antigo (rabisco denso, Snell Roundhand) fica em produzir_rabisco_legado, só como reserva."""
    try:
        import poesia_papel
    except Exception:
        return produzir_rabisco_legado(frase, conceito_id, tentativas, progresso)
    return poesia_papel.produzir(frase, estilo=estilo, cena=cena, seed=seed,
                                 tentativas=tentativas, progresso=progresso)


def produzir_editorial(marca, cena, manchete, apoio="", tentativas=3,
                       progresso=None, hashes_vistos=()):
    if marca not in ("viviomed", "webdiet"):
        raise ValueError("Marca editorial inválida: " + str(marca))
    gt = gate_texto([manchete]) if "gate_texto" in globals() else {"aprovado": True}
    if not gt["aprovado"]:
        raise ValueError("Gate de texto: " + "; ".join(gt["motivos"]))
    try:
        import producao_estado as _pe
        progresso = _pe.acompanhar(
            f"Peça {PRESETS[marca]['nome']} — {manchete}",
            "Draw Things · FLUX.2 klein local", progresso)
    except Exception:
        _pe = None
    liberar_qwen(progresso)
    historico = []
    for i in range(tentativas):
        if progresso:
            progresso({"etapa": "imagem",
                       "mensagem": f"Draw Things gerando foto {PRESETS[marca]['nome']} "
                                   f"(tentativa {i + 1})…"})
        base = gerar_base(marca, cena, variacao=i)
        gate = gate_editorial(base, hashes_vistos, marca)
        historico.append({"base": str(base), **gate})
        if gate["aprovado"]:
            break
    else:
        raise RuntimeError("Gate reprovou todas as bases: "
                           + json.dumps(historico, ensure_ascii=False))
    saida = SAIDAS / f"{marca}-cartao-{datetime.now():%Y%m%d-%H%M%S}.png"
    if progresso:
        progresso({"etapa": "montagem",
                   "mensagem": "Foto aprovada no gate. Manchete entrando…"})
    montar_editorial(marca, base, manchete, apoio, saida)
    if _pe:
        _pe.concluir(f"Peça {PRESETS[marca]['nome']} pronta, conferindo com você antes de publicar.",
                     imagem=saida)
    return {"ok": True, "marca": marca, "preset": PRESETS[marca]["nome"],
            "cena": cena, "manchete": manchete, "base": str(base),
            "arquivo": str(saida), "nome": saida.name,
            "url_local": "/" + saida.name, "gate": historico,
            "fonte": "Draw Things · FLUX.2 klein local"}

def catalogo():
    return {"presets": PRESETS, "conceitos_rabisco": CONCEITOS_RABISCO,
            "cenas_editorial": CENAS_EDITORIAL}

# ------------------------------------------- layouts e referências do dia
# Peças de 2026-12-09 à tarde são referência de estilo dos workflows
# VivioMed e WebDiet (pergunta direta do Victor, resposta: sim, aqui).
LAYOUTS_EDITORIAL = {
    "texto-atras": "camada tipográfica gigante ATRÁS do sujeito/objeto "
                   "recortado (recorte macOS Vision via midia_local."
                   "gerar_foto_com_recorte), texto vazado/profundidade",
    "retrato-editorial": "foto em estilo retrato editorial: close do "
                         "objeto do tema, profundidade rasa, fundo limpo "
                         "desfocado, luz premium, respiro pro texto",
    "cartao": "cartão único 4:5, foto distinta + manchete direta",
    "carrossel": "carrossel científico, uma imagem distinta por tela, "
                 "nunca repetida, texto cabendo em cada moldura",
    "cena-video": "cena de vídeo/Reels 9:16 no mesmo padrão visual, "
                  "movimento delicado, leitura espaçada",
}
REFERENCIAS_2026_12_09 = {
    "viviomed": [
        "Cena1–Cena5 do vídeo de visão (~/IA-Local/saidas; cópias em "
        "~/IA-Local/comfyui/input/viviomed-cena-*-CenaN.png): base das "
        "cenas animadas, mesmo padrão preto/lima",
        "Cartão TEAMS de força publicado (leg press 101→126 kg depois "
        "dos 70): número gigante, pessoa primeiro, sem rótulo clínico",
        "Reels GLP-1/exercício publicado: leitura espaçada, foto "
        "editorial distinta, manchete sem prometer além do estudo",
        "Peças com texto atrás do sujeito e foto retrato editorial da "
        "tarde: layout nomeado 'texto-atras' + 'retrato-editorial'",
    ],
    "webdiet": [
        "Carrossel Low-FODMAP/SII aguardando aprovação no app: 6 imagens "
        "distintas do Draw Things, uma por tela, grafite + coral",
        "Peças com texto atrás do objeto e foto retrato editorial da "
        "tarde: layout nomeado 'texto-atras' + 'retrato-editorial'",
    ],
}
for _marca in ("viviomed", "webdiet"):
    PRESETS[_marca]["layouts"] = LAYOUTS_EDITORIAL
    PRESETS[_marca]["referencias_2026_12_09"] = REFERENCIAS_2026_12_09[_marca]
    PRESETS[_marca]["gate"] = PRESETS[_marca]["gate"] + [
        "texto não estoura a moldura em nenhuma tela (gate_texto)",
        "layout escolhido entre texto-atras/retrato-editorial/cartao/"
        "carrossel/cena-video, variando entre peças",
    ]

def gate_texto(textos, largura_moldura=1080, margem=128):
    """Texto cabe na moldura: nenhuma linha maior que a área útil e
    manchete com no máximo 3 linhas no tamanho do cartão."""
    from PIL import Image, ImageDraw
    d = ImageDraw.Draw(Image.new("RGB", (largura_moldura, 100)))
    fonte = _fonte(FONTES_SERIF, 64)
    motivos = []
    for texto in textos:
        linhas = _quebrar(str(texto), fonte, largura_moldura - margem, d)
        if len(linhas) > 3:
            motivos.append("texto estoura a moldura: " + str(texto)[:60])
    return {"aprovado": not motivos, "motivos": motivos}

_catalogo_base = catalogo
def catalogo():
    c = _catalogo_base()
    c["layouts_editorial"] = LAYOUTS_EDITORIAL
    c["referencias_2026_12_09"] = REFERENCIAS_2026_12_09
    return c
