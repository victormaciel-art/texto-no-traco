"""Poesia Visual (Rabisco, @vicmartellacci): papel real + frase e assinatura com tinta assentada.
Padrão de 10/12/2026 (decisão do Victor). Motor: Draw Things local (FLUX.2 klein, 4 passos, CFG 1)
gera só o papel/cena; a frase (fonte manuscrita real) e a assinatura-asset entram por tinta_no_papel.py.
A difusão nunca escreve texto nem assinatura. Estilos: macro, bordas, retrato, cena.
Direção de cena: a imagem tem que CONVERSAR com a frase (objeto que carrega a ideia), nunca um boneco neutro.
"""
import base64, json, os, re, shutil, subprocess, sys, unicodedata, urllib.request
from datetime import datetime
from pathlib import Path

APP = Path(__file__).resolve().parent
ASSINATURA = APP / "assets" / "assinatura-victor.png"
SCRIPT_TINTA = APP / "tinta_no_papel.py"
FONTE = "/System/Library/Fonts/Supplemental/Bradley Hand Bold.ttf"
NEG = "text, letters, words, signature, red, marks, face, person, hands, frame, border, watermark, saturated"

ESTILOS = {
    "macro": {"nome": "Macro do papel (close extremo)", "linhas": 3, "size": 112, "yc": 0.44, "sigy": 0.675, "tinta": 46,
        "skip": 0.35, "gain": 0.12, "floor": 0.70,
        "prompt": "extreme macro close-up photograph of a flat handmade cream paper surface filling the whole frame, individual cotton fibers and tiny pores clearly visible, soft raking window light from the left giving gentle relief, shallow depth of field, calm even texture, no edges, no folds, nothing drawn, nothing written",
        "neg": NEG + ", drawing, ink, edge, fold"},
    "bordas": {"nome": "Folhas em camadas", "linhas": 3, "size": 62, "yc": 0.593, "sigy": 0.72, "tinta": 46,
        "skip": 0.40, "gain": 0.05, "floor": 0.60,
        "prompt": "extreme close-up macro photograph of layered handmade cream paper sheets with soft deckled edges overlapping diagonally, visible paper fibers and rich texture, soft window light, gentle shadows between the layers, shallow depth of field, a large calm empty paper area in the middle, warm off-white, nothing drawn, nothing written, no marks",
        "neg": NEG + ", drawing, ink"},
    "retrato": {"nome": "Retrato em nanquim sobre papel", "linhas": 2, "size": 66, "yc": 0.745, "sigy": 0.87, "tinta": 24,
        "skip": 0.45, "gain": 0.00, "floor": 0.45,
        "prompt": "photograph of a sheet of handmade cream paper with visible fibers, lit by soft window light from the left, a minimalist black sumi ink drawing in the upper part: a single continuous slightly open ink contour of a tall oval bald head seen in side profile, completely blank smooth face with no eyes, no nose detail, no mouth and no ears, below it the neck and shoulders drawn as a loose tangle of looping free ink scribbles like unwound thread, uneven brush line weight, no shading, large empty cream space in the lower part of the sheet, faint grey vignette, ink bleeding softly into the fibers, monochrome black ink only",
        "neg": "ears, ear, eyes, nose, nose bump, pointed nose, lips, mouth, facial features, hands, fingers, cross-hatching, hatching, engraving, pencil shading, realistic face, photo of a person, 3d render, clean vector lines, uniform thin line, color, text, letters, words, watermark, signature, frame, border, seam, strip, collage"},
    "traco": {"nome": "Desenho em traço sobre papel", "linhas": 2, "size": 66, "yc": 0.745, "sigy": 0.87, "tinta": 30,
        "skip": 0.40, "gain": 0.08, "floor": 0.60,
        "prompt": "photograph of a sheet of handmade cream off-white paper with visible cotton fibers filling the whole frame, soft window light from the left, in the upper half one single loose imperfect black pencil drawing, scribbled freehand line with uneven weight and small gaps, exactly this drawing: {cena}. The drawing is large and clearly readable, hand drawn on the paper itself, ink and pencil settled into the fibers. A large calm empty paper area in the lower half left completely free for writing, warm off-white tones, quiet, minimal, monochrome black on cream paper only, no text, no letters, nothing written",
        "neg": "text, letters, words, signature, red, color, dark background, black background, charcoal background, medical, editorial photography, magazine cover, lime green, photorealistic person, realistic face, 3d render, CGI, cartoon, cute illustration, clean vector lines, uniform line, frame, border, watermark, clutter, extra objects, table, wood, hands holding pencil"},
    "cena": {"nome": "Cena que conversa com a frase", "linhas": 2, "size": 66, "yc": 0.745, "sigy": 0.87, "tinta": 30,
        "skip": 0.40, "gain": 0.08, "floor": 0.60,
        "prompt": "top-down flat lay photograph on a sheet of handmade cream paper with visible fibers, {cena}, soft window light from the left with gentle natural shadows, the subject placed in the upper half of the frame, a large calm empty paper area in the lower half left free for writing, minimal, quiet, warm off-white tones, shallow depth of field",
        "neg": NEG + ", drawing, clutter, extra objects, table, wood, hands, fingers, 3d render, cartoon"},
}

# Biblioteca de direção de cena: palavras da frase -> objeto que carrega a ideia (sem gente, sem rosto, sem boneco).
CENAS = [
    {"id": "fio-no", "palavras": ["eu e voce", "nos dois", "nos ", "juntos", "contigo", "com voce", "complicado", "lacos", "laco"],
     "objeto": "dois fios unidos por um nó simples",
     "cena": "two thin black threads coming from opposite sides of the sheet and joined by one single small simple knot, the rest of the thread loose and calm"},
    {"id": "duas-xicaras", "palavras": ["cafe", "conversa", "mesa", "visita", "saudade"],
     "objeto": "duas xícaras iguais lado a lado",
     "cena": "two identical small white ceramic coffee cups placed side by side almost touching, seen from above, a thin curl of steam"},
    {"id": "seixo-vazio", "palavras": ["espaco em branco", "vazio", "caber", "lugar", "silencio", "sobrar"],
     "objeto": "um seixo sozinho num mar de papel",
     "cena": "one single small smooth pebble placed alone in the upper-middle of the sheet, vast empty paper all around it"},
    {"id": "lapis-borracha", "palavras": ["corrig", "apag", "errar", "erro", "rasur", "refaz", "tentar de novo"],
     "objeto": "lápis e borracha, com farelo",
     "cena": "one short pencil and one small eraser lying apart on the sheet, a few tiny eraser crumbs between them, faint smudge marks"},
    {"id": "xicara-vazia", "palavras": ["pausa", "descans", "parar", "cansa", "respirar", "devagar"],
     "objeto": "uma xícara pequena, sozinha",
     "cena": "one small empty white ceramic cup alone on the sheet, a long soft shadow to the right"},
    {"id": "folha-dobrada", "palavras": ["carta", "mandar", "dizer", "palavra", "falar", "guardar"],
     "objeto": "um bilhete dobrado ao meio",
     "cena": "one small cream paper note folded in half, a single thin black thread resting beside it"},
]

def _sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")

# ------------------------------------------- o app aprende e guarda
# Cada peça gerada fica no histórico; cada aprovação do Victor vira referência e
# ajuste de receita. Tudo mora em aprendizados-poesia.json, então sobrevive a reinício.
APRENDIZADO = APP / "aprendizados-poesia.json"

def _aprendizado_vazio():
    return {"versao": 1, "estilos": {}, "cenas": [], "aprovadas": [], "historico": []}

def carregar_aprendizado():
    """Lê o que o app já aprendeu. Arquivo ausente ou torto não derruba a geração."""
    try:
        d = json.loads(APRENDIZADO.read_text("utf-8"))
    except Exception:
        return _aprendizado_vazio()
    if not isinstance(d, dict):
        return _aprendizado_vazio()
    base = _aprendizado_vazio()
    base.update({k: d[k] for k in base if k in d and isinstance(d[k], type(base[k]))})
    return base

def salvar_aprendizado(d):
    tmp = APRENDIZADO.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=2), "utf-8")
    tmp.replace(APRENDIZADO)
    return APRENDIZADO

def estilo_efetivo(estilo, aprendizado=None):
    """Receita do estilo com os ajustes que o app aprendeu por cima."""
    a = aprendizado if aprendizado is not None else carregar_aprendizado()
    E = dict(ESTILOS[estilo])
    E.update({k: v for k, v in (a.get("estilos", {}).get(estilo) or {}).items() if k in E})
    return E

def escolher_cena(frase):
    """Direção de cena: procura primeiro nas cenas que o app aprendeu, depois nas de fábrica."""
    t = " " + _sem_acento(frase) + " "
    for c in carregar_aprendizado().get("cenas", []) + CENAS:
        if any(p in t for p in c.get("palavras", [])):
            return c
    return None

def registrar_peca(resultado, aprovada=False, nota=""):
    """Guarda a peça no histórico do app; com aprovação, vira referência de estilo."""
    a = carregar_aprendizado()
    item = {k: resultado.get(k) for k in ("estilo", "frase", "linhas", "arquivo", "base", "nome", "parametros")}
    item["quando"] = datetime.now().isoformat(timespec="seconds")
    item["status"] = "aprovada" if aprovada else "rascunho"
    if nota:
        item["nota"] = nota[:300]
    a["historico"] = (a["historico"] + [item])[-200:]
    if aprovada:
        a["aprovadas"] = (a["aprovadas"] + [item])[-60:]
    salvar_aprendizado(a)
    return item

def aprovar_peca(arquivo, frase=None, nota="", estilo=None, parametros=None):
    """O Victor aprovou: o app marca a peça e guarda como referência do padrão."""
    a = carregar_aprendizado()
    alvo = str(arquivo)
    achou = None
    for item in reversed(a["historico"]):
        if item.get("arquivo") == alvo or item.get("nome") == Path(alvo).name:
            achou = item
            break
    if achou is None:
        achou = {"arquivo": alvo, "nome": Path(alvo).name,
                 "frase": frase or "", "quando": datetime.now().isoformat(timespec="seconds")}
        a["historico"] = (a["historico"] + [achou])[-200:]
    achou["status"] = "aprovada"
    if frase:
        achou["frase"] = frase
    if estilo:
        achou["estilo"] = estilo
    if parametros:
        achou["parametros"] = parametros
    if nota:
        achou["nota"] = nota[:300]
    a["aprovadas"] = ([x for x in a["aprovadas"] if x.get("arquivo") != achou.get("arquivo")] + [achou])[-60:]
    salvar_aprendizado(a)
    return {"ok": True, "aprovada": achou, "total_aprovadas": len(a["aprovadas"]), "arquivo": str(APRENDIZADO)}

def aprender_cena(frase, cena, objeto="", cena_id=None):
    """Frase nova com cena escolhida por direção: o app guarda para repetir o acerto."""
    a = carregar_aprendizado()
    item = {"id": cena_id or re.sub(r"[^a-z0-9]+", "-", _sem_acento(frase))[:40].strip("-") or "cena",
            "palavras": [_sem_acento(frase).strip()], "objeto": objeto or cena, "cena": cena,
            "quando": datetime.now().isoformat(timespec="seconds")}
    a["cenas"] = [c for c in a["cenas"] if c.get("id") != item["id"]] + [item]
    salvar_aprendizado(a)
    return item

def aprender_estilo(estilo, **params):
    """Ajuste de receita que funcionou numa peça aprovada, para as próximas usarem."""
    if estilo not in ESTILOS:
        raise ValueError("Estilo desconhecido: " + str(estilo))
    a = carregar_aprendizado()
    atual = a["estilos"].get(estilo, {})
    atual.update({k: v for k, v in params.items() if k in ESTILOS[estilo]})
    a["estilos"][estilo] = atual
    salvar_aprendizado(a)
    return atual

def quebrar(frase, estilo, largura=1024):
    """Quebra a frase em linhas equilibradas que cabem no papel. Respeita '|' ou quebras de linha do Victor."""
    if "|" in frase or "\n" in frase:
        return [l.strip() for l in re.split(r"[|\n]", frase) if l.strip()]
    from PIL import ImageFont
    E = ESTILOS[estilo]; f = ImageFont.truetype(FONTE, E["size"]); palavras = frase.split()
    for n in range(E["linhas"], 6):
        if n > len(palavras): break
        melhor = None
        def tenta(i, resto, acc):
            nonlocal melhor
            if resto == 1:
                linhas = acc + [" ".join(palavras[i:])]
                if not linhas[-1]: return
                w = max(f.getlength(l) for l in linhas) - 260 * sum(1 for l in linhas[:-1] if l.endswith((',', ';', ':', '.', '?')))  # prefere quebrar na pontuação
                if melhor is None or w < melhor[0]: melhor = (w, linhas)
                return
            for j in range(i + 1, len(palavras) - resto + 2):
                tenta(j, resto - 1, acc + [" ".join(palavras[i:j])])
        tenta(0, n, [])
        if melhor and melhor[0] <= largura * 0.84:
            return melhor[1]
    return [frase]

def _gerar_base(prompt, neg, seed, destino):
    import workflows_marcas as W
    corpo = {"prompt": prompt, "negative_prompt": "", "width": 1024, "height": 1280, "steps": 8, "guidance_scale": 1.0,
             "sampler": "DDIM Trailing", "shift": 3,
             "seed": int(seed), "model": "flux_3_klein_q8p.ckpt", "batch_count": 1, "batch_size": 1, "strength": 1, "loras": []}
    if not W.garantir_drawthings():
        raise RuntimeError("Draw Things não respondeu na API local (127.0.0.1:7860). "
                           "Abra o Draw Things e ligue Settings → Advanced → API Server "
                           "(HTTP, porta 7860, 127.0.0.1).")
    req = urllib.request.Request(W.DRAWTHINGS_URL + "/sdapi/v1/txt2img", json.dumps(corpo).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as r:
        d = json.loads(r.read(60_000_000).decode("utf-8", "ignore"))
    bruto = d["images"][0]
    if bruto.startswith("data:"): bruto = bruto.split(",", 1)[1]
    Path(destino).write_bytes(base64.b64decode(bruto))
    return destino

def _gate_basico(caminho, estilo):
    """Base com algo no quadro (não vazia) e, no retrato, sem preto demais. Macro/bordas são papel liso por definição."""
    from PIL import Image, ImageStat
    img = Image.open(caminho).convert("L")
    if estilo == "retrato":
        import workflows_marcas as W
        g = W.gate_rabisco(caminho); return g["aprovado"], g.get("motivos", [])
    topo = ImageStat.Stat(img.crop((0, 0, img.width, int(img.height * 0.62)))).stddev[0]
    if estilo in ("cena", "traco") and topo < 7:
        return False, ["cena quase vazia: o objeto não apareceu"]
    return True, []

def produzir(frase, estilo=None, cena=None, seed=None, tentativas=3, progresso=None, espelhar_no_app=True, liberar=True):
    frase = str(frase or "").strip()
    if not frase: raise ValueError("Faltou a frase do Victor (exata, palavra por palavra).")
    direcao = None
    if cena and not estilo: estilo = "cena"
    if not estilo:
        direcao = escolher_cena(frase)
        estilo = "cena" if direcao else "macro"
        if direcao: cena = direcao["cena"]
    if estilo not in ESTILOS: raise ValueError("Estilo desconhecido: " + str(estilo))
    if estilo == "cena" and not cena: raise ValueError("O estilo cena precisa da cena (objeto que conversa com a frase).")
    E = estilo_efetivo(estilo)
    if estilo in ("cena", "traco") and not cena:
        raise ValueError("O estilo " + estilo + " precisa da cena (desenho que conversa com a frase).")
    prompt = E["prompt"].replace("{cena}", str(cena or ""))
    if "{cena}" in prompt:
        raise RuntimeError("Prompt saiu com {cena} sem substituir; produção barrada.")
    import workflows_marcas as W
    from workflows_marcas import SAIDAS
    if liberar: W.liberar_qwen(progresso)
    SAIDAS.mkdir(parents=True, exist_ok=True)
    carimbo = datetime.now().strftime("%Y%m%d-%H%M%S")
    seed0 = int(seed) if seed is not None else int(datetime.now().timestamp()) % 1000000
    historico = []
    for i in range(tentativas):
        s = seed0 + i
        if progresso: progresso({"etapa": "imagem", "mensagem": f"Draw Things desenhando no papel ({E['nome']}): {str(cena or E['nome'])[:140]} · tentativa {i + 1} · seed {s}…"})
        base = SAIDAS / f"rabisco-base-{estilo}-{carimbo}-{s}.png"
        _gerar_base(prompt, E["neg"], s, base)
        ok, motivos = _gate_basico(base, estilo)
        historico.append({"base": str(base), "seed": s, "aprovado": ok, "motivos": motivos})
        if ok: break
    else:
        raise RuntimeError("Gate reprovou todas as bases: " + json.dumps(historico, ensure_ascii=False))
    linhas = quebrar(frase, estilo)
    if progresso: progresso({"etapa": "montagem", "mensagem": "Base aprovada. Frase e assinatura entrando na tinta do papel…"})
    saida = SAIDAS / f"rabisco-{estilo}-{carimbo}.png"
    r = subprocess.run([sys.executable, "-I", str(SCRIPT_TINTA), str(base), str(saida), "|".join(linhas), str(E["size"]), str(E["yc"]),
                        str(E["sigy"]), str(E["tinta"]), str(ASSINATURA), str(E.get("skip", 0.35)),
                        str(E.get("gain", 0.0)), str(E.get("floor", 0.0))], capture_output=True, text=True, timeout=300)
    if r.returncode or not saida.exists() or saida.stat().st_size == 0:
        raise RuntimeError("Falha na montagem da tinta: " + (r.stderr or "")[-400:])
    if espelhar_no_app:
        # O painel já serve /midia direto de SAIDAS; a cópia na raiz do app
        # é só compatibilidade. Hardlink dá o mesmo arquivo sem regravar
        # 1–3 MB a cada peça.
        destino = APP / saida.name
        try:
            if not destino.exists():
                os.link(saida, destino)
        except OSError:
            shutil.copyfile(saida, destino)
    parametros = {k: E.get(k) for k in ("size", "yc", "sigy", "tinta", "skip", "gain", "floor")}
    resultado = {"ok": True, "marca": "rabisco", "preset": "Poesia Visual · papel e tinta", "estilo": estilo,
            "conceito": {"id": (direcao or {}).get("id", estilo), "objeto": (direcao or {}).get("objeto", E["nome"]), "cena": cena},
            "frase": frase, "linhas": linhas, "base": str(base), "arquivo": str(saida), "nome": saida.name,
            "parametros": parametros,
            "url_local": "/" + saida.name, "gate": historico, "prompt": prompt, "seed": s,
            "modelo": "FLUX.3 [klein] 5.6B", "preset_modelo": "flux3-rapido · 8 passos · DDIM Trailing · Shift 3",
            "fonte": "Draw Things · FLUX.3 [klein] local",
            "status": "rascunho (aguarda o ok do Victor)"}
    try:
        registro = registrar_peca(resultado)          # o app guarda a peça para aprender com ela
        resultado["aprendizado"] = {"arquivo": str(APRENDIZADO), "registrada_em": registro["quando"]}
        if direcao:
            aprender_cena(frase, cena, direcao.get("objeto", ""), direcao.get("id"))  # acerto de cena fica guardado
    except Exception as e:
        resultado["aprendizado"] = {"erro": str(e)[-200:]}
    return resultado
