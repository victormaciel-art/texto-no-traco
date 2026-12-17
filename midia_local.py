#!/usr/bin/env python3
"""Mídia local da VivioMed: foto editorial pontuada, imagem gerada no
Draw Things e Reels com movimento delicado.

Camadas honestas:
1. Foto de banco pontuada pelo gosto VivioMed (close editorial do objeto,
   fundo limpo, luz premium, respiro para texto, licença utilizável em
   marca comercial). Openverse sem chave; Pexels/Unsplash/Pixabay só se a
   chave estiver no ambiente (PEXELS_API_KEY, UNSPLASH_ACCESS_KEY,
   PIXABAY_API_KEY). Nada de chave inventada.
2. Imagem gerada no Draw Things pela API HTTP local (FLUX.2 klein no Mac
   do Victor). Se o app/API não estiver ligado, erro honesto com o passo
   para ligar; quem chama faz fallback para foto de banco.
3. Reels vertical 1080x1920: push-in lento contínuo, pan suave, texto em
   PNG transparente com fonte real (ffmpeg sem drawtext), texto subindo
   com fade separado da foto, crossfade entre telas, leitura generosa,
   sem música (ele põe a faixa no Instagram).

Só biblioteca padrão + ffmpeg + Pillow (já usado no Mac dele).
"""
import base64
import copy
import hashlib
import io
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

try:  # direção de arte por marca (prompt completo + verificação de aparência)
    import direcao_arte as direcao
except Exception:  # sem o módulo, mantém os prompts antigos
    direcao = None

UA = "VivioMedLocal/1.0 (app local no Mac do Victor; midia a pedido dele)"
SAIDAS = Path(os.environ.get("VIVIOMED_SAIDAS") or (Path.home() / "IA-Local" / "saidas"))
DRAWTHINGS_URL = os.environ.get("DRAWTHINGS_URL", "http://127.0.0.1:7860")
# Evita repetir a espera longa de boot em cada tela quando o app está
# aberto mas o API Server está desligado. Um teste positivo nunca é
# cacheado: drawthings_disponivel() continua sendo a fonte da verdade.
_DRAWTHINGS_FALHA = {"em": 0.0}
COMFY_URL = os.environ.get("COMFY_URL", "http://127.0.0.1:8188")
COMFY_DIR = Path(os.environ.get("COMFY_DIR") or (Path.home() / "IA-Local" / "comfyui"))

DRAWTHINGS_PASSO = (
    "Para ligar a geração local: abra o Draw Things, deixe o FLUX.2 klein "
    "selecionado e ligue Settings → Advanced → API Server, com Protocol "
    "HTTP (não gRPC), Port 7860, IP 127.0.0.1 (localhost) e Server Online "
    "verde. É um passo único; depois o agente gera sozinho."
)
# Trava de qualidade dura: distinta não basta, tem que ser AAA ou não entra.
# Foto de banco só entra aprovada em foto_banco_aprovada(); sem aprovação a
# tela fica sem foto, com aviso, nunca com foto lixo de fallback.
NOTA_MIN_BANCO = 75
NOTA_MIN_OPENVERSE = 85
LADO_MIN_FOTO = 1200
LOG_MIDIA = Path(os.environ.get("VIVIOMED_LOG_MIDIA")
                 or (Path.home() / "IA-Local" / "logs" / "eme-midia.log"))


def registrar_erro_drawthings(cena, erro, log_path=None):
    """Append do erro real do Draw Things em ~/IA-Local/logs/eme-midia.log
    (timestamp + cena), pra diagnóstico. Nunca quebra a geração."""
    caminho = Path(log_path) if log_path else LOG_MIDIA
    try:
        caminho.parent.mkdir(parents=True, exist_ok=True)
        with caminho.open("a", encoding="utf-8") as f:
            f.write(f"{datetime.now().isoformat(timespec='seconds')} "
                    f"cena={str(cena or '')[:200]!r} erro={erro}\n")
        return str(caminho)
    except Exception:
        return ""


def _resumo_erro(erro):
    """Motivo curto pro aviso: sem o passo-a-passo longo, com a causa real."""
    texto = str(erro or "").replace(DRAWTHINGS_PASSO, "").strip(" .()")
    texto = re.sub(r"\s+", " ", texto)
    return (texto[:180] + "…") if len(texto) > 180 else texto


def _fetch_json(url, headers=None, timeout=20):
    req = urllib.request.Request(
        url, headers={"User-Agent": UA, "Accept": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read(3_000_000).decode("utf-8", "ignore"))


def _norm(s):
    s = unicodedata.normalize("NFD", str(s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


# ------------------------------------------------------------ gosto VivioMed
# Sinais do gosto dele: editorial, objeto em close, fundo limpo, premium.
_BOM = {
    "close up": 8, "close-up": 8, "macro": 7, "editorial": 8, "studio": 6,
    "minimal": 6, "minimalist": 6, "dark background": 8, "black background": 8,
    "shallow depth": 7, "bokeh": 5, "premium": 5, "dramatic light": 6,
    "moody": 8, "night": 6, "lamp": 4, "candle": 4, "clean background": 7, "isolated": 4, "detail": 4,
}
# O que ele rejeita: gente genérica sorrindo, amador, poluído, gráfico.
_RUIM = {
    "smiling": 14, "happy people": 14, "group of people": 12, "crowd": 12,
    "street": 8, "selfie": 16, "illustration": 16, "cartoon": 18,
    "clipart": 18, "logo": 16, "watermark": 20, "screenshot": 18,
    "chart": 14, "diagram": 14, "infographic": 16, "collage": 14,
    "text": 8, "poster": 10, "meme": 20, "blurry": 10, "amateur": 12,
    "geology": 25, "fault vein": 25, "rock": 12, "mineral": 18,
    "fossil": 18, "colorful": 10, "bookshelf": 10, "real estate": 18,
    "apartment": 12, "hotel room": 12, "living room": 10, "kitchen": 10, "microscope slide": 12,
    # Lixo provado no carrossel de 2026-12-09: prancha anatômica, papéis,
    # estátua, borrão. Título assim não é foto editorial, é arquivo velho.
    "plate": 30, "figure": 25, "fig": 20, "statue": 30, "liberty": 20,
    "paper": 25, "stack": 20, "blur": 20, "blurred": 20, "engraving": 25,
    "vintage": 15, "antique": 18, "museum": 20, "archive": 18,
    "archival": 18, "historical": 12, "manuscript": 20, "joystick": 25,
    "scaffolding": 20, "anatomy": 15, "anatomical": 18, "document": 15,
}
# Título com um destes é rejeição dura na trava, qualquer que seja a nota.
_TITULO_LIXO = ["illustration", "plate", "figure", "fig", "diagram", "statue",
                "paper", "stack", "blur", "blurred", "engraving", "museum",
                "manuscript", "joystick", "scaffolding", "cartoon", "clipart",
                "infographic", "screenshot", "watermark", "meme", "collage"]
_SINAIS_MUSEU = ["museum", "archive", "archival", "knowledge collector",
                 "library of congress", "wellcome", "metropolitan museum",
                 "smithsonian", "public domain review"]
_LICENCA_BOA = {"CC0": 10, "PDM": 10, "PUBLIC DOMAIN": 10, "BY": 6, "BY-SA": 3}
_BANCO_BOM = {"pexels": 8, "unsplash": 8, "pixabay": 6, "openverse": 0}


def _sinal_no_titulo(sinal, titulo_norm):
    """Sinal como palavra (plural simples incluso): 'paper' pega 'papers',
    mas 'text' não pega 'texture' nem 'fig' pega 'config'."""
    return bool(re.search(r"\b" + re.escape(sinal) + r"s?\b", titulo_norm or ""))


def pontuar_foto(foto, consulta=""):
    """Nota 0-100 pelo gosto VivioMed. Devolve (nota, motivos)."""
    motivos = []
    nota = 0.0
    largura = int(foto.get("largura") or 0)
    altura = int(foto.get("altura") or 0)
    mp = (largura * altura) / 1_000_000 if largura and altura else 0
    # Resolução: capa precisa aguentar 1080x1350/1920 sem desmanchar.
    if mp >= 8:
        nota += 28; motivos.append("resolução alta")
    elif mp >= 3:
        nota += 22; motivos.append("resolução boa")
    elif mp >= 1.2:
        nota += 14
    elif mp > 0:
        nota += 5; motivos.append("resolução baixa")
    if largura and largura < 900:
        nota -= 10; motivos.append("estreita para capa")
    # Orientação: post 4:5, story/reels 9:16. Panorâmica perde.
    if largura and altura:
        razao = altura / largura
        if razao >= 1.1:
            nota += 14; motivos.append("vertical, encaixa em post/story")
        elif razao >= 0.75:
            nota += 9
        elif razao >= 0.55:
            nota += 3
        else:
            nota -= 8; motivos.append("panorâmica demais")
    titulo = _norm(foto.get("titulo"))
    # Relevância mede o objeto, não o estilo: "dark background dramatic
    # light" na cena não dilui a nota de quem acertou o objeto.
    termos = termos_objeto(consulta) or re.findall(r"[a-z]{3,}", _norm(consulta))
    titulo_termos = set(re.findall(r"[a-z]{3,}", titulo))
    sinonimos = {**_SINONIMOS_OBJETO, "sleep": {"bed", "pillow", "night"},
                 "muscle": {"dumbbell", "gym", "muscular", "bicep", "biceps"}}
    acertos = {t for t in termos if t in titulo_termos or (sinonimos.get(t, set()) & titulo_termos)}
    if termos:
        nota += min(18, 18 * len(acertos) / max(1, len(set(termos))))
        # O assunto são as duas primeiras palavras da cena; sem elas, a
        # foto pode ser linda e ainda assim ser de outra coisa.
        assunto = termos[:2]
        if assunto and all(t in acertos for t in assunto):
            nota += 14; motivos.append("assunto certo no título")
        elif assunto and not any(t in acertos for t in assunto):
            nota -= 16; motivos.append("assunto não aparece no título")
        if acertos:
            motivos.append("título fala da cena")
        # Objeto do tema no título é o sinal mais forte de foto certa.
        objeto = termos_objeto(consulta)
        if objeto and objeto[0] in acertos:
            nota += 6; motivos.append("objeto do tema no título")
    for sinal, peso in _BOM.items():
        if _sinal_no_titulo(sinal, titulo):
            nota += peso; motivos.append(sinal)
    for sinal, peso in _RUIM.items():
        if _sinal_no_titulo(sinal, titulo):
            nota -= peso; motivos.append("evitar: " + sinal)
    licenca = str(foto.get("licenca") or "").upper().replace("CC ", "").strip()
    # PDM de museu/arquivo é foto antiga de acervo, não editorial: sem
    # bônus de licença e com penalidade, mesmo com resolução boa.
    contexto_foto = _norm(" ".join(str(foto.get(k) or "") for k in
                                   ("titulo", "autor", "origem", "banco")))
    de_museu = any(s in contexto_foto for s in _SINAIS_MUSEU)
    ano = int(foto.get("ano") or 0) if str(foto.get("ano") or "").isdigit() else 0
    if "NC" in licenca or "ND" in licenca:
        nota -= 35; motivos.append("licença não comercial/sem derivação, não serve para a marca")
    elif licenca in ("PDM", "PUBLIC DOMAIN") and de_museu:
        nota -= 30; motivos.append("PDM de museu/arquivo, foto antiga de acervo")
    elif licenca in _LICENCA_BOA:
        nota += _LICENCA_BOA[licenca]; motivos.append("licença " + licenca)
    if de_museu and licenca not in ("PDM", "PUBLIC DOMAIN"):
        nota -= 15; motivos.append("acervo de museu/arquivo")
    if ano and ano < 2000:
        nota -= 20; motivos.append(f"foto antiga ({ano})")
    banco = _norm(foto.get("banco") or foto.get("fonte_banco"))
    nota += _BANCO_BOM.get(banco, 0)
    if banco in ("pexels", "unsplash", "pixabay"):
        motivos.append("banco editorial " + banco)
    return max(0, min(100, round(nota))), motivos[:9]


def escolher_fotos(fotos, consulta="", quantas=3):
    """Pontua, ordena e devolve fotos distintas (URL e título), melhores primeiro."""
    vistas_url, vistas_titulo, pontuadas = set(), set(), []
    for foto in fotos or []:
        url = foto.get("url") or ""
        if not url.startswith("http") or url in vistas_url:
            continue
        vistas_url.add(url)
        nota, motivos = pontuar_foto(foto, consulta)
        pontuadas.append({**foto, "nota": nota, "motivos": motivos})
    pontuadas.sort(key=lambda f: f["nota"], reverse=True)
    escolhidas = []
    for foto in pontuadas:
        chave = re.sub(r"\s*\(\d+\)\s*$", "", _norm(foto.get("titulo")).strip())[:60]
        if chave and chave in vistas_titulo:
            continue
        vistas_titulo.add(chave)
        escolhidas.append(foto)
        if len(escolhidas) >= quantas:
            break
    return escolhidas


# ------------------------------------------------------------ trava AAA de banco
# Palavras de estilo/enquadramento da cena: não são o objeto. Relevância
# se mede pelos termos do objeto ("injection pen", "dumbbell"), nunca por
# "close/editorial/dark" aparecer no título.
_CENA_GENERICOS = {
    "close", "up", "editorial", "dark", "background", "light", "lighting",
    "shallow", "depth", "field", "premium", "macro", "hero", "detail",
    "view", "object", "surface", "texture", "material", "hand", "hands",
    "interacting", "gesture", "use", "using", "used", "cropped", "tight",
    "face", "side", "profile", "long", "soft", "shadow", "wider", "wide",
    "environmental", "shot", "real", "setting", "top", "down", "flat",
    "lay", "beside", "companion", "tools", "tool", "negative", "space",
    "low", "angle", "against", "rim", "edge", "over", "shoulder",
    "resting", "after", "quiet", "still", "life", "window", "mechanism",
    "moving", "part", "metallic", "reflections", "reflection", "three",
    "quarter", "dramatic", "extreme", "variation", "charcoal", "black",
    "lime", "green", "accent", "moody", "clean", "uncluttered",
    "composition", "generous", "third", "text", "photography", "photo",
    "photorealistic", "high", "quality", "magazine", "cover", "studio",
    "minimal", "minimalist", "isolated", "bokeh", "night", "dawn", "calm",
    "tasteful", "gripping", "holding", "wearing", "and", "with", "the",
    "for", "from", "into", "that", "this", "near", "beside",
}
_SINONIMOS_OBJETO = {
    "injection": {"insulin", "syringe"}, "pen": {"insulin", "syringe"},
    "dumbbell": {"dumbbells", "weights", "weightlifting"},
    "barbell": {"weights", "weightlifting"},
    "muscle": {"muscular", "bicep", "biceps"},
    "scale": {"weighing"}, "weight": {"weighing", "scale"},
    "sleep": {"bed", "pillow"}, "creatine": {"powder"},
    "protein": {"egg", "eggs", "chicken"}, "tape": {"measuring"},
    "waist": {"abdomen"}, "cuff": {"blood", "pressure"},
    "coffee": {"espresso"}, "capsule": {"vitamin", "pill"},
    "capsules": {"vitamin", "pill"}, "shoe": {"running", "sneaker"},
    "scoop": {"powder"},
}


def termos_objeto(cena):
    """Termos do objeto da cena, na ordem, sem palavra de estilo."""
    termos = []
    for t in re.findall(r"[a-z]{3,}", _norm(cena)):
        if t not in _CENA_GENERICOS and t not in termos:
            termos.append(t)
    return termos


def relevancia_foto(foto, cena):
    """(relevante, forte, acertos): título fala do objeto da cena?
    Relevante = objeto principal no título ou 2+ termos do objeto.
    Forte = 2+ termos e pelo menos metade dos termos do objeto."""
    termos = termos_objeto(cena)
    titulo_termos = set(re.findall(r"[a-z]{3,}", _norm((foto or {}).get("titulo"))))
    acertos = {t for t in termos
               if t in titulo_termos or (_SINONIMOS_OBJETO.get(t, set()) & titulo_termos)}
    if not termos or not acertos:
        return False, False, acertos
    relevante = termos[0] in acertos or len(acertos) >= 2
    forte = len(acertos) >= 2 and len(acertos) / len(termos) >= 0.5
    if len(termos) == 1:
        forte = relevante
    return relevante, forte, acertos


def foto_banco_aprovada(foto, cena):
    """Trava dura. Devolve (aprovada, motivos_de_rejeicao).

    Só entra se passar TODOS: nota >= 75 (Openverse/desconhecido >= 85 e
    relevância forte), maior lado >= 1200px, título com o objeto da cena,
    título sem lixo (prancha, papéis, estátua, borrão...) e licença que
    serve pra marca. Sem isso, tela sem foto: nunca foto lixo."""
    foto = foto or {}
    motivos = []
    nota = foto.get("nota")
    if not isinstance(nota, (int, float)):
        nota = pontuar_foto(foto, cena)[0]
    banco = _norm(foto.get("banco") or foto.get("fonte_banco"))
    editorial = banco in ("pexels", "unsplash", "pixabay")
    minimo = NOTA_MIN_BANCO if editorial else NOTA_MIN_OPENVERSE
    if nota < minimo:
        motivos.append(f"nota {nota} abaixo de {minimo}"
                       + ("" if editorial else f" ({banco or 'banco desconhecido'})"))
    maior_lado = max(int(foto.get("largura") or 0), int(foto.get("altura") or 0))
    if maior_lado < LADO_MIN_FOTO:
        motivos.append(f"resolução {maior_lado or 'desconhecida'}px abaixo de {LADO_MIN_FOTO}px")
    titulo = _norm(foto.get("titulo"))
    lixo = [s for s in _TITULO_LIXO if _sinal_no_titulo(s, titulo)]
    if lixo:
        motivos.append("título de arquivo/ilustração: " + ", ".join(lixo[:3]))
    relevante, forte, _ = relevancia_foto(foto, cena)
    if not relevante:
        motivos.append("título sem o objeto da cena")
    elif not editorial and not forte:
        motivos.append("relevância fraca para Openverse")
    licenca = str(foto.get("licenca") or "").upper()
    if "NC" in licenca or "ND" in licenca:
        motivos.append("licença não serve para a marca")
    return (not motivos), motivos


# ------------------------------------------------------------ bancos de foto
def _fotos_openverse(consulta):
    palavras = consulta.split()
    tentativas = [consulta]
    if len(palavras) > 4:
        tentativas.append(" ".join(palavras[:4]))
    if len(palavras) > 2:
        tentativas.append(" ".join(palavras[:2]))
    coletadas = []
    for tentativa in tentativas:
        url = "https://api.openverse.org/v1/images/?" + urllib.parse.urlencode({
            "q": tentativa, "page_size": 20, "license_type": "commercial,modification",
            "fields": "title,url,foreign_landing_url,license,license_url,width,height,creator",
        })
        payload = None
        ultimo = None
        for _ in range(2):
            try:
                payload = _fetch_json(url, timeout=25)
                break
            except Exception as e:
                ultimo = e
        if payload is None:
            raise RuntimeError(f"Openverse não respondeu ({ultimo})")
        termos = {t for t in re.findall(r"[a-z]{3,}", tentativa.lower())}
        relevantes = [r for r in payload.get("results") or []
                      if termos & set(re.findall(r"[a-z]{3,}", (r.get("title") or "").lower()))]
        if not relevantes and len(tentativa.split()) <= 2:
            relevantes = payload.get("results") or []
        if relevantes:
            coletadas.extend([{
                "titulo": r.get("title") or "Foto sem título", "url": r.get("url") or "",
                "origem": r.get("foreign_landing_url") or "",
                "licenca": (r.get("license") or "").upper(),
                "licenca_url": r.get("license_url") or "", "autor": r.get("creator") or "",
                "largura": r.get("width") or 0, "altura": r.get("height") or 0,
                "banco": "openverse",
            } for r in relevantes])
    return coletadas


def _fotos_pexels(consulta, chave):
    url = "https://api.pexels.com/v1/search?" + urllib.parse.urlencode(
        {"query": consulta, "per_page": 15, "orientation": "portrait"})
    payload = _fetch_json(url, headers={"Authorization": chave})
    return [{
        "titulo": p.get("alt") or "Foto Pexels", "url": (p.get("src") or {}).get("large2x") or (p.get("src") or {}).get("original") or "",
        "origem": p.get("url") or "", "licenca": "Pexels", "autor": p.get("photographer") or "",
        "largura": p.get("width") or 0, "altura": p.get("height") or 0, "banco": "pexels",
    } for p in payload.get("photos") or []]


def _fotos_unsplash(consulta, chave):
    url = "https://api.unsplash.com/search/photos?" + urllib.parse.urlencode(
        {"query": consulta, "per_page": 15, "orientation": "portrait"})
    payload = _fetch_json(url, headers={"Authorization": "Client-ID " + chave})
    return [{
        "titulo": p.get("alt_description") or p.get("description") or "Foto Unsplash",
        "url": (p.get("urls") or {}).get("regular") or "",
        "origem": (p.get("links") or {}).get("html") or "", "licenca": "Unsplash",
        "autor": (p.get("user") or {}).get("name") or "",
        "largura": p.get("width") or 0, "altura": p.get("height") or 0, "banco": "unsplash",
    } for p in payload.get("results") or []]


def _fotos_pixabay(consulta, chave):
    url = "https://pixabay.com/api/?" + urllib.parse.urlencode(
        {"key": chave, "q": consulta, "image_type": "photo", "per_page": 15,
         "orientation": "vertical", "safesearch": "true"})
    payload = _fetch_json(url)
    return [{
        "titulo": h.get("tags") or "Foto Pixabay", "url": h.get("largeImageURL") or "",
        "origem": h.get("pageURL") or "", "licenca": "Pixabay", "autor": h.get("user") or "",
        "largura": h.get("imageWidth") or 0, "altura": h.get("imageHeight") or 0,
        "banco": "pixabay",
    } for h in payload.get("hits") or []]


def bancos_disponiveis(env=None):
    env = os.environ if env is None else env
    bancos = ["openverse"]
    if env.get("PEXELS_API_KEY"):
        bancos.append("pexels")
    if env.get("UNSPLASH_ACCESS_KEY"):
        bancos.append("unsplash")
    if env.get("PIXABAY_API_KEY"):
        bancos.append("pixabay")
    return bancos


def buscar_fotos_pontuadas(consulta, quantas=8, env=None, fontes_fn=None, baixar_fn=None):
    """Busca em todos os bancos disponíveis, pontua pelo gosto e ordena.
    fontes_fn injetável para teste: lista de (nome, fn(consulta)->fotos)."""
    consulta = str(consulta or "").strip()
    if not consulta:
        raise ValueError("Faltou a cena da foto.")
    env = os.environ if env is None else env
    if fontes_fn is None:
        fontes_fn = [("openverse", _fotos_openverse)]
        if env.get("PEXELS_API_KEY"):
            fontes_fn.append(("pexels", lambda q: _fotos_pexels(q, env["PEXELS_API_KEY"])))
        if env.get("UNSPLASH_ACCESS_KEY"):
            fontes_fn.append(("unsplash", lambda q: _fotos_unsplash(q, env["UNSPLASH_ACCESS_KEY"])))
        if env.get("PIXABAY_API_KEY"):
            fontes_fn.append(("pixabay", lambda q: _fotos_pixabay(q, env["PIXABAY_API_KEY"])))
    todas, erros, usados = [], [], []
    for nome, fn in fontes_fn:
        try:
            fotos = fn(consulta)
            if fotos:
                usados.append(nome)
                todas.extend(fotos)
        except Exception as e:
            erros.append(f"{nome}: {e}")
    if not todas:
        raise RuntimeError(
            f"Nenhuma foto editorial encontrada para “{consulta}”"
            + (f" ({'; '.join(erros)})" if erros else "")
            + ". Tente a cena em inglês, mais simples, ou gere a imagem local.")
    # Pool maior que o pedido: a trava AAA descarta foto fraca antes de
    # baixar, e candidata boa além das primeiras ainda pode entrar.
    pool = escolher_fotos(todas, consulta, quantas=max(quantas * 3, quantas))
    escolhidas, rejeicoes = [], []
    for f in pool:
        aprovada, motivos = foto_banco_aprovada(f, consulta)
        if aprovada:
            escolhidas.append(f)
        elif len(rejeicoes) < 3:
            rejeicoes.append(f"{(f.get('titulo') or 'sem título')[:50]}: "
                             + "; ".join(motivos))
        if len(escolhidas) >= quantas:
            break
    if not escolhidas:
        raise RuntimeError(
            f"Nenhuma foto de banco passou na trava de qualidade para "
            f"“{consulta}” ({' | '.join(rejeicoes)}). Tela sem foto é melhor "
            "que foto fraca: gere a imagem local no Draw Things.")
    # Baixa para a mesma origem: hotlink/CORS nunca decide se a peça tem foto.
    locais, falhas = [], []
    for f in escolhidas:
        try:
            locais.append((baixar_fn or baixar_foto_local)(f))
        except Exception as e:
            falhas.append(f"{f.get('banco') or 'banco'}: {e}")
    if not locais:
        raise RuntimeError(
            "Achei fotos, mas nenhuma baixou para o seu Mac ("
            + "; ".join(falhas[:3]) + "). Gere a imagem local ou tente outra cena.")
    return {"consulta": consulta, "bancos": usados, "fotos": locais,
            "escolhida": locais[0], "alternativas": locais[1:3],
            "aviso": ("Algumas fotos não baixaram e foram descartadas."
                      if falhas else "")}


def baixar_foto_local(foto, saida_dir=None, fetch_fn=None):
    """Baixa a foto escolhida para ~/IA-Local/saidas e devolve url_local
    /midia/<arquivo> (mesma origem do app). Sem hotlink, sem CORS."""
    foto = dict(foto or {})
    url = str(foto.get("url_local") or foto.get("url") or "")
    if url.startswith("/midia/"):
        foto["url_local"] = url
        return foto
    if not url.startswith(("https://", "http://")):
        raise RuntimeError("foto sem URL baixável")
    if fetch_fn is not None:
        dados = fetch_fn(url)
    else:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as resp:
            dados = resp.read(25_000_000)
    if not dados or len(dados) < 2000:
        raise RuntimeError("download vazio ou pequeno demais")
    destino = Path(saida_dir) if saida_dir else SAIDAS
    destino.mkdir(parents=True, exist_ok=True)
    nome = "viviomed-foto-" + hashlib.sha1(url.encode()).hexdigest()[:16] + ".jpg"
    arquivo = destino / nome
    try:
        from PIL import Image
        img = Image.open(io.BytesIO(dados)); img.verify()
        img = Image.open(io.BytesIO(dados)).convert("RGB")
        img.thumbnail((1800, 1800))
        img.save(arquivo, "JPEG", quality=88)
        foto["largura"], foto["altura"] = img.size
    except ImportError:
        if dados[:3] != b"\xff\xd8\xff" and dados[:8] != b"\x89PNG\r\n\x1a\n":
            raise RuntimeError("arquivo baixado não é imagem")
        arquivo.write_bytes(dados)
    except Exception as e:
        raise RuntimeError(f"imagem baixada inválida ({e})")
    foto["url_original"] = url
    foto["url_local"] = "/midia/" + nome
    foto["arquivo"] = str(arquivo)
    return foto


# ------------------------------------------------------------ cena editorial
_CENAS = [
    (r"glp-1|tirzepat|semaglut|retatrut|caneta|ozempic|mounjaro",
     "injection pen close up editorial, dark charcoal background, lime green accent light, shallow depth of field"),
    (r"creatina|creatine", "creatine powder scoop close up editorial, dark background, dramatic side light"),
    (r"sono|sleep|dormir", "bedside lamp and pillow at night close up editorial, dark moody light, calm"),
    (r"massa magra|muscul|treino|forca|strength|resistance",
     "dumbbell and muscle detail close up editorial, dark gym background, dramatic light"),
    (r"proteina|protein", "protein rich food close up editorial, dark background, premium light"),
    (r"peso|obesidade|emagrec|weight|obesity",
     "measuring tape and waist detail close up editorial, dark background, tasteful, no face"),
    (r"coracao|heart|pressao|blood pressure",
     "blood pressure cuff on arm close up editorial, dark background, premium light"),
    (r"cafeina|cafe|coffee", "espresso cup close up editorial, dark background, steam, dramatic light"),
    (r"vitamina|suplement", "vitamin capsules close up macro editorial, dark background, lime accent light"),
    (r"corrida|running|exercicio|exercise",
     "running shoe on track close up editorial, dawn light, shallow depth of field"),
    (r"jejum|fasting", "empty plate and clock close up editorial, dark background, minimal"),
    (r"intestino|gut|microbioma", "fermented food jars close up editorial, dark background, premium light"),
]


def cena_editorial(texto, cena_do_modelo="", marca=None):
    """Cena em inglês para banco/geração. A do modelo manda; sem ela, mapa
    dos temas VivioMed; sem mapa, objeto do tema em close editorial.
    Rabisco NUNCA cai neste mapa: sem descrição do desenho, erro claro
    em vez de prompt médico inventado (defeito de 2026-12-15)."""
    cena = str(cena_do_modelo or "").strip()
    if str(marca or "").lower() == "rabisco":
        if not cena or "medical editorial" in cena.lower() or "dark charcoal" in cena.lower():
            raise ValueError("Rabisco precisa da descrição do desenho (campo cena). "
                             "Sem ela eu não invento cena médica nem foto de banco.")
        return cena[:600]
    if cena:
        return cena[:240]
    t = _norm(texto)
    for padrao, cena_mapa in _CENAS:
        if re.search(padrao, t):
            return cena_mapa
    return "medical editorial object close up, dark charcoal background, premium light, shallow depth of field"


def credito_da_foto(foto):
    """Crédito que vai pra arte: só foto de banco com autor/licença.
    Imagem gerada local (Draw Things) não leva crédito na arte."""
    foto = foto or {}
    banco = str(foto.get("banco") or foto.get("fonte_banco") or "").lower()
    if (foto.get("origem") == "gerada_local" or "drawthings" in banco.replace(" ", "")
            or "draw things" in banco or str(foto.get("licenca") or "").lower() == "local"):
        return ""
    partes = [foto.get("autor"), foto.get("banco") or foto.get("fonte_banco"),
              foto.get("licenca")]
    return " · ".join(str(p) for p in partes if p)[:200]


def _credito_local(credito):
    c = str(credito or "").lower().replace(" ", "")
    return "drawthings" in c or c in ("local", "geradalocal")


def injetar_foto_no_spec(spec, foto):
    """Spec abre no app já com a foto escolhida, não só a cena descrita."""
    spec = dict(spec or {})
    url = str((foto or {}).get("url_local") or (foto or {}).get("url") or "")
    if url.startswith(("/midia/", "https://")):
        spec["foto"] = url
        # Com foto, nunca tipográfico: preto é base, foto carrega a vida.
        if str(spec.get("layout") or "").lower() in ("", "tipografico", "tipográfico", "limpo"):
            spec["layout"] = "sobre"
        credito = credito_da_foto(foto)
        if credito:
            spec["credito"] = credito
        elif _credito_local(spec.get("credito")):
            spec.pop("credito", None)
    return spec


# ------------------------------------------------------------ imagem gerada local
_TAMANHOS = {"post": (1088, 1360), "story": (1088, 1920), "reels": (1088, 1920),
             "cartao": (1088, 1360), "carrossel": (1088, 1360)}


def prompt_imagem_rabisco(cena):
    return (
        "photograph of handmade cream off-white paper with visible fibers "
        "filling the whole frame, soft window light, one single loose "
        "imperfect black pencil drawing in the upper half, scribbled "
        f"freehand line, exactly this drawing: {cena}. Large calm empty "
        "paper area in the lower half for writing, monochrome black on "
        "cream paper only, no text, no letters, nothing written"
    )


def prompt_imagem_viviomed(cena):
    return (
        f"{cena}, editorial photography, premium magazine cover quality, "
        "dark charcoal near-black background #121418 mood, subtle lime green "
        "#C6F432 accent light, shallow depth of field, clean uncluttered "
        "composition, generous negative space in the lower third for text, "
        "no text, no letters, no logo, no watermark, no smiling people, "
        "no generic stock pose, photorealistic, high detail"
    )


# Ajuste do FLUX.2 klein 4B (distilado): 8 passos, DDIM Trailing, guidance 1.
# Sempre enviado na requisição: a tela do Draw Things pode estar com outros
# valores (ex.: 32 passos, DPM++ 2M Karras, guidance 7) e aí a imagem sai
# corrompida (verificado em 09/12/2026). Mandar explícito torna a geração
# independente do que estiver aberto no app.
FLUX_AJUSTE = {"steps": 8, "sampler": "DDIM Trailing", "guidance_scale": 1, "shift": 3}

# Shift via API: máximo 12.0 (422 acima disso, provado 2026-12-11); na interface o preset usa 16.
# Presets de modelo decididos em 2026-12-11 (teste FLUX.3 x Krea 2 no M5 Max).
# Pedido de imagem sai completo: modelo, preset, tamanho retrato, seed e gates.
PRESETS_MODELO = {
    "flux3-rapido": {"modelo": "flux_3_klein_q8p.ckpt", "rotulo": "FLUX.3 [klein] destilado · rápido",
                     "steps": 8, "sampler": "Euler A Trailing", "guidance_scale": 1,
                     "shift": 12, "width": 896, "height": 1120},
    "flux3-capa": {"modelo": "flux_3_klein_q8p.ckpt", "rotulo": "FLUX.3 [klein] destilado · capa",
                   "steps": 16, "sampler": "Euler A Trailing", "guidance_scale": 1,
                   "shift": 12, "width": 896, "height": 1120},
    "krea2-retrato": {"modelo": "krea_2_turbo_q8p.ckpt", "rotulo": "Krea 2 Turbo · retrato pele",
                      "steps": 8, "sampler": "Euler A Trailing", "guidance_scale": 1,
                      "shift": 3, "width": 896, "height": 1120},
}

# Foto editorial "sem cara de IA" para carrosséis com profundidade.
# preset -> (trecho de câmera/composição). O resto é comum.
_BASE_FOTO_EDITORIAL = (
    "unretouched candid photograph from a real commercial editorial shoot, "
    "Canon EOS R5, natural light, true-to-life colors, natural asymmetry, "
    "real textures, faint film grain, no text, no logos, no writing, "
)
_NEG_FOTO_EDITORIAL = (
    "airbrushed, plastic skin, waxy, deformed face, extra fingers, distorted "
    "hands, text, letters, watermark, cartoon, 3d render, CGI, oversaturated, "
    "symmetrical, stock photo smile"
)
PRESETS_FOTO = {
    "retrato": "85mm f/1.8 lens, natural healthy skin with visible pores and fine hair strands, "
               "anatomically correct hands, subject in the upper two thirds, empty space in the lower third, ",
    "objeto": "50mm f/2 lens, close-up, shallow depth of field, subject in the upper center, "
              "empty surface in the lower third, ",
    "flatlay": "50mm lens, top-down flat lay, objects arranged naturally and slightly imperfect, soft shadows, ",
    "ambiente": "35mm lens, wide interior, leading lines, soft window light, empty lower third, ",
}
_TAMANHOS_FOTO = {"post": (1280, 1600), "cartao": (1280, 1600), "carrossel": (1280, 1600),
                  "story": (1088, 1920), "reels": (1088, 1920)}


def prompt_foto_editorial(cena, preset="retrato"):
    if preset not in PRESETS_FOTO:
        raise ValueError("Preset de foto desconhecido: " + str(preset)
                         + " (use " + ", ".join(PRESETS_FOTO) + ").")
    return _BASE_FOTO_EDITORIAL + PRESETS_FOTO[preset] + str(cena).strip()


def drawthings_disponivel(timeout=2):
    try:
        req = urllib.request.Request(DRAWTHINGS_URL + "/sdapi/v1/options",
                                     headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status == 200
    except Exception:
        return False


def _drawthings_app_vivo():
    """Só pergunta ao pgrep; não abre nem espera."""
    try:
        return subprocess.run(["/usr/bin/pgrep", "-x", "DrawThings"],
                              capture_output=True, timeout=2).returncode == 0
    except Exception:
        return False


def garantir_drawthings(espera=90):
    """Se a API local não responde, abre o Draw Things sozinho (sem roubar
    a tela) e espera o servidor subir. O passo único que sobra é o API
    Server ligado em HTTP/7860/localhost, já configurado no app; com o
    app fechado era isso que fazia a geração não sair."""
    if drawthings_disponivel():
        return True
    if time.time() - _DRAWTHINGS_FALHA["em"] < 30:
        return False  # falhou há pouco: não paga a espera em cada tela
    ja_aberto = _drawthings_app_vivo()
    if not ja_aberto:
        try:
            subprocess.run(["/usr/bin/open", "-gj", "-a", "Draw Things"],
                           capture_output=True, timeout=20)
        except Exception:
            _DRAWTHINGS_FALHA["em"] = time.time()
            return False
    # App já aberto sem API provavelmente está com o servidor desligado:
    # 5 s confirmam. Recém-aberto ganha 30 s (o app leva alguns segundos).
    limite = time.time() + min(espera, 5 if ja_aberto else 30)
    while time.time() < limite:
        if drawthings_disponivel():
            return True
        time.sleep(0.5)
    _DRAWTHINGS_FALHA["em"] = time.time()
    return False


def fechar_drawthings(runner=None, disponivel_fn=None, espera=15):
    """Fecha o Draw Things pra liberar memória antes do motor de vídeo.
    Só fecha se a API local estava respondendo (app aberto de verdade);
    devolve True só quando a API parou de responder."""
    disponivel = disponivel_fn or drawthings_disponivel
    if not disponivel():
        return False
    try:
        (runner or subprocess.run)(
            ["/usr/bin/osascript", "-e",
             'tell application "Draw Things" to quit'],
            capture_output=True, timeout=20)
    except Exception:
        return False
    limite = time.time() + espera
    while time.time() < limite:
        if not disponivel():
            return True
        time.sleep(0.5)
    return not disponivel()


def _post_drawthings(payload, timeout=600):
    req = urllib.request.Request(
        DRAWTHINGS_URL + "/sdapi/v1/txt2img",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read(60_000_000).decode("utf-8", "ignore"))
    except urllib.error.HTTPError as e:
        corpo = e.read().decode("utf-8", "ignore")[:500]
        raise RuntimeError(f"HTTP {e.code} do Draw Things: {corpo}") from e


def gerar_imagem_local(cena, formato="post", seed=None, post_fn=None, saida_dir=None, preset=None,
                       marca=None, variacao=0, _tentativa=0, preset_modelo=None, prompt_pronto=False):
    """Gera a imagem editorial no Draw Things (FLUX.2 klein local).
    Sem Draw Things acessível, levanta RuntimeError honesto com o passo
    para ligar; quem chama faz fallback para foto de banco.
    `preset` (retrato|objeto|flatlay|ambiente) usa o estilo de foto realista
    dos carrosséis com profundidade; sem preset, mantém o gosto VivioMed."""
    cena = str(cena or "").strip()
    if not cena:
        raise ValueError("Faltou a cena da imagem.")
    dirigido = None
    ajuste_modelo = PRESETS_MODELO.get(str(preset_modelo or "").lower())
    if preset_modelo and not ajuste_modelo:
        raise ValueError("Preset de modelo desconhecido: " + str(preset_modelo)
                         + " (use " + ", ".join(PRESETS_MODELO) + ").")
    if prompt_pronto:
        largura, altura = _TAMANHOS.get(str(formato or "post").lower(), _TAMANHOS["post"])
        prompt = cena
        negativo = ("text, letters, words, logo, watermark, brand marks, English signage, "
                    "American stock photo look, European street, flawless skin, airbrushed, "
                    "plastic skin, beauty retouch, perfect model skin, deformed hands, "
                    "extra fingers, cartoon, illustration, cluttered, amateur")
    elif str(marca or "").lower() == "rabisco":
        if "medical editorial" in cena.lower() or "dark charcoal" in cena.lower():
            raise ValueError("Prompt médico/editorial não entra no Rabisco. "
                             "Descreva o desenho no papel.")
        largura, altura = _TAMANHOS.get(str(formato or "post").lower(), _TAMANHOS["post"])
        prompt = prompt_imagem_rabisco(cena)
        negativo = ("text, letters, words, signature, red, color, dark background, "
                    "black background, charcoal background, medical, editorial "
                    "photography, magazine cover, lime green, photorealistic "
                    "person, 3d render, cartoon, clean vector lines, watermark")
    elif preset:
        largura, altura = _TAMANHOS_FOTO.get(str(formato or "post").lower(), _TAMANHOS_FOTO["post"])
        prompt = prompt_foto_editorial(cena, preset)
        negativo = _NEG_FOTO_EDITORIAL
        if marca and direcao:  # preset de foto + identidade da marca
            dirigido = direcao.expandir(marca, cena, plano=preset, variacao=variacao)
    else:
        largura, altura = _TAMANHOS.get(str(formato or "post").lower(), _TAMANHOS["post"])
        prompt = prompt_imagem_viviomed(cena)
        negativo = "text, letters, words, logo, watermark, smiling people, cartoon, illustration, cluttered, amateur"
        if direcao:  # padrão: VivioMed; WebDiet quando a marca da sessão pedir
            marca = marca or "viviomed"
            dirigido = direcao.expandir(marca, cena, variacao=variacao)
    if dirigido and dirigido["expandido"]:
        # pedido curto vira roteiro de ensaio completo (luz, lente, cor, composição)
        prompt, negativo = dirigido["prompt"], dirigido["negativo"] or negativo
    ajuste = {k: v for k, v in (ajuste_modelo or FLUX_AJUSTE).items()
              if k not in ("modelo", "rotulo")}
    if ajuste_modelo:
        largura, altura = ajuste.pop("width"), ajuste.pop("height")
    payload = {
        "prompt": prompt,
        # Com guidance 1 o Draw Things não roda o ramo incondicional: o
        # negativo não muda a imagem, mas ainda é tokenizado/encodado.
        # Mandar vazio (em vez de omitir) evita herdar o negativo da tela.
        "negative_prompt": ("" if float(ajuste.get("guidance_scale", 1)) <= 1.0
                            else negativo),
        "width": largura, "height": altura,
        "seed": int(seed) if seed is not None else -1,
        **ajuste,
    }
    if ajuste_modelo:
        # preset explícito vale de verdade: sem isto, "flux3-rapido" e
        # "krea2-retrato" só mudavam passos/tamanho e herdavam o modelo
        # que estivesse selecionado na tela do Draw Things.
        payload["model"] = ajuste_modelo["modelo"]
    # override_settings derruba a API do Draw Things (422, provado 2026-12-11):
    # o modelo vale o selecionado no app, o preset manda passos/shift/tamanho.
    if post_fn is None and not garantir_drawthings():
        raise RuntimeError(
            "O Draw Things não respondeu na API local (127.0.0.1:7860). "
            + DRAWTHINGS_PASSO)
    try:
        resposta = (post_fn or _post_drawthings)(payload)
    except Exception as e:
        raise RuntimeError(
            "O Draw Things não respondeu na API local (127.0.0.1:7860). "
            + DRAWTHINGS_PASSO + f" ({e})")
    imagens = (resposta or {}).get("images") or []
    if not imagens:
        raise RuntimeError(
            "O Draw Things respondeu sem imagem. Confira se o FLUX.2 klein "
            "está selecionado no app e tente de novo.")
    bruto = imagens[0]
    if isinstance(bruto, str) and "," in bruto and bruto.startswith("data:"):
        bruto = bruto.split(",", 1)[1]
    try:
        dados = base64.b64decode(bruto)
    except Exception:
        raise RuntimeError("A imagem do Draw Things veio ilegível (base64 quebrado).")
    destino = Path(saida_dir) if saida_dir else SAIDAS
    destino.mkdir(parents=True, exist_ok=True)
    nome = ("rabisco-" if str(marca or "").lower() == "rabisco" else "editorial-" if preset else "viviomed-") + datetime.now().strftime("%Y%m%d-%H%M%S%f") + ".png"
    arquivo = destino / nome
    arquivo.write_bytes(dados)
    resultado = {"arquivo": str(arquivo), "nome": nome, "prompt": prompt,
                 "cena": cena, "largura": largura, "altura": altura,
                 "marca": marca, "plano": (dirigido or {}).get("plano"),
                 "seed": payload["seed"], "preset_modelo": preset_modelo,
                 "ajuste": ajuste, "modelo_arquivo": (ajuste_modelo or {}).get("modelo"),
                 "fonte": "Draw Things · " + ((ajuste_modelo or {}).get("rotulo") or "FLUX.2 klein local")}
    if dirigido and dirigido["expandido"]:
        try:  # filtro de aparência: escuro e crocante, pretos estourados, mancha verde
            av = direcao.avaliar_aparencia(arquivo, marca)
        except Exception:
            av = None  # imagem ilegível para o Pillow: segue sem filtro
        if av:
            resultado["aparencia"] = av
            if not av["aprovado"] and _tentativa < 2:
                base = int(seed) if seed is not None else 1234567
                return gerar_imagem_local(
                    cena, formato, seed=base + 104729 * (_tentativa + 1), post_fn=post_fn,
                    saida_dir=saida_dir, preset=preset, marca=marca,
                    variacao=variacao + 1, _tentativa=_tentativa + 1)
    return resultado


# ------------------------------------------------------------ recorte do sujeito (macOS Vision)
RECORTE_SWIFT = Path(__file__).resolve().parent / "ferramentas" / "recorte-sujeito.swift"
RECORTE_BIN = Path(os.environ.get("TNT_RECORTE_BIN") or (Path.home() / "IA-Local" / "bin" / "recorte-sujeito"))


def garantir_recortador(compilar_fn=None):
    """Compila (uma vez) o recortador nativo do macOS. Devolve o caminho do binário.
    Usa o framework Vision do próprio sistema: nada é baixado nem enviado para fora."""
    if RECORTE_BIN.is_file() and RECORTE_BIN.stat().st_mtime >= RECORTE_SWIFT.stat().st_mtime:
        return RECORTE_BIN
    if sys.platform != "darwin":
        raise RuntimeError("O recorte do sujeito usa o Vision do macOS e só funciona no Mac.")
    if not RECORTE_SWIFT.is_file():
        raise RuntimeError("Faltou ferramentas/recorte-sujeito.swift no projeto.")
    RECORTE_BIN.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["/usr/bin/swiftc", "-O", str(RECORTE_SWIFT), "-o", str(RECORTE_BIN)]
    try:
        r = (compilar_fn or _rodar)(cmd, timeout=300)
    except Exception as e:
        raise RuntimeError("Não consegui compilar o recortador. Instale as Ferramentas de Linha de "
                           "Comando (xcode-select --install). Detalhe: " + str(e)[:200])
    if not RECORTE_BIN.is_file():
        raise RuntimeError("O recortador não foi gerado: " + str(r)[:200])
    return RECORTE_BIN


def recortar_sujeito(arquivo, saida=None, rodar_fn=None):
    """PNG com transparência: só o primeiro plano (pessoas e objetos) da foto.
    Devolve {arquivo, nome, sujeitos}. Levanta RuntimeError se não achar sujeito."""
    origem = Path(arquivo)
    if not origem.is_file():
        raise ValueError("Imagem de origem não encontrada para o recorte.")
    destino = Path(saida) if saida else origem.with_name(origem.stem + "-recorte.png")
    binario = garantir_recortador()
    r = (rodar_fn or subprocess.run)([str(binario), str(origem), str(destino)],
                                     capture_output=True, text=True, timeout=120)
    saida_txt = (getattr(r, "stdout", "") or "").strip()
    if getattr(r, "returncode", 1) != 0 or not destino.is_file():
        raise RuntimeError("Não achei um sujeito para recortar nessa imagem. "
                           + (saida_txt or str(getattr(r, "stderr", ""))[:160]))
    m = re.search(r"ok\s+(\d+)", saida_txt)
    return {"arquivo": str(destino), "nome": destino.name,
            "sujeitos": int(m.group(1)) if m else None}


def recortar_de_imagem(foto_url=None, imagem_b64=None, saidas=None, recortar_fn=None):
    """Recorte do sujeito numa foto que JÁ existe (do app, da busca ou enviada pelo Victor).
    Aceita /midia/<arquivo> ou uma imagem em data URL/base64. O resultado é guardado ao lado da foto
    e reaproveitado na próxima vez (mesma foto = mesmo recorte, sem rodar o Vision de novo)."""
    import base64
    pasta = Path(saidas) if saidas else SAIDAS
    pasta.mkdir(parents=True, exist_ok=True)
    if foto_url:
        nome = str(foto_url)
        if not nome.startswith("/midia/"):
            raise ValueError("Só fotos do app (/midia/...) ou a imagem enviada podem ser recortadas.")
        nome = nome[len("/midia/"):]
        if not re.match(r"^[A-Za-z0-9._-]+$", nome):
            raise ValueError("Nome de foto inválido.")
        origem = (pasta / nome)
        if not origem.is_file():
            raise ValueError("Foto não encontrada no Mac.")
    elif imagem_b64:
        txt = str(imagem_b64)
        if "," in txt[:100]:
            txt = txt.split(",", 1)[1]
        try:
            dados = base64.b64decode(txt, validate=False)
        except Exception:
            raise ValueError("Imagem inválida.")
        if len(dados) < 2000 or len(dados) > 20_000_000:
            raise ValueError("Imagem pequena ou grande demais para recortar.")
        ext = ".png" if dados[:8] == b"\x89PNG\r\n\x1a\n" else (".jpg" if dados[:3] == b"\xff\xd8\xff" else "")
        if not ext:
            raise ValueError("A imagem precisa ser PNG ou JPEG.")
        origem = pasta / ("tnt-origem-" + hashlib.sha1(dados).hexdigest()[:16] + ext)
        if not origem.is_file():
            origem.write_bytes(dados)
    else:
        raise ValueError("Faltou a foto para recortar.")
    destino = origem.with_name(origem.stem + "-recorte.png")
    if destino.is_file() and destino.stat().st_size > 1000:
        return {"nome": destino.name, "url": "/midia/" + destino.name, "sujeitos": None, "cache": True,
                "foto_url": "/midia/" + origem.name}
    r = (recortar_fn or recortar_sujeito)(str(origem), str(destino))
    return {"nome": r["nome"], "url": "/midia/" + r["nome"], "sujeitos": r.get("sujeitos"), "cache": False,
            "foto_url": "/midia/" + origem.name}


def gerar_foto_com_recorte(cena, preset="retrato", formato="post", seed=None,
                           gerar_fn=None, recortar_fn=None, saida_dir=None, marca=None):
    """Foto editorial local + recorte do sujeito, prontos para o efeito de profundidade."""
    extra = {"marca": marca} if marca else {}
    foto = (gerar_fn or gerar_imagem_local)(cena, formato=formato, seed=seed,
                                            saida_dir=saida_dir, preset=preset, **extra)
    recorte = (recortar_fn or recortar_sujeito)(foto["arquivo"])
    return {"foto": {**foto, "url": "/midia/" + foto["nome"]},
            "recorte": {**recorte, "url": "/midia/" + recorte["nome"]}}


def _drawthings_indisponivel(erro):
    """Erro de app fechado/ocupado/sem resposta: repetir na hora em cada
    tela só gasta minutos. Erro de geração (sem imagem, base64) não é."""
    texto = _norm(erro)
    sinais = ["nao respondeu", "connection", "refused", "timed out",
              "timeout", "indisponivel", "ocupado", "busy", "fora do ar",
              "desligada", "desligado", "503", "502", "urlopen", "reset"]
    return any(s in texto for s in sinais)


def gerar_ou_fallback(cena, formato="post", post_fn=None, saida_dir=None,
                      fotos_fn=None, log_path=None, marca=None, preset_modelo=None,
                      prompt_pronto=False, seed=None, sem_fallback=False):
    """Geração local é o caminho principal: 2 tentativas com seed nova
    antes de qualquer banco, erro real no log. Banco só entra aprovado
    na trava AAA; sem foto aprovada, devolve ok=False com o motivo, em
    vez de foto lixo."""
    if str(marca or "").lower() == "rabisco":
        sem_fallback = True  # Rabisco nunca cai pra foto de banco
    seed_base = int(seed) if seed is not None else int(hashlib.sha1(str(cena).encode()).hexdigest()[:8], 16) % 2_000_000_000
    aviso = ""
    for tentativa in range(2):
        try:
            imagem = gerar_imagem_local(cena, formato, seed=seed_base + tentativa * 7919,
                                        post_fn=post_fn, saida_dir=saida_dir,
                                        marca=marca, variacao=tentativa,
                                        preset_modelo=preset_modelo,
                                        prompt_pronto=prompt_pronto)
            return {"ok": True, "origem": "gerada_local", "imagem": imagem,
                    "fallback": False, "tentativas": tentativa + 1}
        except Exception as e:
            registrar_erro_drawthings(cena, e, log_path=log_path)
            aviso = str(e)
            if _drawthings_indisponivel(e):
                break  # app fora/ocupado: segunda tentativa igual não ajuda
    if sem_fallback:
        return {"ok": False, "origem": "sem_foto", "fallback": False,
                "aviso": f"Draw Things falhou ({_resumo_erro(aviso)}). Sem fallback de banco neste pedido.",
                "escolhida": None, "alternativas": []}
    try:
        busca = (fotos_fn or (lambda q: buscar_fotos_pontuadas(q)))(cena)
    except Exception as e:
        return {"ok": False, "origem": "sem_foto", "fallback": True,
                "aviso": (f"Draw Things falhou ({_resumo_erro(aviso)}). {e} "
                          f"Erro registrado em {LOG_MIDIA}."),
                "escolhida": None, "alternativas": []}
    candidatas = [busca.get("escolhida")] + list(busca.get("alternativas") or []) \
        + list(busca.get("fotos") or [])
    aprovadas, rejeicoes = [], []
    for foto in candidatas:
        if not isinstance(foto, dict) or not foto:
            continue
        if not isinstance(foto.get("nota"), (int, float)):
            foto = {**foto, "nota": pontuar_foto(foto, cena)[0]}
        aprovada, motivos = foto_banco_aprovada(foto, cena)
        if aprovada and foto not in aprovadas:
            aprovadas.append(foto)
        elif not aprovada and len(rejeicoes) < 3:
            rejeicoes.append("; ".join(motivos))
    if not aprovadas:
        return {"ok": False, "origem": "sem_foto", "fallback": True,
                "aviso": (f"Draw Things falhou ({_resumo_erro(aviso)}) e o banco "
                          f"só tinha foto reprovada na trava ({' | '.join(rejeicoes)}). "
                          f"Sem foto é melhor que foto fraca. Log: {LOG_MIDIA}."),
                "escolhida": None, "alternativas": []}
    return {"ok": True, "origem": "foto_banco", "fallback": True, "aviso": aviso,
            "escolhida": aprovadas[0], "alternativas": aprovadas[1:3]}


# ------------------------------------------------------------ fotos distintas por tela
# A mesma foto repetida na capa e nos slides foi o defeito provado no
# carrossel de 2026-12-09. Daqui pra frente: uma cena editorial distinta
# por tela (objeto, ângulo e enquadramento mudam), dedupe por hash/URL e
# tela sem foto antes de foto repetida.
_ANGULOS = [
    "hero close up of the object, three-quarter view, dramatic side light",
    "extreme macro detail of the object surface and material texture",
    "hand interacting with the object, gesture of use, cropped tight, no face",
    "side profile view of the object on a dark surface, long soft shadow",
    "wider environmental shot, object in its real setting, depth in the background",
    "top-down flat lay detail, object beside its companion tools, negative space",
    "low angle view, object against dark background, rim light on the edge",
    "over-the-shoulder detail, object in use, shallow depth of field",
    "close detail of the mechanism or moving part, metallic reflections",
    "object resting after use, quiet still life, soft window light from the side",
]


def _contexto_texto(ctx):
    if isinstance(ctx, dict):
        return " ".join(str(ctx.get(k) or "") for k in ("titulo", "corpo", "headline", "sub", "tag"))
    return str(ctx or "")


def cenas_distintas(cena_base, contextos):
    """Uma cena editorial em inglês por tela, todas distintas entre si.

    cena_base é o objeto do tema; contextos é a lista de telas (dict com
    titulo/corpo e, opcionalmente, "cena" própria do modelo, ou texto).
    O ângulo/enquadramento gira deterministicamente pela lista, então a
    mesma peça gera sempre as mesmas cenas e nenhuma se repete."""
    base = str(cena_base or "").strip().rstrip(".") or cena_editorial("")
    contextos = list(contextos or [])
    if not contextos:
        return [base]
    cenas, vistas = [], set()
    for i, ctx in enumerate(contextos):
        propria = ""
        if isinstance(ctx, dict):
            propria = str(ctx.get("cena") or "").strip().rstrip(".")
        objeto = propria or base
        cena = f"{objeto}, {_ANGULOS[i % len(_ANGULOS)]}"
        volta = 1
        while _norm(cena) in vistas:  # cena própria repetida ganha outro ângulo
            cena = f"{objeto}, {_ANGULOS[(i + volta) % len(_ANGULOS)]}, variation {volta}"
            volta += 1
        vistas.add(_norm(cena))
        cenas.append(cena[:300])
    return cenas


def contextos_do_spec(spec):
    """Telas que levam foto, na ordem: capa + TODOS os slides de texto.
    foto=False aqui é falha de rodada anterior (tela que ficou sem imagem),
    não decisão do Victor: refazer tenta de novo. Só sai quem tiver
    sem_foto_intencional=True. Slide dado/lista/fonte nunca leva foto.
    Cada contexto guarda o índice do slide (-1 = capa)."""
    spec = spec or {}
    capa = spec.get("capa") or {}
    contextos = [{"slide": -1, "rotulo": "capa",
                  "titulo": capa.get("headline") or "", "corpo": capa.get("sub") or "",
                  "cena": spec.get("cena_foto") or ""}]
    for i, slide in enumerate(spec.get("slides") or []):
        if (isinstance(slide, dict) and slide.get("tipo") == "texto"
                and not slide.get("sem_foto_intencional")):
            contextos.append({"slide": i, "rotulo": f"tela {i + 2}",
                              "titulo": slide.get("titulo") or "",
                              "corpo": slide.get("corpo") or "",
                              "cena": slide.get("cena") or ""})
    return contextos


def _hash_imagem(item):
    arquivo = (item or {}).get("arquivo")
    if arquivo:
        try:
            return hashlib.sha256(Path(arquivo).read_bytes()).hexdigest()
        except Exception:
            pass
    url = str((item or {}).get("url_local") or (item or {}).get("url") or "")
    return hashlib.sha256(url.encode()).hexdigest() if url else ""


def _url_da_imagem(item):
    url = str((item or {}).get("url_local") or (item or {}).get("url") or "")
    if url.startswith(("/midia/", "https://")):
        return url
    nome = str((item or {}).get("nome") or "")
    return "/midia/" + nome if nome else ""


def gerar_imagens_distintas(cenas, formato="post", gerar_fn=None, fotos_fn=None,
                            saida_dir=None, progresso_fn=None, log_path=None, marca=None):
    """Uma imagem por cena, nunca a mesma em duas telas, nunca foto lixo.

    Geração local é o caminho principal: 2 tentativas por tela com seed
    nova (hash repetido também tenta outra seed) antes de qualquer banco,
    erro real do Draw Things registrado no log. Se a geração falhar por
    Draw Things ocupado/indisponível, marca indisponível na rodada e não
    repete o mesmo erro em cada tela: as telas seguintes vão direto ao
    banco aprovado/sem foto, e no fim há uma nova tentativa pras telas
    que ficaram sem foto (se ela também falhar por indisponível, para).
    Banco só entra aprovado na trava AAA (foto_banco_aprovada), distinto
    por URL e hash. Sem geração e sem banco aprovado: tela sem foto, com
    aviso e o motivo resumido. Devolve lista alinhada às cenas:
    {url, cena, origem, aviso?} (url vazia = tela sem foto)."""
    cenas = [str(c or "").strip() for c in (cenas or [])]
    gerar = gerar_fn or (lambda cena, seed: gerar_imagem_local(
        cena, formato, seed=seed, saida_dir=saida_dir, marca=marca,
        variacao=int(seed or 0) % 97))  # seed muda a cada tentativa: muda também a variação do ensaio
    buscar = fotos_fn or (lambda cena: buscar_fotos_pontuadas(cena, quantas=8))
    imagens, hashes, urls = [], set(), set()
    dt_indisponivel, motivo_dt = False, ""

    def tentar_gerar(cena, seed):
        """(item|None, aviso, indisponivel) numa tentativa de geração."""
        try:
            img = gerar(cena, seed)
        except Exception as e:
            registrar_erro_drawthings(cena, e, log_path=log_path)
            return None, _resumo_erro(e), _drawthings_indisponivel(e)
        url, h = _url_da_imagem(img), _hash_imagem(img)
        if url and h not in hashes and url not in urls:
            hashes.add(h); urls.add(url)
            return ({"url": url, "cena": cena, "origem": "gerada_local",
                     "arquivo": img.get("arquivo") or "",
                     "nome": img.get("nome") or ""}, "", False)
        return None, "A geração repetiu a imagem de outra tela e foi descartada.", False

    def banco_aprovado(cena):
        """Foto de banco distinta E aprovada na trava, ou (None, motivo)."""
        try:
            busca = buscar(cena)
        except Exception as e:
            return None, f"Foto de banco não entrou: {_resumo_erro(e)}"
        candidatas = []
        if isinstance(busca, dict):
            candidatas = ([busca.get("escolhida")] + list(busca.get("alternativas") or [])
                          + list(busca.get("fotos") or []))
        elif isinstance(busca, list):
            candidatas = busca
        rejeicoes, aprovadas = [], []
        for foto in candidatas:
            if not isinstance(foto, dict) or not foto:
                continue
            if not isinstance(foto.get("nota"), (int, float)):
                foto = {**foto, "nota": pontuar_foto(foto, cena)[0]}
            aprovada, motivos = foto_banco_aprovada(foto, cena)
            if aprovada:
                aprovadas.append(foto)
            elif len(rejeicoes) < 3:
                rejeicoes.append(f"{(foto.get('titulo') or 'sem título')[:40]}: "
                                 + "; ".join(motivos))
        for foto in aprovadas:
            url, h = _url_da_imagem(foto), _hash_imagem(foto)
            if url and h not in hashes and url not in urls:
                hashes.add(h); urls.add(url)
                item = {"url": url, "cena": cena, "origem": "foto_banco",
                        "titulo": foto.get("titulo") or "",
                        "autor": foto.get("autor") or "",
                        "banco": foto.get("banco") or "",
                        "licenca": foto.get("licenca") or "",
                        "nota": foto.get("nota")}
                item["alternativas"] = [
                    {"titulo": f.get("titulo") or "", "url": _url_da_imagem(f),
                     "url_local": _url_da_imagem(f), "banco": f.get("banco") or "",
                     "licenca": f.get("licenca") or "", "autor": f.get("autor") or "",
                     "nota": f.get("nota")}
                    for f in aprovadas
                    if _url_da_imagem(f) and _url_da_imagem(f) not in urls]
                return item, ""
        if aprovadas:
            return None, "Banco aprovado só tinha foto já usada em outra tela."
        return None, ("Banco só tinha foto reprovada na trava de qualidade "
                      f"({' | '.join(rejeicoes)}).")

    for i, cena in enumerate(cenas):
        if progresso_fn:
            progresso_fn(i + 1, len(cenas), cena)
        seed = int(hashlib.sha1(f"{i}:{cena}".encode()).hexdigest()[:8], 16) % 2_000_000_000
        item, aviso = None, ""
        if dt_indisponivel:
            aviso = f"Draw Things indisponível nesta rodada ({motivo_dt})."
        else:
            for tentativa in range(2):
                item, erro, indisponivel = tentar_gerar(cena, seed + tentativa * 7919)
                if item is not None:
                    break
                aviso = erro
                if indisponivel:
                    dt_indisponivel, motivo_dt = True, erro
                    aviso = (f"Draw Things ocupado/indisponível ({erro}). "
                             f"Erro registrado em {LOG_MIDIA}.")
                    break
        if item is None:
            item, motivo_banco = banco_aprovado(cena)
            if item is None:
                aviso = (aviso + " " if aviso else "") + motivo_banco + \
                    " Tela sem foto: melhor que foto fraca ou repetida."
                item = {"url": "", "cena": cena, "origem": "sem_foto", "aviso": aviso}
                aviso = ""
            elif aviso:
                item["aviso"] = aviso
        imagens.append(item)

    if dt_indisponivel:
        # Uma nova tentativa no fim pras telas sem foto: se o Draw Things
        # voltou, preenche; se segue indisponível, para na primeira.
        for i, item in enumerate(imagens):
            if item.get("origem") != "sem_foto":
                continue
            seed = int(hashlib.sha1(f"{i}:{cenas[i]}".encode()).hexdigest()[:8], 16) \
                % 2_000_000_000 + 2 * 7919
            novo, erro, indisponivel = tentar_gerar(cenas[i], seed)
            if novo is not None:
                imagens[i] = novo
            elif indisponivel:
                break
    return imagens


def injetar_fotos_no_spec(spec, imagens):
    """Spec novo com foto distinta por tela: capa em spec.foto, cada slide
    de texto com foto ganha foto_url própria e a cena registrada. URL
    repetida ou imagem que faltou vira tela sem foto, nunca repetida.
    Slide dado/lista/fonte sai sem foto_url."""
    novo = copy.deepcopy(spec or {})
    contextos = contextos_do_spec(novo)
    imagens = list(imagens or [])
    urls_usadas = set()
    for ctx, imagem in zip(contextos, imagens):
        url = _url_da_imagem(imagem) if isinstance(imagem, dict) else ""
        if url and url in urls_usadas:
            url = ""
        if url:
            urls_usadas.add(url)
        cena = str((imagem or {}).get("cena") or "") if isinstance(imagem, dict) else ""
        if ctx["slide"] < 0:  # capa
            if url:
                novo["foto"] = url
                if str(novo.get("layout") or "").lower() in ("", "tipografico", "tipográfico", "limpo"):
                    novo["layout"] = "sobre"
                credito = credito_da_foto(imagem) if isinstance(imagem, dict) else ""
                if credito:
                    novo["credito"] = credito
                elif _credito_local(novo.get("credito")):
                    novo.pop("credito", None)
            else:
                novo.pop("foto", None)
        else:
            slide = novo["slides"][ctx["slide"]]
            if cena:
                slide["cena"] = cena[:300]
            if url:
                slide["foto"] = True
                slide["foto_url"] = url
                slide.pop("foto_falhou", None)
            else:
                # Sem imagem NESTA rodada; foto_falhou marca que não foi
                # escolha: a próxima mágica tenta esta tela de novo.
                slide["foto"] = False
                slide["foto_falhou"] = True
                slide.pop("foto_url", None)
    for slide in novo.get("slides") or []:
        if isinstance(slide, dict) and slide.get("tipo") != "texto":
            slide.pop("foto_url", None)
            slide.pop("cena", None)
    return novo



# ------------------------------------------------------------ Reels
def _limpar_marcacao(s):
    return re.sub(r"\s+", " ", str(s or "").replace("*", "").replace("|", " ")).strip()


def telas_do_spec(spec, manchete="", numero="", fonte=""):
    """Telas do Reels a partir da peça: capa, achado/número, slides e fonte.
    Leitura generosa: quem chama usa 6,5-7,5s por tela."""
    spec = spec or {}
    capa = spec.get("capa") or {}
    telas = [{
        "tag": _limpar_marcacao(capa.get("tag")) or "VivioMed",
        "titulo": _limpar_marcacao(capa.get("headline") or manchete),
        "corpo": _limpar_marcacao(capa.get("sub")),
    }]
    if numero:
        telas.append({"tag": "O número", "titulo": _limpar_marcacao(numero),
                      "corpo": _limpar_marcacao(capa.get("sub"))})
    for slide in spec.get("slides") or []:
        tipo = slide.get("tipo")
        if tipo == "dado":
            barras = "; ".join(
                f"{_limpar_marcacao(b.get('rotulo'))}: {_limpar_marcacao(b.get('texto'))}"
                for b in slide.get("barras") or [])
            telas.append({"tag": _limpar_marcacao(slide.get("tag")) or "O dado",
                          "titulo": _limpar_marcacao(slide.get("numero")),
                          "corpo": _limpar_marcacao(slide.get("rotulo")) +
                                   (". " + barras if barras else "")})
        elif tipo == "lista":
            telas.append({"tag": _limpar_marcacao(slide.get("tag")) or "Na prática",
                          "titulo": _limpar_marcacao(slide.get("titulo")),
                          "corpo": " · ".join(_limpar_marcacao(i) for i in slide.get("itens") or [])})
        elif tipo == "fonte":
            telas.append({"tag": "Fonte", "titulo": _limpar_marcacao(slide.get("titulo")) or "De onde vem isso",
                          "corpo": _limpar_marcacao(slide.get("citacao"))})
        elif tipo == "texto":
            telas.append({"tag": _limpar_marcacao(slide.get("tag")) or "O achado",
                          "titulo": _limpar_marcacao(slide.get("titulo")),
                          "corpo": _limpar_marcacao(slide.get("corpo"))})
    if fonte and not any(t["tag"] == "Fonte" for t in telas):
        telas.append({"tag": "Fonte", "titulo": "De onde vem isso",
                      "corpo": _limpar_marcacao(fonte)})
    if spec.get("text") and not telas[0]["titulo"]:
        telas[0]["titulo"] = _limpar_marcacao(spec.get("text"))
    return [t for t in telas if t["titulo"]][:6] or telas[:1]


_FONTES_SERIF = [
    os.environ.get("VIVIOMED_FONT_SERIF") or "",
    str(Path(__file__).resolve().parent / "fontes-video" / "Fraunces-SemiBold.ttf"),
    str(Path.home() / "Projetos/texto-no-traco/fontes-video/Fraunces-SemiBold.ttf"),
    str(Path.home() / "Library/Fonts/Fraunces.ttf"),
    "/Library/Fonts/Fraunces.ttf",
    "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
    "/System/Library/Fonts/Supplemental/Georgia.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
]
_FONTES_SANS = [
    os.environ.get("VIVIOMED_FONT_SANS") or "",
    str(Path(__file__).resolve().parent / "fontes-video" / "DMSans-Regular.ttf"),
    str(Path.home() / "Projetos/texto-no-traco/fontes-video/DMSans-Regular.ttf"),
    str(Path.home() / "Library/Fonts/DMSans.ttf"),
    "/Library/Fonts/DMSans.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]


def _fonte(tamanho, serif=True):
    from PIL import ImageFont
    for caminho in (_FONTES_SERIF if serif else _FONTES_SANS):
        if caminho and Path(caminho).exists():
            try:
                return ImageFont.truetype(caminho, tamanho)
            except Exception:
                continue
    return ImageFont.load_default()


def _quebrar(draw, texto, fonte, largura_max):
    palavras, linhas, atual = str(texto or "").split(), [], ""
    for palavra in palavras:
        teste = (atual + " " + palavra).strip()
        if draw.textlength(teste, font=fonte) <= largura_max or not atual:
            atual = teste
        else:
            linhas.append(atual); atual = palavra
    if atual:
        linhas.append(atual)
    return linhas


def png_texto_reels(tela, caminho, largura=1080, altura=1920):
    """PNG transparente da tela: véu preto embaixo, tag lima, manchete em
    Fraunces (ou serifada do sistema), corpo claro e @vivio.med.
    Texto nunca é gerado por difusão; entra aqui, com fonte real."""
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
    desenho = ImageDraw.Draw(img)
    # véu: preto #121418 subindo de baixo, para o texto respirar sobre a foto
    topo_veu = int(altura * 0.42)
    for y in range(topo_veu, altura):
        alpha = int(235 * ((y - topo_veu) / (altura - topo_veu)) ** 1.35)
        desenho.line([(0, y), (largura, y)], fill=(18, 20, 24, alpha))
    margem = 84
    largura_texto = largura - 2 * margem
    f_tag = _fonte(34, serif=False)
    f_titulo = _fonte(92, serif=True)
    f_corpo = _fonte(44, serif=False)
    f_handle = _fonte(36, serif=False)
    linhas_titulo = _quebrar(desenho, tela.get("titulo"), f_titulo, largura_texto)[:5]
    linhas_corpo = _quebrar(desenho, tela.get("corpo"), f_corpo, largura_texto)[:5]
    altura_bloco = 54 + len(linhas_titulo) * 108 + 26 + len(linhas_corpo) * 60
    y = altura - 210 - altura_bloco
    desenho.rectangle([margem, y, margem + 72, y + 8], fill=(198, 244, 50, 255))
    y += 30
    desenho.text((margem, y), str(tela.get("tag") or "VivioMed").upper(),
                 font=f_tag, fill=(198, 244, 50, 255))
    y += 62
    for linha in linhas_titulo:
        desenho.text((margem, y), linha, font=f_titulo, fill=(244, 243, 239, 255))
        y += 108
    y += 14
    for linha in linhas_corpo:
        desenho.text((margem, y), linha, font=f_corpo, fill=(220, 222, 226, 255))
        y += 60
    desenho.text((margem, altura - 132), "@vivio.med", font=f_handle,
                 fill=(198, 244, 50, 255))
    img.save(caminho)
    return caminho


def _baixar_para(url, destino):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        dados = resp.read(25_000_000)
    Path(destino).write_bytes(dados)
    return destino


def _rodar(cmd, timeout=900):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg falhou: " + (r.stderr or "")[-600:])
    return r


def render_reels(spec, fotos, saida_dir=None, duracao_tela=6.8, manchete="",
                 numero="", fonte="", nome=None, ffmpeg=None,
                 progresso_fn=None):
    """Reels vertical com o movimento aprovado: push-in lento contínuo,
    pan suave, texto subindo com fade separado da foto, crossfade entre
    telas. Uma foto distinta por tela quando há fotos; se faltar, varia
    corte e direção do pan e avisa. Sem música."""
    ffmpeg = ffmpeg or shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg não encontrado neste Mac. Instale com: brew install ffmpeg")
    try:
        import PIL  # noqa: F401
    except Exception:
        raise RuntimeError(
            "Pillow não encontrado no Python deste Mac (o texto do Reels é "
            "desenhado com fonte real). Instale com: python3 -m pip install Pillow")
    fotos = [f for f in (fotos or []) if f]
    if not fotos:
        raise ValueError("Reels precisa de pelo menos uma foto ou imagem gerada.")
    telas = telas_do_spec(spec, manchete=manchete, numero=numero, fonte=fonte)
    destino = Path(saida_dir) if saida_dir else SAIDAS
    destino.mkdir(parents=True, exist_ok=True)
    nome = nome or ("viviomed-reels-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".mp4")
    arquivo = destino / nome
    fps, cross = 30, 0.6
    frames = max(30, int(duracao_tela * fps))
    with tempfile.TemporaryDirectory(prefix="viviomed-reels-") as tmp:
        tmp = Path(tmp)
        arquivos_foto = []
        for i, foto in enumerate(fotos):
            foto = foto.get("url_local") or foto.get("url") if isinstance(foto, dict) else foto
            if str(foto).startswith("/midia/"):
                arquivos_foto.append(str((SAIDAS / Path(str(foto)).name)))
            elif str(foto).startswith("http"):
                ext = ".jpg" if ".png" not in str(foto).lower() else ".png"
                arquivos_foto.append(_baixar_para(foto, tmp / f"foto{i}{ext}"))
            else:
                arquivos_foto.append(str(foto))
        segmentos = []
        for i, tela in enumerate(telas):
            if progresso_fn:
                progresso_fn({"etapa": "montagem",
                              "mensagem": f"Montando a cena {i + 1} de {len(telas)} do Reels…",
                              "atual": i + 1, "total": len(telas)})
            foto = arquivos_foto[i % len(arquivos_foto)]
            png = tmp / f"texto{i}.png"
            png_texto_reels(tela, png)
            direcao = 1 if i % 2 == 0 else -1
            zoom = "min(1+0.0011*on,1.14)"
            pan_x = f"iw/2-(iw/zoom/2)+{direcao}*sin(on/{frames}*3.14159)*26"
            filtro = (
                "[0:v]scale=1620:2880:force_original_aspect_ratio=increase,"
                "crop=1620:2880,"
                f"zoompan=z='{zoom}':x='{pan_x}':y='ih/2-(ih/zoom/2)'"
                f":d={frames}:s=1080x1920:fps={fps},setsar=1[bg];"
                "[1:v]format=rgba,"
                f"fade=t=in:st=0.5:d=0.9:alpha=1,"
                f"fade=t=out:st={max(0.6, duracao_tela - 0.7):.2f}:d=0.6:alpha=1[tx];"
                "[bg][tx]overlay=x=0:"
                "y='44*(1-min(max((t-0.5)/0.9\\,0)\\,1))':shortest=1,"
                "format=yuv420p[v]"
            )
            seg = tmp / f"seg{i}.mp4"
            _rodar([ffmpeg, "-y", "-i", str(foto), "-loop", "1", "-i", str(png),
                    "-filter_complex", filtro, "-map", "[v]",
                    "-t", f"{duracao_tela:.2f}", "-r", str(fps),
                    "-c:v", "libx264", "-crf", "18", "-preset", "medium",
                    "-an", str(seg)])
            segmentos.append(seg)
        if len(segmentos) == 1:
            filtro_final = "[0:v]format=yuv420p[v]"
            entradas = ["-i", str(segmentos[0])]
        else:
            entradas = []
            for seg in segmentos:
                entradas += ["-i", str(seg)]
            partes, atual = [], "[0:v]"
            for i in range(1, len(segmentos)):
                offset = i * duracao_tela - cross * i
                saida = f"[x{i}]"
                partes.append(
                    f"{atual}[{i}:v]xfade=transition=fade:duration={cross}:"
                    f"offset={offset:.2f}{saida}")
                atual = saida
            filtro_final = ";".join(partes) + f";{atual}format=yuv420p[v]"
        duracao_total = len(segmentos) * duracao_tela - cross * (len(segmentos) - 1)
        _rodar([ffmpeg, "-y", *entradas,
                "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
                "-filter_complex", filtro_final,
                "-map", "[v]", "-map", f"{len(segmentos)}:a",
                "-t", f"{duracao_total:.2f}",
                "-c:v", "libx264", "-profile:v", "high", "-crf", "18",
                "-preset", "medium", "-c:a", "aac", "-b:a", "128k",
                "-movflags", "+faststart", str(arquivo)])
    return {
        "arquivo": str(arquivo), "nome": nome, "duracao": round(duracao_total, 1),
        "telas": len(telas), "resolucao": "1080x1920", "sem_musica": True,
        "fotos_distintas": min(len(arquivos_foto), len(telas)),
        "aviso": ("" if len(arquivos_foto) >= len(telas) else
                  "Faltou foto distinta para cada tela; variei corte e pan. "
                  "Busque mais fotos ou gere imagens para fechar no padrão."),
    }


# ------------------------------------------------------------ vídeo automático
# Menu Vídeo: Victor escolhe a cada vídeo o modo, e o modo escolhido é o
# que roda, sem aviso surpresa depois:
# - "camera": imagens no Draw Things + movimento de câmera na montagem.
# - "animada": clipe animado por cena gerado automaticamente no ComfyUI
#   local. Motor padrão: LTX local (escolha do Victor); Wan só se ele
#   trocar nas configurações. Sem modelo, para e diz o que falta, com
#   instalação em um toque. Nunca finge cena animada.
VIDEO_TAMANHOS = {"1080x1920": (1080, 1920), "1080x1350": (1080, 1350),
                  "1080x1080": (1080, 1080)}
VIDEO_QUALIDADES = {"rascunho": {"crf": 24, "preset": "veryfast"},
                    "boa": {"crf": 18, "preset": "medium"},
                    "maxima": {"crf": 14, "preset": "slow"}}
VIDEO_MODELOS_IMAGEM = ("drawthings",)
VIDEO_MODOS = ("animada", "camera")
VIDEO_MOTORES = ("ltx", "wan")  # LTX é o padrão; Wan é alternativa
VIDEO_MODELOS_VIDEO = VIDEO_MODOS  # compat: nome antigo da config
ROTEIRO_VIDEO_EXEMPLO = (
    "Imagina uma IA que entende 100% do contexto médico.\n"
    "Que sabe a ciência por trás de cada decisão. Que lê o paciente "
    "inteiro, não só a pergunta que você fez.\n"
    "Que sugere o caminho certo, e sabe dizer por que. E quando não "
    "sabe, ela fala que não sabe.\n"
    "Isso muda a consulta. Você volta a olhar pro paciente, e a "
    "máquina cuida do resto.\n"
    "Eu acho que a medicina vai pra aí. E quem entender isso "
    "primeiro, sai na frente.")
# Cenas do roteiro conceitual aprovado: imagem + movimento LTX prontos.
_CENAS_CONCEITUAIS = [
    ("contexto medico", "Uma IA que entende o *contexto* médico",
     "Dark quiet medical consultation room at night, empty desk and two chairs, "
     "a thin thread of lime green light drawing delicate connecting lines in "
     "the air above the desk, editorial photography, shallow depth of field, "
     "clean dark background, premium soft side light, deep negative space in "
     "the lower half for text, cinematic, no people, no text, no logos, no screens",
     "Cinematic slow dolly forward, lime light thread draws itself and "
     "connects points of light one by one, particles drifting, furniture "
     "still and solid, no morphing, no text"),
    ("ciencia por tras", "Ela lê o paciente *inteiro*",
     "Editorial close-up of a printed lab report and a stethoscope on a dark "
     "matte surface, paper text completely blurred and unreadable, soft lime "
     "green light reflection along the edge of the paper, shallow depth of "
     "field, premium dramatic side light, negative space at the bottom, "
     "cinematic, no people, no readable text, no logos",
     "Slow push-in, lime light reflection travels along the paper edge like "
     "a scan, dust particles in side light, objects still, text blurred, "
     "no warping, no readable text"),
    ("caminho certo", "Sugere o caminho. E diz *por quê*.",
     "A single path of lime green light opening through darkness and "
     "splitting at a fork, one branch glowing bright and continuing, the "
     "other fading out, abstract editorial scene, dark clean background, "
     "premium cinematic light, deep negative space in the lower half, "
     "no people, no text, no signs, no logos",
     "Light path flows forward like a river, camera glides above it, one "
     "branch ignites and continues, the other fades to black, particles "
     "rising, smooth continuous motion, no text"),
    ("olhar pro paciente", "Você volta a olhar pro *paciente*",
     "Doctor seen from behind in soft silhouette, seated and looking at a "
     "patient sitting across from him, warm gentle light between them, dark "
     "calm consultation room, editorial photography, shallow depth of field, "
     "faces not visible, subtle lime green accent in background light, "
     "negative space at the bottom, cinematic, no text, no logos, no screens",
     "Camera slowly arcs to the side, warm light breathes between doctor "
     "and patient, anatomy correct and almost motionless, faces never "
     "visible, no talking, no deformed hands, no text"),
    ("medicina vai pra ai", "A medicina vai pra *aí*",
     "Dark horizon with a thin line of lime green light rising like a "
     "restrained dawn, vast clean negative space, minimal editorial "
     "composition, premium cinematic light, deep black sky, space in the "
     "lower half for text, no people, no text, no logos",
     "Lime light line rises and draws itself across the horizon, glow "
     "breathes, particles drift upward, camera slowly tilts up, smooth "
     "continuous motion, no text"),
]


class VideoErro(RuntimeError):
    """Falha de etapa do vídeo, com a etapa nomeada em português."""
    def __init__(self, etapa, mensagem, instalavel=False, faltando=None,
                 cancelado=False):
        super().__init__(mensagem)
        self.etapa = etapa
        self.mensagem = mensagem
        self.instalavel = bool(instalavel)
        self.faltando = list(faltando or [])
        self.cancelado = bool(cancelado)


class VideoCancelado(VideoErro):
    """Cancelamento pedido por Victor: para de verdade, sem virar erro."""
    def __init__(self, etapa="clipes"):
        super().__init__(
            etapa,
            "Cancelado por você. Parei a produção e limpei a fila; "
            "nada continua rodando.",
            cancelado=True)


def _checar_cancelamento(cancel_event=None, etapa="clipes"):
    if cancel_event is not None and cancel_event.is_set():
        raise VideoCancelado(etapa)


def estimar_video(cfg):
    """Estimativa honesta antes de produzir. LTX bf16 em cena animada é
    pesado mesmo no M5 Max; qualidade Boa gera em 720p e a montagem sobe
    pra entrega, Máxima gera cheia e demora muito mais."""
    cfg = dict(cfg or {})
    cenas = max(1, int(cfg.get("cenas") or 5))
    tempo = float(cfg.get("tempo_cena") or 6.5)
    if cfg.get("modo_video") != "animada":
        min_cena, max_cena = 0.1, 0.4
        resolucao = cfg.get("tamanho") or "1080x1920"
    elif cfg.get("qualidade") == "maxima":
        fator = max(0.6, tempo / 6.5)
        min_cena, max_cena = 8 * fator, 15 * fator
        resolucao = cfg.get("tamanho") or "1080x1920"
    elif cfg.get("qualidade") == "rascunho":
        fator = max(0.6, tempo / 6.5)
        min_cena, max_cena = 1 * fator, 2.5 * fator
        resolucao = "512×896 (monta em " + str(cfg.get("tamanho") or "1080x1920").replace("x", "×") + ")"
    else:
        fator = max(0.6, tempo / 6.5)
        min_cena, max_cena = 2.5 * fator, 5 * fator
        resolucao = "720×1280 (monta em " + str(cfg.get("tamanho") or "1080x1920").replace("x", "×") + ")"
    return {
        "min_por_cena_min": round(min_cena, 1),
        "max_por_cena_min": round(max_cena, 1),
        "min_total_min": round(min_cena * cenas, 1),
        "max_total_min": round(max_cena * cenas, 1),
        "resolucao_geracao": resolucao,
        "aviso": ("Máxima gera em resolução cheia e demora muito."
                  if cfg.get("modo_video") == "animada"
                  and cfg.get("qualidade") == "maxima" else ""),
    }


def validar_config_video(payload):
    """Normaliza a configuração da tela Vídeo. Valor fora do menu volta
    pro padrão seguro; roteiro vazio é erro claro."""
    p = dict(payload or {})
    roteiro = str(p.get("roteiro") or "").strip()
    if not roteiro:
        raise VideoErro("roteiro", "Escreva o roteiro do vídeo antes de produzir.")
    def _int(nome, padrao, minimo, maximo):
        try:
            return max(minimo, min(maximo, int(p.get(nome) or padrao)))
        except (TypeError, ValueError):
            return padrao
    def _float(nome, padrao, minimo, maximo):
        try:
            return max(minimo, min(maximo, float(p.get(nome) or padrao)))
        except (TypeError, ValueError):
            return padrao
    tamanho = str(p.get("tamanho") or "1080x1920")
    qualidade = str(p.get("qualidade") or "boa").lower()
    bruto_modo = str(p.get("modo_video") or "animada").lower()
    if bruto_modo in ("ltx", "wan"):  # config antiga: motor virou modo
        bruto_modo = "animada"
    modo_video = {"animada": "animada", "camera": "camera",
                  "câmera": "camera"}.get(bruto_modo, "animada")
    motor = str(p.get("motor_video") or p.get("motor") or "ltx").lower()
    if motor not in VIDEO_MOTORES:
        motor = "ltx"
    cfg = {
        "roteiro": roteiro[:6000],
        "cenas": _int("cenas", 5, 1, 8),
        "modelo_imagem": "drawthings",
        "modo_video": modo_video,
        "modelo_video": modo_video,
        "motor_video": motor,
        "usar_imagens_salvas": p.get("usar_imagens_salvas") is True,
        "qualidade": qualidade if qualidade in VIDEO_QUALIDADES else "boa",
        "tamanho": tamanho if tamanho in VIDEO_TAMANHOS else "1080x1920",
        "tempo_cena": _float("tempo_cena", 6.5, 3.0, 10.0),
        "texto": p.get("texto") is not False,
        "assinatura": p.get("assinatura") is not False,
    }
    cfg["tempo_total"] = round(cfg["cenas"] * cfg["tempo_cena"], 1)
    cfg["estimativa"] = estimar_video(cfg)
    return cfg


def cenas_do_roteiro(roteiro, quantas=5):
    """Uma cena por linha do roteiro (ou por frase, se vier bloco único).
    Devolve narração, texto curto de tela, prompt de imagem e prompt de
    movimento LTX. O roteiro conceitual aprovado usa as cenas prontas."""
    linhas = [l.strip() for l in str(roteiro or "").splitlines() if l.strip()]
    if len(linhas) < 2:
        linhas = [s.strip() for s in re.split(r"(?<=[.!?])\s+", str(roteiro or "")) if s.strip()]
    if not linhas:
        raise VideoErro("roteiro", "Escreva o roteiro do vídeo antes de produzir.")
    quantas = max(1, min(8, int(quantas or len(linhas))))
    # agrupa ou repete com ângulo novo até fechar o número pedido
    base = list(linhas)
    while len(base) < quantas:
        base.append(base[len(base) % len(linhas)])
    grupos = []
    for i in range(quantas):
        inicio = round(i * len(base) / quantas)
        fim = max(inicio + 1, round((i + 1) * len(base) / quantas))
        grupos.append(" ".join(base[inicio:fim]))
    cenas = []
    for i, narracao in enumerate(grupos):
        pronta = next((c for c in _CENAS_CONCEITUAIS
                       if c[0] in _norm(narracao)), None)
        if pronta:
            texto_tela, cena_img, movimento = pronta[1], pronta[2], pronta[3]
        else:
            palavras = _limpar_marcacao(narracao).split()
            texto_tela = " ".join(palavras[:7]).rstrip(",;:") + ("…" if len(palavras) > 7 else "")
            cena_img = cena_editorial(narracao)
            movimento = ("Slow cinematic camera movement, light breathing "
                         "through the scene, particles drifting, objects "
                         "solid and anatomically correct, smooth continuous "
                         "motion, no text, no logos, no morphing")
        cenas.append({"numero": i + 1, "narracao": narracao,
                      "texto_tela": texto_tela, "cena": cena_img,
                      "movimento": movimento})
    # imagem distinta por cena mesmo com roteiro repetido
    distintas = cenas_distintas(cenas[0]["cena"],
                                [{"cena": c["cena"]} for c in cenas])
    for cena, distinta in zip(cenas, distintas):
        cena["cena"] = distinta
    return cenas


def _clipes_existentes(quantas, saidas=None):
    """Clipes animados já gerados (LTX manual hoje): clipeN na pasta de
    clipes ou CenaN.mp4 nas saídas. Só vale se tiver todos."""
    base = Path(saidas) if saidas else SAIDAS
    clipes = []
    for i in range(1, quantas + 1):
        achado = None
        for caminho in (base / "ia-contexto-clipes" / f"clipe{i}.mp4",
                        base / "ia-contexto-clipes" / f"clipe{i}.mov",
                        base / f"Cena{i}.mp4", base / f"cena{i}.mp4"):
            if caminho.is_file() and caminho.stat().st_size > 0:
                achado = caminho
                break
        if not achado:
            return []
        clipes.append(str(achado))
    return clipes


def imagens_salvas_cenas(quantas, saidas=None):
    """Cena1.png..CenaN.png já salvas nas saídas (base da produção atual
    do Victor). Devolve (imagens, faltando) com nomes exatos."""
    base = Path(saidas) if saidas else SAIDAS
    imagens, faltando = [], []
    for i in range(1, quantas + 1):
        achada = next((c for c in (base / f"Cena{i}.png", base / f"cena{i}.png",
                                   base / f"Cena{i}.jpg", base / f"cena{i}.jpg")
                       if c.is_file() and c.stat().st_size > 0), None)
        imagens.append(str(achada) if achada else "")
        if not achada:
            faltando.append(f"Cena{i}.png")
    return imagens, faltando


def png_texto_video(cena, caminho, largura, altura, assinatura=False):
    """Texto grande de Reels: Fraunces ~104px em 1080 de largura, palavra
    entre *asteriscos* em lima, véu preto embaixo. Sem fonte real, para
    com erro em vez de texto minúsculo."""
    from PIL import Image, ImageDraw, ImageFont
    escala = largura / 1080.0
    caminho_fonte = next((c for c in _FONTES_SERIF if c and Path(c).exists()), "")
    caminho_apoio = next((c for c in _FONTES_SANS if c and Path(c).exists()), "")
    if not caminho_fonte:
        raise VideoErro("montagem",
                        "Fonte Fraunces não encontrada no pacote do app "
                        "(fontes-video). Sem fonte real o texto sairia "
                        "minúsculo, então parei antes de montar.")
    img = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
    desenho = ImageDraw.Draw(img)
    topo_veu = int(altura * 0.45)
    for y in range(topo_veu, altura):
        alpha = int(215 * ((y - topo_veu) / max(1, altura - topo_veu)) ** 1.3)
        desenho.line([(0, y), (largura, y)], fill=(18, 20, 24, alpha))
    fonte = ImageFont.truetype(caminho_fonte, int(104 * escala))
    margem = int(90 * escala)
    palavras = [(b.strip("*"), b.startswith("*"))
                for b in str(cena.get("texto_tela") or "").split()]
    linhas, atual = [], []
    for palavra in palavras:
        teste = " ".join(p for p, _ in atual + [palavra])
        if desenho.textlength(teste, font=fonte) <= largura - 2 * margem or not atual:
            atual.append(palavra)
        else:
            linhas.append(atual); atual = [palavra]
    if atual:
        linhas.append(atual)
    altura_linha = int(124 * escala)
    y = altura - int(300 * escala) - altura_linha * len(linhas)
    desenho.rectangle([margem, y - int(46 * escala),
                       margem + int(76 * escala), y - int(38 * escala)],
                      fill=(198, 244, 50, 255))
    espaco = desenho.textlength(" ", font=fonte)
    for linha in linhas:
        largura_linha = sum(desenho.textlength(p, font=fonte) for p, _ in linha) \
            + espaco * (len(linha) - 1)
        x = (largura - largura_linha) / 2
        for palavra, destaque in linha:
            desenho.text((x, y), palavra, font=fonte,
                         fill=((198, 244, 50) if destaque else (244, 243, 239)) + (255,))
            x += desenho.textlength(palavra, font=fonte) + espaco
        y += altura_linha
    if assinatura and caminho_apoio:
        fonte_ass = ImageFont.truetype(caminho_apoio, int(44 * escala))
        texto_ass = "vivio med  ·  @vivio.med"
        largura_ass = desenho.textlength(texto_ass, font=fonte_ass)
        desenho.text(((largura - largura_ass) / 2, altura - int(170 * escala)),
                     texto_ass, font=fonte_ass, fill=(244, 243, 239, 235))
    img.save(caminho)
    return caminho


# ------------------------------------------------- cena animada (ComfyUI)
# Motor padrão: LTX local. O LTX-2.5 do LTX Desktop fica em formato
# dividido próprio (transformer + encoder Gemma), que o ComfyUI não
# carrega como checkpoint; então o essencial instalável em um toque é o
# checkpoint LTX compatível com ComfyUI E com o Mac: nada de fp8, o
# MPS (GPU da Apple) não tem float8 e a cena morre na execução com
# "Undefined type Float8_e4m3fn". Então é o 13B distilled bf16
# (28,6 GB) + t5xxl fp16 (9,8 GB) = 38,4 GB. Wan fica
# como alternativa, só se Victor trocar o motor nas configurações.
MODELO_LTX_ESSENCIAL = [
    {"nome": "ltxv-13b-0.9.8-distilled.safetensors", "pasta": "checkpoints",
     "url": ("https://huggingface.co/Lightricks/LTX-Video/resolve/main/"
             "ltxv-13b-0.9.8-distilled.safetensors"),
     "gb": 28.6, "rotulo": "LTX-Video 13B distilled compatível com Mac (motor LTX local)"},
    {"nome": "t5xxl_fp16.safetensors", "pasta": "text_encoders",
     "url": ("https://huggingface.co/comfyanonymous/flux_text_encoders"
             "/resolve/main/t5xxl_fp16.safetensors"),
     "gb": 9.8, "rotulo": "t5xxl compatível com Mac (leitor de prompt do LTX)"},
]
LTX_DESKTOP_MODELOS = (Path.home() / "Library" / "Application Support"
                       / "LTXDesktop" / "models" / "ltx-2.5")
_HF_WAN = ("https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged"
           "/resolve/main/split_files")
MODELO_WAN_ESSENCIAL = [
    {"nome": "wan2.2_ti2v_5B_fp16.safetensors", "pasta": "diffusion_models",
     "url": _HF_WAN + "/diffusion_models/wan2.2_ti2v_5B_fp16.safetensors",
     "gb": 10.0, "rotulo": "Wan 2.2 TI2V-5B (modelo de vídeo)"},
    {"nome": "umt5_xxl_fp8_e4m3fn_scaled.safetensors", "pasta": "text_encoders",
     "url": ("https://huggingface.co/Comfy-Org/Wan_2.1_ComfyUI_repackaged"
             "/resolve/main/split_files/text_encoders/"
             "umt5_xxl_fp8_e4m3fn_scaled.safetensors"),
     "gb": 6.7, "rotulo": "umt5_xxl (leitor de prompt do Wan)"},
    {"nome": "wan2.2_vae.safetensors", "pasta": "vae",
     "url": _HF_WAN + "/vae/wan2.2_vae.safetensors",
     "gb": 1.4, "rotulo": "wan2.2_vae (decodificador de vídeo)"},
]
MODELO_VIDEO_ESSENCIAL = MODELO_LTX_ESSENCIAL  # padrão: LTX
_TAMANHO_MIN_MODELO = 50_000_000  # arquivo menor que isso é download quebrado


def _arquivo_modelo(comfy_dir, pasta, nome):
    caminho = Path(comfy_dir) / "models" / pasta / nome
    if caminho.is_file() and caminho.stat().st_size >= _TAMANHO_MIN_MODELO:
        return caminho
    return None


def _achar_modelo(comfy_dir, pastas, padrao):
    for pasta in pastas:
        base = Path(comfy_dir) / "models" / pasta
        if not base.is_dir():
            continue
        for caminho in sorted(base.rglob("*.safetensors")):
            if re.search(padrao, caminho.name, re.I) \
                    and caminho.stat().st_size >= _TAMANHO_MIN_MODELO:
                return caminho.name
    return None


def _ltx_desktop_presente(pasta=None):
    base = Path(pasta) if pasta else LTX_DESKTOP_MODELOS
    try:
        return base.is_dir() and any(base.rglob("*.safetensors"))
    except Exception:
        return False


def detectar_modelo_video(comfy_dir=None, motor="ltx", ltx_desktop_dir=None):
    """Motor escolhido: LTX é o padrão, Wan só como alternativa.

    O LTX-2.5 do LTX Desktop (formato dividido) não é checkpoint do
    ComfyUI, então ele é detectado e nomeado, mas quem anima é o
    checkpoint LTX compatível instalado no ComfyUI."""
    base = Path(comfy_dir) if comfy_dir else COMFY_DIR
    motor = motor if motor in VIDEO_MOTORES else "ltx"
    desktop = _ltx_desktop_presente(ltx_desktop_dir)
    if motor == "wan":
        faltando = [dict(i) for i in MODELO_WAN_ESSENCIAL
                    if not _arquivo_modelo(base, i["pasta"], i["nome"])]
        return {"pronto": not faltando, "tipo": "wan" if not faltando else None,
                "motor": "wan", "faltando": faltando,
                "ltx_desktop": desktop,
                "arquivos": ({i["nome"]: i["nome"] for i in MODELO_WAN_ESSENCIAL}
                             if not faltando else {})}
    # No Mac, fp8 não roda na GPU (MPS sem float8): só aceita sem fp8.
    ltx = _achar_modelo(base, ("checkpoints",),
                        r"ltx(?!.*fp8).*\.safetensors$")
    t5 = _achar_modelo(base, ("text_encoders", "clip"),
                       r"t5xxl(?!.*fp8).*\.safetensors$")
    if ltx and t5:
        return {"pronto": True, "tipo": "ltx", "motor": "ltx", "faltando": [],
                "ltx_desktop": desktop,
                "arquivos": {"checkpoint": ltx, "text_encoder": t5}}
    faltando = []
    if not ltx:
        faltando.append(dict(MODELO_LTX_ESSENCIAL[0]))
    if not t5:
        faltando.append(dict(MODELO_LTX_ESSENCIAL[1]))
    return {"pronto": False, "tipo": None, "motor": "ltx",
            "faltando": faltando, "arquivos": {}, "ltx_desktop": desktop}


def comfy_disponivel(timeout=2, http_fn=None):
    try:
        dados = _comfy_http("GET", "/system_stats", timeout=timeout, http_fn=http_fn)
        return isinstance(dados, dict)
    except Exception:
        return False


def status_video_animado(comfy_dir=None, http_fn=None, motor="ltx"):
    """Pra tela dizer exatamente o que falta antes de produzir."""
    base = Path(comfy_dir) if comfy_dir else COMFY_DIR
    modelo = detectar_modelo_video(base, motor=motor)
    comfy_instalado = (base / "main.py").is_file()
    faltando = []
    if not comfy_instalado:
        faltando.append({"rotulo": "ComfyUI em ~/IA-Local/comfyui",
                         "nome": "comfyui", "gb": 0})
    faltando += modelo["faltando"]
    return {"ok": True, "pronto": comfy_instalado and modelo["pronto"],
            "comfy_instalado": comfy_instalado,
            "comfy_rodando": comfy_disponivel(http_fn=http_fn),
            "modelo": modelo["tipo"], "motor": modelo["motor"],
            "motor_rotulo": "LTX local" if modelo["motor"] == "ltx" else "Wan local",
            "ltx_desktop": modelo.get("ltx_desktop", False),
            "faltando": faltando,
            "instalar_gb": round(sum(i.get("gb") or 0 for i in modelo["faltando"]), 1),
            "instalavel": comfy_instalado and bool(modelo["faltando"])}


def garantir_comfy(espera=180, comfy_dir=None, http_fn=None, popen_fn=None,
                   cancel_event=None):
    """Sobe o ComfyUI sozinho se estiver fechado, como faz com o Draw
    Things. Devolve True quando a API responde."""
    if comfy_disponivel(http_fn=http_fn):
        return True
    base = Path(comfy_dir) if comfy_dir else COMFY_DIR
    python = base / ".venv" / "bin" / "python"
    if not (base / "main.py").is_file() or not python.is_file():
        return False
    try:
        log = Path.home() / "IA-Local" / "logs" / "comfy-eme.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("ab") as saida:
            (popen_fn or subprocess.Popen)(
                [str(python), "main.py", "--force-fp16",
                 "--listen", "127.0.0.1", "--port", "8188"],
                cwd=str(base), stdout=saida, stderr=subprocess.STDOUT,
                start_new_session=True)
    except Exception:
        return False
    limite = time.time() + espera
    while time.time() < limite:
        _checar_cancelamento(cancel_event, "clipes")
        if comfy_disponivel(http_fn=http_fn):
            return True
        if cancel_event is not None:
            cancel_event.wait(2)
        else:
            time.sleep(2)
    return False


def _baixar_arquivo(url, destino, progresso_fn=None, download_fn=None,
                    cancel_event=None):
    """Download com retomada simples (.part + Range) e progresso."""
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    parcial = destino.with_suffix(destino.suffix + ".part")
    _checar_cancelamento(cancel_event, "clipes")
    if download_fn is not None:
        download_fn(url, parcial)
        _checar_cancelamento(cancel_event, "clipes")
    else:
        feito = parcial.stat().st_size if parcial.is_file() else 0
        cabecalhos = {"User-Agent": UA}
        if feito:
            cabecalhos["Range"] = f"bytes={feito}-"
        req = urllib.request.Request(url, headers=cabecalhos)
        with urllib.request.urlopen(req, timeout=120) as resp:
            total = int(resp.headers.get("Content-Length") or 0)
            if feito and resp.status == 206:
                total += feito
                modo = "ab"
            else:
                feito, modo = 0, "wb"
            with parcial.open(modo) as f:
                while True:
                    # Cancelar para o download e mantém o .part pra retomar.
                    _checar_cancelamento(cancel_event, "clipes")
                    bloco = resp.read(1024 * 1024)
                    if not bloco:
                        break
                    f.write(bloco)
                    feito += len(bloco)
                    if progresso_fn and total:
                        progresso_fn(feito, total)
    if not parcial.is_file() or parcial.stat().st_size < _TAMANHO_MIN_MODELO:
        raise VideoErro("clipes",
                        f"O download de {destino.name} veio incompleto. "
                        "Confira a internet e toque em instalar de novo; "
                        "ele retoma de onde parou.")
    parcial.replace(destino)
    return destino


def instalar_modelo_video(progresso_fn=None, comfy_dir=None, download_fn=None, motor="ltx",
                          cancel_event=None):
    """Um toque na tela baixa o modelo essencial que falta, sem Terminal."""
    def avisar(mensagem, **extra):
        if progresso_fn:
            progresso_fn({"etapa": "clipes", "mensagem": mensagem, **extra})
    base = Path(comfy_dir) if comfy_dir else COMFY_DIR
    if not (base / "main.py").is_file():
        raise VideoErro("clipes",
                        "O ComfyUI não está em ~/IA-Local/comfyui neste Mac. "
                        "Sem ele não há cena animada local.")
    modelo = detectar_modelo_video(base, motor=motor)
    if modelo["pronto"]:
        avisar("Motor " + ("LTX" if motor == "ltx" else "Wan") + " já instalado.")
        return {"ok": True, "ja_instalado": True, "modelo": modelo["tipo"]}
    faltando = modelo["faltando"]
    total_gb = round(sum(i["gb"] for i in faltando), 1)
    avisar(f"Baixando o modelo de cena animada ({total_gb} GB no total). "
           "Pode demorar; o progresso aparece aqui.")
    for indice, item in enumerate(faltando, 1):
        _checar_cancelamento(cancel_event, "clipes")
        destino = base / "models" / item["pasta"] / item["nome"]
        def _prog(feito, total, item=item, indice=indice):
            pct = int(100 * feito / total) if total else 0
            avisar(f"Baixando {item['rotulo']}: {pct}% "
                   f"(arquivo {indice} de {len(faltando)}).",
                   atual=indice, total=len(faltando))
        avisar(f"Baixando {item['rotulo']} ({item['gb']} GB)…",
               atual=indice, total=len(faltando))
        try:
            _baixar_arquivo(item["url"], destino, progresso_fn=_prog,
                            download_fn=download_fn,
                            cancel_event=cancel_event)
        except VideoErro:
            raise
        except Exception as e:
            _checar_cancelamento(cancel_event, "clipes")
            raise VideoErro("clipes",
                            f"O download de {item['rotulo']} falhou. "
                            f"{_resumo_erro(e)} Toque em instalar de novo; "
                            "ele retoma de onde parou.")
    depois = detectar_modelo_video(base, motor=motor)
    if not depois["pronto"]:
        raise VideoErro("clipes",
                        "O modelo baixou, mas ainda falta arquivo. "
                        "Toque em instalar de novo pra completar.",
                        instalavel=True, faltando=depois["faltando"])
    avisar("Motor " + ("LTX" if motor == "ltx" else "Wan") + " instalado. Já pode produzir.")
    return {"ok": True, "ja_instalado": False, "modelo": depois["tipo"]}


def _comfy_http(metodo, caminho, payload=None, timeout=30, http_fn=None,
                bruto=False):
    if http_fn is not None:
        return http_fn(metodo, caminho, payload)
    dados = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        COMFY_URL + caminho, data=dados, method=metodo,
        headers={"Content-Type": "application/json", "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        corpo = resp.read(200_000_000)
    return corpo if bruto else json.loads(corpo.decode("utf-8", "ignore") or "{}")


def _comfy_upload_imagem(imagem, http_fn=None):
    """Sobe a imagem da cena pro ComfyUI (/upload/image, multipart)."""
    caminho = Path(imagem)
    nome = f"viviomed-cena-{int(time.time())}-{caminho.name}"
    if http_fn is not None:
        resposta = http_fn("UPLOAD", "/upload/image",
                           {"nome": nome, "arquivo": str(caminho)})
        return (resposta or {}).get("name") or nome
    fronteira = "----viviomed" + hashlib.md5(nome.encode()).hexdigest()
    partes = []
    for campo, valor in (("type", "input"), ("overwrite", "true")):
        partes.append(f"--{fronteira}\r\nContent-Disposition: form-data; "
                      f"name=\"{campo}\"\r\n\r\n{valor}\r\n".encode())
    tipo = "image/png" if caminho.suffix.lower() == ".png" else "image/jpeg"
    partes.append(f"--{fronteira}\r\nContent-Disposition: form-data; "
                  f"name=\"image\"; filename=\"{nome}\"\r\n"
                  f"Content-Type: {tipo}\r\n\r\n".encode())
    partes.append(caminho.read_bytes())
    partes.append(f"\r\n--{fronteira}--\r\n".encode())
    req = urllib.request.Request(
        COMFY_URL + "/upload/image", data=b"".join(partes), method="POST",
        headers={"Content-Type": f"multipart/form-data; boundary={fronteira}",
                 "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as resp:
        resposta = json.loads(resp.read().decode("utf-8", "ignore") or "{}")
    return resposta.get("name") or nome


def _tamanho_clipe(cfg):
    """Resolução de geração por qualidade. Boa gera em 720p (704×1280 no
    vertical, múltiplo de 32 pro LTX) e a montagem faz upscale pra
    1080×1920; Máxima gera cheia, sabendo que demora muito; Rascunho
    gera menor ainda."""
    largura, altura = VIDEO_TAMANHOS[cfg["tamanho"]]
    qualidade = cfg.get("qualidade") or "boa"
    if qualidade == "maxima":
        return largura, altura
    teto_w, teto_h = (512, 896) if qualidade == "rascunho" else (704, 1280)
    # teto na orientação do formato: 720p é o lado curto ~720
    if largura > altura:
        teto_w, teto_h = teto_h, teto_w
    escala = min(min(teto_w, teto_h) / min(largura, altura), 1.0)
    # arredonda pro múltiplo de 32 mais perto: 720p vertical fecha
    # 704×1280, sem perder o lado longo pra 1248
    w = max(320, min(teto_w, round(largura * escala / 32) * 32))
    h = max(320, min(teto_h, math.ceil(altura * escala / 32) * 32))
    return w, h


def cancelar_comfy(http_fn=None):
    """Interrompe a geração atual e limpa a fila do ComfyUI. Melhor
    esforço: se ele já estiver fora, o cancelamento local segue valendo."""
    feitos = []
    for caminho, payload in (("/interrupt", {}),
                             ("/queue", {"clear": True})):
        try:
            _comfy_http("POST", caminho, payload, timeout=10, http_fn=http_fn)
            feitos.append(caminho)
        except Exception:
            pass
    return feitos


def workflow_comfy_video(modelo, imagem_nome, movimento, cfg, seed=0):
    """Workflow API do ComfyUI: image-to-video a partir da imagem da cena
    + prompt de movimento, saída mp4 via CreateVideo/SaveVideo."""
    largura, altura = _tamanho_clipe(cfg)
    fps = 24
    frames = max(25, int(round(float(cfg["tempo_cena"]) * fps)) + 1)
    qualidade = cfg["qualidade"]
    negativo = ("text, letters, logo, watermark, deformed hands, morphing, "
                "warping, cartoon, low quality, static, frozen")
    prefixo = "viviomed-clipe"
    if modelo["tipo"] == "wan":
        arquivos = modelo["arquivos"]
        passos = {"rascunho": 12, "boa": 20, "maxima": 30}[qualidade]
        return {
            "1": {"class_type": "UNETLoader", "inputs": {
                "unet_name": "wan2.2_ti2v_5B_fp16.safetensors",
                "weight_dtype": "default"}},
            "2": {"class_type": "CLIPLoader", "inputs": {
                "clip_name": "umt5_xxl_fp8_e4m3fn_scaled.safetensors",
                "type": "wan", "device": "default"}},
            "3": {"class_type": "VAELoader", "inputs": {
                "vae_name": "wan2.2_vae.safetensors"}},
            "4": {"class_type": "CLIPTextEncode", "inputs": {
                "text": movimento, "clip": ["2", 0]}},
            "5": {"class_type": "CLIPTextEncode", "inputs": {
                "text": negativo, "clip": ["2", 0]}},
            "6": {"class_type": "LoadImage", "inputs": {"image": imagem_nome}},
            "7": {"class_type": "Wan22ImageToVideoLatent", "inputs": {
                "vae": ["3", 0], "width": largura, "height": altura,
                "length": frames, "batch_size": 1, "start_image": ["6", 0]}},
            "8": {"class_type": "ModelSamplingSD3", "inputs": {
                "model": ["1", 0], "shift": 8.0}},
            "9": {"class_type": "KSampler", "inputs": {
                "model": ["8", 0], "positive": ["4", 0], "negative": ["5", 0],
                "latent_image": ["7", 0], "seed": int(seed), "steps": passos,
                "cfg": 5.0, "sampler_name": "uni_pc", "scheduler": "simple",
                "denoise": 1.0}},
            "10": {"class_type": "VAEDecode", "inputs": {
                "samples": ["9", 0], "vae": ["3", 0]}},
            "11": {"class_type": "CreateVideo", "inputs": {
                "images": ["10", 0], "fps": float(fps)}},
            "12": {"class_type": "SaveVideo", "inputs": {
                "video": ["11", 0], "filename_prefix": prefixo,
                "format": "mp4", "codec": "h264"}},
        }
    arquivos = modelo["arquivos"]
    destilado = "distilled" in arquivos["checkpoint"].lower()
    passos = 8 if destilado else {"rascunho": 20, "boa": 30, "maxima": 40}[qualidade]
    return {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {
            "ckpt_name": arquivos["checkpoint"]}},
        "2": {"class_type": "CLIPLoader", "inputs": {
            "clip_name": arquivos["text_encoder"], "type": "ltxv",
            "device": "default"}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {
            "text": movimento, "clip": ["2", 0]}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {
            "text": negativo, "clip": ["2", 0]}},
        "5": {"class_type": "LoadImage", "inputs": {"image": imagem_nome}},
        "6": {"class_type": "LTXVPreprocess", "inputs": {
            "image": ["5", 0], "img_compression": 35}},
        "7": {"class_type": "LTXVImgToVideo", "inputs": {
            "positive": ["3", 0], "negative": ["4", 0], "vae": ["1", 2],
            "image": ["6", 0], "width": largura, "height": altura,
            "length": frames, "batch_size": 1, "strength": 1.0}},
        "8": {"class_type": "LTXVConditioning", "inputs": {
            "positive": ["7", 0], "negative": ["7", 1],
            "frame_rate": float(fps)}},
        "9": {"class_type": "KSampler", "inputs": {
            "model": ["1", 0], "positive": ["8", 0], "negative": ["8", 1],
            "latent_image": ["7", 2], "seed": int(seed), "steps": passos,
            "cfg": 1.0 if destilado else 3.0, "sampler_name": "euler",
            "scheduler": "normal", "denoise": 1.0}},
        "10": {"class_type": "VAEDecode", "inputs": {
            "samples": ["9", 0], "vae": ["1", 2]}},
        "11": {"class_type": "CreateVideo", "inputs": {
            "images": ["10", 0], "fps": float(fps)}},
        "12": {"class_type": "SaveVideo", "inputs": {
            "video": ["11", 0], "filename_prefix": prefixo,
            "format": "mp4", "codec": "h264"}},
    }


def _causa_comfy(dados):
    """Causa real de um erro do ComfyUI, em português claro. Nunca
    despeja histórico cru na tela: extrai exception_message /
    node_errors, traduz as causas conhecidas e resume o resto."""
    textos, no = [], ""
    def coletar(obj):
        nonlocal no
        if isinstance(obj, dict):
            for chave in ("exception_message", "message", "details", "error"):
                v = obj.get(chave)
                if isinstance(v, str) and v.strip():
                    textos.append(v.strip())
            if obj.get("node_type"):
                no = str(obj["node_type"])
            for v in obj.values():
                coletar(v)
        elif isinstance(obj, (list, tuple)):
            for v in obj:
                coletar(v)
    coletar(dados)
    bruto = " ".join(textos)
    baixo = bruto.lower()
    if "float8" in baixo or "fp8" in baixo:
        return ("o modelo instalado está em formato fp8, que a GPU do "
                "Mac não roda. Toque em instalar o modelo essencial "
                "compatível com Mac e produza de novo.")
    if "out of memory" in baixo or "mps backend out of memory" in baixo \
            or "invalid buffer size" in baixo:
        return ("faltou memória do Mac pra animar essa cena. Baixe a "
                "qualidade ou o tempo por cena e tente de novo.")
    if "not in list" in baixo or "value_not_in_list" in baixo:
        return ("o ComfyUI não achou um dos arquivos do modelo LTX. "
                "Toque em instalar o modelo essencial e produza de novo.")
    if "required_input_missing" in baixo or "missing" in baixo and "input" in baixo:
        return ("a versão do ComfyUI deste Mac espera campos diferentes "
                "nos nós de vídeo. Ele precisa ser atualizado; o modo "
                "movimento de câmera segue funcionando.")
    limpo = re.sub(r"\s+", " ", bruto).strip()
    # tira ruído técnico: caminhos, ids, traceback
    limpo = re.sub(r"/[^\s:'\"]+", "", limpo)
    limpo = re.split(r"Traceback|File \"", limpo)[0].strip(" .:")
    if not limpo:
        return "o ComfyUI parou sem dizer o motivo. Tente de novo."
    trecho = limpo[:160] + ("…" if len(limpo) > 160 else "")
    return (f"o nó {no} parou: {trecho}." if no else f"{trecho}.")


def _adaptar_workflow(workflow, http_fn=None):
    """Consulta /object_info e adapta o workflow à versão do ComfyUI
    deste Mac: nomeia nó que falta, remove campo que essa versão não
    conhece e completa campo obrigatório com o padrão do próprio nó."""
    try:
        info = _comfy_http("GET", "/object_info", timeout=20, http_fn=http_fn)
    except Exception:
        return workflow, []
    if not isinstance(info, dict) or not info:
        return workflow, []
    faltam = sorted({no["class_type"] for no in workflow.values()
                     if no["class_type"] not in info})
    if faltam:
        return workflow, faltam
    for no in workflow.values():
        spec = (info.get(no["class_type"]) or {}).get("input") or {}
        conhecidos = {}
        for grupo in ("required", "optional"):
            if isinstance(spec.get(grupo), dict):
                conhecidos.update(spec[grupo])
        if not conhecidos:
            continue
        no["inputs"] = {k: v for k, v in no["inputs"].items()
                        if k in conhecidos}
        for nome, definicao in (spec.get("required") or {}).items():
            if nome in no["inputs"]:
                continue
            opcoes = definicao[1] if isinstance(definicao, (list, tuple)) \
                and len(definicao) > 1 and isinstance(definicao[1], dict) else {}
            if "default" in opcoes:
                no["inputs"][nome] = opcoes["default"]
    return workflow, []


def _nos_que_faltam(workflow, http_fn=None):
    try:
        info = _comfy_http("GET", "/object_info", timeout=20, http_fn=http_fn)
    except Exception:
        return []
    if not isinstance(info, dict) or not info:
        return []
    return sorted({no["class_type"] for no in workflow.values()
                   if no["class_type"] not in info})


def gerar_clipe_comfy(cena, imagem, cfg, destino, modelo=None, http_fn=None,
                      espera=3600, intervalo=3, sleep_fn=None,
                      cancel_event=None):
    """Um clipe animado: sobe a imagem, envia o workflow, acompanha a fila
    e baixa o mp4. Erro do ComfyUI vira português com a causa."""
    modelo = modelo or detectar_modelo_video(motor=cfg.get("motor_video", "ltx"))
    if not modelo["pronto"]:
        faltam = ", ".join(i["rotulo"] for i in modelo["faltando"])
        raise VideoErro("clipes",
                        f"Falta o modelo de cena animada neste Mac: {faltam}. "
                        "Toque em instalar o modelo essencial e tente de novo.",
                        instalavel=True, faltando=modelo["faltando"])
    _checar_cancelamento(cancel_event, "clipes")
    nome_imagem = _comfy_upload_imagem(imagem, http_fn=http_fn)
    _checar_cancelamento(cancel_event, "clipes")
    workflow = workflow_comfy_video(modelo, nome_imagem, cena["movimento"],
                                    cfg, seed=1000 + cena["numero"] * 7919)
    workflow, faltam_nos = _adaptar_workflow(workflow, http_fn=http_fn)
    if faltam_nos:
        raise VideoErro("clipes",
                        "O ComfyUI deste Mac está sem os nós de vídeo "
                        f"({', '.join(faltam_nos)}). Ele precisa ser atualizado "
                        "pra animar cena; o modo movimento de câmera segue "
                        "funcionando.")
    try:
        envio = _comfy_http("POST", "/prompt",
                            {"prompt": workflow, "client_id": "viviomed-eme"},
                            timeout=60, http_fn=http_fn)
    except Exception as e:
        registrar_erro_drawthings('comfy', f"comfy cena {cena['numero']}: {e!r}")
        raise VideoErro("clipes",
                        f"A animação da cena {cena['numero']} falhou: "
                        f"{_causa_comfy(str(e))}")
    prompt_id = (envio or {}).get("prompt_id")
    if not prompt_id:
        registrar_erro_drawthings('comfy', f"comfy cena {cena['numero']} recusou: {envio!r}")
        raise VideoErro("clipes",
                        f"A animação da cena {cena['numero']} falhou: "
                        f"{_causa_comfy(envio)}")
    dormir = sleep_fn or time.sleep
    limite = time.time() + espera
    while time.time() < limite:
        if cancel_event is not None and cancel_event.is_set():
            cancelar_comfy(http_fn=http_fn)
            raise VideoCancelado("clipes")
        historico = _comfy_http("GET", f"/history/{prompt_id}",
                                timeout=30, http_fn=http_fn)
        registro = (historico or {}).get(prompt_id) or {}
        status = registro.get("status") or {}
        if status.get("status_str") == "error":
            registrar_erro_drawthings('comfy', f"comfy cena {cena['numero']}: "
                       f"{json.dumps(status)[:4000]}")
            raise VideoErro("clipes",
                            f"A animação da cena {cena['numero']} falhou: "
                            f"{_causa_comfy(status)}")
        saidas = registro.get("outputs") or {}
        for saida in saidas.values():
            for chave in ("videos", "gifs", "images"):
                for item in saida.get(chave) or []:
                    nome = item.get("filename") or ""
                    if not nome.lower().endswith((".mp4", ".mov", ".webm")):
                        continue
                    consulta = urllib.parse.urlencode({
                        "filename": nome,
                        "subfolder": item.get("subfolder") or "",
                        "type": item.get("type") or "output"})
                    dados = _comfy_http("GET", "/view?" + consulta,
                                        timeout=300, http_fn=http_fn,
                                        bruto=True)
                    if isinstance(dados, dict):  # simulado em teste
                        dados = base64.b64decode(dados.get("base64") or "")
                    destino = Path(destino)
                    destino.parent.mkdir(parents=True, exist_ok=True)
                    _checar_cancelamento(cancel_event, "clipes")
                    destino.write_bytes(dados)
                    if destino.stat().st_size == 0:
                        raise VideoErro("clipes",
                                        f"O clipe da cena {cena['numero']} "
                                        "veio vazio do ComfyUI.")
                    return str(destino)
        if cancel_event is not None and sleep_fn is None:
            cancel_event.wait(intervalo)
        else:
            dormir(intervalo)
    if cancel_event is not None and cancel_event.is_set():
        cancelar_comfy(http_fn=http_fn)
        raise VideoCancelado("clipes")
    raise VideoErro("clipes",
                    f"A animação da cena {cena['numero']} demorou demais e "
                    "foi interrompida. Tente de novo, ou baixe a qualidade.")


def _assinatura_clipe(cena, imagem, cfg):
    """Identidade da cena: imagem + movimento + motor/qualidade/tempo.
    Se nada disso mudou, clipe pronto é reaproveitado, sem regerar."""
    h = hashlib.sha256()
    try:
        h.update(Path(imagem).read_bytes())
    except Exception:
        h.update(str(imagem or "").encode())
    largura, altura = _tamanho_clipe(cfg)
    for parte in (cena.get("movimento") or "", cfg.get("motor_video") or "ltx",
                  cfg.get("qualidade") or "boa", str(cfg.get("tempo_cena")),
                  f"{largura}x{altura}"):
        h.update(b"\0" + str(parte).encode())
    return h.hexdigest()


def _clipe_reutilizavel(cena, imagem, cfg, arquivo):
    arquivo = Path(arquivo)
    if not arquivo.is_file() or arquivo.stat().st_size <= 0:
        return False
    assinatura = _assinatura_clipe(cena, imagem, cfg)
    meta = arquivo.with_suffix(".json")
    if meta.is_file():
        try:
            return json.loads(meta.read_text(encoding="utf-8")).get(
                "assinatura") == assinatura
        except Exception:
            return False
    # Clipe gerado antes desta trava (ou manual): só adota se for mais
    # novo que a imagem-base; aí grava a assinatura pra próxima vez.
    try:
        if arquivo.stat().st_mtime >= Path(imagem).stat().st_mtime:
            _gravar_assinatura_clipe(cena, imagem, cfg, arquivo)
            return True
    except Exception:
        pass
    return False


def _gravar_assinatura_clipe(cena, imagem, cfg, arquivo):
    try:
        Path(arquivo).with_suffix(".json").write_text(json.dumps({
            "assinatura": _assinatura_clipe(cena, imagem, cfg),
            "cena": cena.get("numero"),
            "movimento": cena.get("movimento") or "",
            "qualidade": cfg.get("qualidade"),
            "resolucao_geracao": list(_tamanho_clipe(cfg)),
        }, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def gerar_clipes_animados(cenas, imagens, cfg, destino, progresso_fn=None,
                          comfy_fn=None, comfy_dir=None, http_fn=None,
                          cancel_event=None):
    """Clipe animado por cena, progresso honesto cena a cena. Clipe já
    pronto e cena sem mudança é reaproveitado, sem regerar."""
    def avisar(mensagem, **extra):
        if progresso_fn:
            progresso_fn({"etapa": "clipes", "mensagem": mensagem, **extra})
    _checar_cancelamento(cancel_event, "clipes")
    pasta = Path(destino) / "ia-contexto-clipes"
    pasta.mkdir(parents=True, exist_ok=True)
    arquivos = [pasta / f"clipe{i + 1}.mp4" for i in range(len(cenas))]
    reaproveitar = [
        _clipe_reutilizavel(cena, imagens[i], cfg, arquivos[i])
        for i, cena in enumerate(cenas)]
    if all(reaproveitar):
        avisar(f"Reaproveitando os {len(cenas)} clipes já prontos, "
               "sem regerar nenhuma cena.", atual=len(cenas),
               total=len(cenas))
        return [str(a) for a in arquivos]
    modelo = detectar_modelo_video(comfy_dir, motor=cfg.get("motor_video", "ltx"))
    if not modelo["pronto"]:
        faltam = ", ".join(i["rotulo"] for i in modelo["faltando"])
        raise VideoErro("clipes",
                        f"Falta o modelo de cena animada neste Mac: {faltam}. "
                        "Toque em instalar o modelo essencial (um toque, sem "
                        "Terminal) e produza de novo. Não vou fingir cena "
                        "animada com movimento de câmera.",
                        instalavel=True, faltando=modelo["faltando"])
    if comfy_fn is None:
        avisar(f"Ligando o motor de vídeo "
               f"({'Wan' if modelo['tipo'] == 'wan' else 'LTX'} no ComfyUI)…")
    if comfy_fn is None and not garantir_comfy(comfy_dir=comfy_dir,
                                               http_fn=http_fn,
                                               cancel_event=cancel_event):
        raise VideoErro("clipes",
                        "O ComfyUI não subiu neste Mac (~/IA-Local/comfyui, "
                        "porta 8188). Confira se ele abre e tente de novo, "
                        "ou escolha movimento de câmera.")
    clipes = []
    inicio = time.time()
    for i, cena in enumerate(cenas):
        _checar_cancelamento(cancel_event, "clipes")
        arquivo = arquivos[i]
        if reaproveitar[i]:
            avisar(f"Clipe {i + 1} de {len(cenas)} já pronto, "
                   "reaproveitando sem regerar.",
                   atual=i + 1, total=len(cenas),
                   decorrido_s=round(time.time() - inicio, 1))
            clipes.append(str(arquivo))
            continue
        avisar(f"Animando a cena {i + 1} de {len(cenas)} no "
               f"{'Wan' if modelo['tipo'] == 'wan' else 'LTX'} local…",
               atual=i + 1, total=len(cenas),
               decorrido_s=round(time.time() - inicio, 1))
        if comfy_fn is not None:
            resultado = comfy_fn(cena, imagens[i], cfg, arquivo, modelo)
            _checar_cancelamento(cancel_event, "clipes")
            clipes.append(str(resultado or arquivo))
        else:
            clipes.append(gerar_clipe_comfy(
                cena, imagens[i], cfg, arquivo, modelo=modelo,
                http_fn=http_fn, cancel_event=cancel_event))
        _gravar_assinatura_clipe(cena, imagens[i], cfg, arquivo)
        avisar(f"Clipe {i + 1} de {len(cenas)} pronto.",
               atual=i + 1, total=len(cenas),
               decorrido_s=round(time.time() - inicio, 1))
    return clipes




def _rodar_cancelavel(cmd, cancel_event=None, timeout=900):
    """ffmpeg que para de verdade no Cancelar, sem processo órfão."""
    _checar_cancelamento(cancel_event, "montagem")
    if cancel_event is None:
        return _rodar(cmd, timeout=timeout)
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True)
    limite = time.time() + timeout
    while proc.poll() is None:
        if cancel_event.is_set():
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
            raise VideoCancelado("montagem")
        if time.time() > limite:
            proc.kill()
            raise RuntimeError("ffmpeg demorou demais e foi interrompido.")
        cancel_event.wait(0.2)
    _saida, erro = proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError("ffmpeg falhou: " + (erro or "")[-600:])
    return proc


def render_video(cenas, imagens, clipes, cfg, saida_dir=None, ffmpeg=None,
                 cancel_event=None):
    """Monta o vídeo final: clipe animado quando existe, senão imagem com
    movimento de câmera suave (push-in + pan). Crossfade, texto grande,
    sem música e sem voz."""
    ffmpeg = ffmpeg or shutil.which("ffmpeg")
    if not ffmpeg:
        raise VideoErro("montagem",
                        "ffmpeg não encontrado neste Mac. Instale com: "
                        "brew install ffmpeg")
    largura, altura = VIDEO_TAMANHOS[cfg["tamanho"]]
    tempo = float(cfg["tempo_cena"])
    qualidade = VIDEO_QUALIDADES[cfg["qualidade"]]
    destino = Path(saida_dir) if saida_dir else SAIDAS
    destino.mkdir(parents=True, exist_ok=True)
    nome = "viviomed-video-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".mp4"
    arquivo = destino / nome
    fps, cross = 30, 0.8
    frames = max(30, int(tempo * fps))
    animado = bool(clipes) and len(clipes) >= len(cenas)
    with tempfile.TemporaryDirectory(prefix="viviomed-video-") as tmp:
        tmp = Path(tmp)
        segmentos = []
        for i, cena in enumerate(cenas):
            _checar_cancelamento(cancel_event, "montagem")
            entradas, filtro_base = [], ""
            if animado:
                entradas += ["-i", str(clipes[i])]
                filtro_base = (f"[0:v]scale={largura}:{altura}:"
                               "flags=lanczos:force_original_aspect_ratio=increase,"
                               f"crop={largura}:{altura},fps={fps},"
                               f"trim=duration={tempo:.2f},setpts=PTS-STARTPTS,setsar=1[bg];")
            else:
                imagem = imagens[i] if i < len(imagens) else ""
                if not imagem:
                    raise VideoErro(
                        "imagens",
                        f"A cena {i + 1} ficou sem imagem e sem clipe. "
                        "Confira o Draw Things e tente de novo.")
                entradas += ["-loop", "1", "-i", str(imagem)]
                direcao = 1 if i % 2 == 0 else -1
                zoom = "min(1+0.0012*on,1.16)"
                pan_x = f"iw/2-(iw/zoom/2)+{direcao}*sin(on/{frames}*3.14159)*30"
                filtro_base = (
                    f"[0:v]scale={int(largura * 1.5)}:{int(altura * 1.5)}:"
                    "force_original_aspect_ratio=increase,"
                    f"crop={int(largura * 1.5)}:{int(altura * 1.5)},"
                    f"zoompan=z='{zoom}':x='{pan_x}':y='ih/2-(ih/zoom/2)'"
                    f":d={frames}:s={largura}x{altura}:fps={fps},setsar=1[bg];")
            if cfg["texto"]:
                png = tmp / f"texto{i}.png"
                png_texto_video(cena, png, largura, altura,
                                assinatura=cfg["assinatura"] and i == len(cenas) - 1)
                entradas += ["-loop", "1", "-i", str(png)]
                filtro = (filtro_base + "[1:v]format=rgba,"
                          "fade=t=in:st=0.4:d=0.8:alpha=1,"
                          f"fade=t=out:st={max(0.6, tempo - 0.7):.2f}:d=0.6:alpha=1[tx];"
                          "[bg][tx]overlay=x=0:"
                          "y='40*(1-min(max((t-0.4)/0.8\\,0)\\,1))':shortest=1,"
                          "format=yuv420p[v]")
            else:
                filtro = filtro_base + "[bg]format=yuv420p[v]"
            seg = tmp / f"seg{i}.mp4"
            try:
                _rodar_cancelavel([ffmpeg, "-y", *entradas, "-filter_complex", filtro,
                        "-map", "[v]", "-t", f"{tempo:.2f}", "-r", str(fps),
                        "-c:v", "libx264", "-crf", str(qualidade["crf"]),
                        "-preset", qualidade["preset"], "-an", str(seg)],
                        cancel_event=cancel_event)
            except Exception as e:
                raise VideoErro("montagem",
                                f"A montagem da cena {i + 1} falhou. {e}")
            segmentos.append(seg)
        entradas = []
        for seg in segmentos:
            entradas += ["-i", str(seg)]
        if len(segmentos) == 1:
            filtro_final = "[0:v]format=yuv420p[v]"
        else:
            partes, atual = [], "[0:v]"
            for i in range(1, len(segmentos)):
                offset = i * tempo - cross * i
                partes.append(f"{atual}[{i}:v]xfade=transition=fade:"
                              f"duration={cross}:offset={offset:.2f}[x{i}]")
                atual = f"[x{i}]"
            filtro_final = ";".join(partes) + f";{atual}format=yuv420p[v]"
        duracao_total = len(segmentos) * tempo - cross * (len(segmentos) - 1)
        try:
            _rodar_cancelavel([ffmpeg, "-y", *entradas,
                    "-f", "lavfi", "-i",
                    "anullsrc=channel_layout=stereo:sample_rate=48000",
                    "-filter_complex", filtro_final,
                    "-map", "[v]", "-map", f"{len(segmentos)}:a",
                    "-t", f"{duracao_total:.2f}",
                    "-c:v", "libx264", "-profile:v", "high",
                    "-crf", str(qualidade["crf"]),
                    "-preset", qualidade["preset"],
                    "-c:a", "aac", "-b:a", "128k",
                    "-movflags", "+faststart", str(arquivo)],
                    cancel_event=cancel_event)
        except Exception as e:
            raise VideoErro("montagem", f"A montagem final falhou. {e}")
    return {"arquivo": str(arquivo), "nome": nome,
            "duracao": round(duracao_total, 1),
            "resolucao": cfg["tamanho"], "cenas": len(cenas),
            "animado": animado, "sem_musica": True}


def produzir_video(payload, progresso_fn=None, gerar_fn=None, fotos_fn=None,
                   saida_dir=None, ffmpeg=None, comfy_fn=None,
                   comfy_dir=None, http_fn=None, cancel_event=None):
    """Pipeline do menu Vídeo no modo que Victor escolheu:
    roteiro -> imagens -> clipes (animada: ComfyUI gera; câmera: movimento
    na montagem) -> montagem -> pronto. O modo escolhido é o que roda."""
    def avisar(etapa, mensagem, **extra):
        if progresso_fn:
            progresso_fn({"etapa": etapa, "mensagem": mensagem, **extra})
    cfg = validar_config_video(payload)
    _checar_cancelamento(cancel_event, "roteiro")
    destino = Path(saida_dir) if saida_dir else SAIDAS
    avisar("roteiro", "Lendo o roteiro e separando as cenas…")
    cenas = cenas_do_roteiro(cfg["roteiro"], cfg["cenas"])
    formato = "reels" if cfg["tamanho"] == "1080x1920" else "post"
    # cena animada sem modelo: para ANTES de gastar geração de imagem,
    # dizendo exatamente o que falta e oferecendo instalar em um toque.
    _tudo_reaproveitado = False
    if cfg["modo_video"] == "animada" and cfg["usar_imagens_salvas"]:
        _imgs, _faltam = imagens_salvas_cenas(len(cenas), destino)
        if not _faltam:
            _pasta = destino / "ia-contexto-clipes"
            _tudo_reaproveitado = all(
                _clipe_reutilizavel(cena, _imgs[i], cfg,
                                    _pasta / f"clipe{i + 1}.mp4")
                for i, cena in enumerate(cenas))
    if cfg["modo_video"] == "animada" and comfy_fn is None \
            and not _tudo_reaproveitado:
        status = status_video_animado(comfy_dir=comfy_dir, http_fn=http_fn, motor=cfg["motor_video"])
        if not status["pronto"]:
            faltam = ", ".join(i["rotulo"] for i in status["faltando"])
            raise VideoErro(
                "clipes",
                f"Você escolheu cena animada, mas falta neste Mac: {faltam}. "
                + (f"Toque em instalar o modelo essencial "
                   f"({status['instalar_gb']} GB, um toque, sem Terminal) "
                   "e produza de novo."
                   if status["instalavel"] else
                   "Sem o ComfyUI não há cena animada local; o modo "
                   "movimento de câmera segue funcionando."),
                instalavel=status["instalavel"], faltando=status["faltando"])
    imagens, avisos = [], []
    if cfg["usar_imagens_salvas"]:
        imagens, faltando = imagens_salvas_cenas(len(cenas), destino)
        if faltando:
            raise VideoErro(
                "imagens",
                "Você escolheu usar as imagens já salvas, mas falta "
                + ", ".join(faltando) + " em ~/IA-Local/saidas. Salve as "
                "cenas lá ou desmarque a opção pra gerar imagens novas.")
        avisar("imagens", f"Usando as imagens já salvas "
                          f"(Cena1–{len(cenas)}), sem gerar imagem nova.",
               total=len(cenas), atual=len(cenas))
    else:
        avisar("motor", "Ligando o motor de imagem (Draw Things)…")
        avisar("imagens", f"Gerando {len(cenas)} imagens no Draw Things, "
                          "uma por cena…", total=len(cenas), atual=0)
    if not cfg["usar_imagens_salvas"]:
        def _progresso(atual, total, cena):
            avisar("imagens", f"Gerando a imagem da cena {atual} de {total} "
                              "no Draw Things…", atual=atual, total=total)
        _checar_cancelamento(cancel_event, "imagens")
        try:
            geradas = gerar_imagens_distintas(
                [c["cena"] for c in cenas], formato, gerar_fn=gerar_fn,
                fotos_fn=fotos_fn, saida_dir=destino, progresso_fn=_progresso)
        except VideoErro:
            raise
        except Exception as e:
            _checar_cancelamento(cancel_event, "imagens")
            raise VideoErro("imagens",
                            "A geração de imagens falhou. " + _resumo_erro(e))
        for i, item in enumerate(geradas):
            arquivo = item.get("arquivo") or ""
            if not arquivo and str(item.get("url") or "").startswith("/midia/"):
                arquivo = str(destino / Path(item["url"]).name)
            imagens.append(arquivo if arquivo and Path(arquivo).is_file() else "")
            if item.get("aviso"):
                avisos.append(f"Cena {i + 1}: {item['aviso']}")
    if cfg["modo_video"] == "animada" and not all(imagens):
        raise VideoErro(
            "imagens",
            "Cena animada precisa da imagem de cada cena pra animar, e "
            "alguma não saiu. Confira o Draw Things (API Server ligado, "
            "HTTP, porta 7860) e tente de novo.")
    if not any(imagens):
        raise VideoErro(
            "imagens",
            "Nenhuma imagem saiu. Confira se o Draw Things está aberto "
            "com o API Server ligado (HTTP, porta 7860) e tente de novo.")
    clipes = []
    if cfg["modo_video"] == "animada":
        if not cfg["usar_imagens_salvas"]:
            avisar("motor", "Desligando o motor de imagem pra liberar "
                            "memória pro vídeo…")
            if fechar_drawthings():
                avisar("motor", "Motor de imagem desligado, memória liberada.")
            else:
                avisar("motor", "O motor de imagem não fechou sozinho; "
                                "sigo mesmo assim, pode ficar mais lento.")
        clipes = gerar_clipes_animados(
            cenas, imagens, cfg, destino, progresso_fn=progresso_fn,
            comfy_fn=comfy_fn, comfy_dir=comfy_dir, http_fn=http_fn,
            cancel_event=cancel_event)
    else:
        avisar("clipes", "Movimento de câmera suave sobre as imagens, "
                         "como você escolheu.")
    _checar_cancelamento(cancel_event, "montagem")
    avisar("montagem", "Montando o vídeo com texto grande e crossfade…")
    video = render_video(cenas, imagens, clipes, cfg,
                         saida_dir=destino, ffmpeg=ffmpeg,
                         cancel_event=cancel_event)
    resultado = {"ok": True, "config": cfg, "cenas": cenas,
                 "video": video, "url": "/midia/" + video["nome"],
                 "modo_video": cfg["modo_video"],
                 "animado": video["animado"]}
    if avisos:
        resultado["aviso"] = " ".join(avisos)
    avisar("pronto", "Vídeo pronto.", video=video)
    return resultado


# ---------------------------------------------------------------- Rabisco
_FONTES_CURSIVA = [
    os.environ.get("RABISCO_FONT_CURSIVA") or "",
    str(Path.home() / "Library/Fonts/SnellRoundhand.ttc"),
    "/System/Library/Fonts/Supplemental/SnellRoundhand.ttc",
    "/System/Library/Fonts/Supplemental/Apple Chancery.ttf",
    "/System/Library/Fonts/Supplemental/Zapfino.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
]


def _fonte_cursiva(tamanho):
    from PIL import ImageFont
    for caminho in _FONTES_CURSIVA:
        if caminho and Path(caminho).exists():
            try:
                return ImageFont.truetype(caminho, tamanho)
            except Exception:
                continue
    return ImageFont.load_default()


def quebrar_frase(frase, max_chars=30):
    """Quebra a frase em linhas para a arte, sem mudar nenhuma palavra."""
    palavras = str(frase or "").split()
    linhas, atual = [], ""
    for palavra in palavras:
        teste = (atual + " " + palavra).strip()
        if len(teste) <= max_chars or not atual:
            atual = teste
        else:
            linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)
    return linhas[:4]


def png_frase_rabisco(frase, caminho, largura=1080, altura=1920):
    """PNG transparente: frase cursiva centralizada abaixo do desenho e
    assinatura pequena com ponto vermelho no centro inferior.
    A frase entra com fonte real, nunca escrita por difusão."""
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
    desenho = ImageDraw.Draw(img)
    fonte = _fonte_cursiva(72)
    linhas = quebrar_frase(frase)
    y = int(altura * 0.615)
    for linha in linhas:
        caixa = desenho.textbbox((0, 0), linha, font=fonte)
        x = (largura - (caixa[2] - caixa[0])) // 2 - caixa[0]
        desenho.text((x, y), linha, font=fonte, fill=(30, 28, 25, 255))
        y += 110
    # Assinatura dele: laço fechado com um traço horizontal saindo para
    # a direita, terminando no ponto vermelho na ponta, na mesma altura.
    cx, cy = largura // 2 - 26, altura - 118
    desenho.ellipse([cx - 17, cy - 17, cx + 17, cy + 17],
                    outline=(30, 28, 25, 255), width=4)
    desenho.line([cx + 14, cy, cx + 62, cy], fill=(30, 28, 25, 255), width=4)
    desenho.ellipse([cx + 62, cy - 7, cx + 76, cy + 7], fill=(200, 30, 30, 255))
    img.save(caminho)
    return caminho


def videos_recentes(limite=8, pastas=None):
    """Vídeos locais recentes (LTX/Draw Things) para montar o reel
    Rabisco sem ele precisar caçar arquivo: Downloads e saídas."""
    pastas = pastas or [Path.home() / "Downloads", SAIDAS]
    achados = []
    for pasta in pastas:
        try:
            for arquivo in Path(pasta).glob("*.mp4"):
                if arquivo.is_file():
                    achados.append(arquivo)
        except OSError:
            continue
    achados.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return [{"nome": p.name, "arquivo": str(p), "bytes": p.stat().st_size}
            for p in achados[:limite]]


def montar_reels_rabisco(video, frase, saida_dir=None, respiro_seg=3.0,
                         nome=None, ffmpeg=None):
    """Montagem local do reel Rabisco: frase exata + assinatura com
    fonte real sobre o clipe local, upscale 1080x1920 e respiro no
    quadro final para leitura. Sem música. É o mesmo trabalho que o
    vigia em ~/IA-Local/jobs fazia solto, agora dentro do app."""
    ffmpeg = ffmpeg or shutil.which("ffmpeg") or (
        "/opt/homebrew/bin/ffmpeg" if Path("/opt/homebrew/bin/ffmpeg").exists() else None)
    if not ffmpeg:
        raise RuntimeError("ffmpeg não encontrado neste Mac. Instale com: brew install ffmpeg")
    try:
        import PIL  # noqa: F401
    except Exception:
        raise RuntimeError(
            "Pillow não encontrado no Python deste Mac (a frase é desenhada "
            "com fonte real). Rode o abrir.sh, que usa o Python do ComfyUI.")
    origem = Path(os.path.expanduser(str(video or "")))
    if not origem.is_file():
        raise ValueError(f"Vídeo local não encontrado: {origem}")
    if not str(frase or "").strip():
        raise ValueError("Falta a frase do Rabisco para montar o reel.")
    destino = Path(saida_dir) if saida_dir else SAIDAS
    destino.mkdir(parents=True, exist_ok=True)
    nome = nome or ("rabisco-reels-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".mp4")
    arquivo = destino / nome
    with tempfile.TemporaryDirectory(prefix="rabisco-reels-") as tmp:
        overlay = Path(tmp) / "frase.png"
        png_frase_rabisco(frase, overlay)
        filtro = ("[0:v]scale=1080:1920:flags=lanczos,"
                  f"tpad=stop_mode=clone:stop_duration={float(respiro_seg):.2f}[base];"
                  "[base][1:v]overlay=0:0,format=yuv420p[v]")
        _rodar([ffmpeg, "-y", "-i", str(origem), "-i", str(overlay),
                "-filter_complex", filtro, "-map", "[v]", "-map", "0:a?",
                "-c:v", "libx264", "-profile:v", "high", "-crf", "16",
                "-preset", "slow", "-r", "24", "-c:a", "aac", "-b:a", "192k",
                "-shortest", "-movflags", "+faststart", str(arquivo)])
    return {"arquivo": str(arquivo), "nome": nome, "resolucao": "1080x1920",
            "sem_musica": True, "frase": str(frase)}


def animar_peca_rabisco(base, final, frase, saida_dir=None, duracao=8.0,
                        progresso_fn=None, nome=None, ffmpeg=None):
    """Reels Rabisco 100% local a partir da peça no papel já pronta
    (frase e assinatura em tinta assentada, asset real): o desenho se
    revela em diagonal sobre o papel, estufando de leve, a frase entra
    depois e o último trecho fica parado pra leitura. Montagem local
    com Pillow + ffmpeg; não é LTX e não usa foto de banco."""
    ffmpeg = ffmpeg or shutil.which("ffmpeg") or (
        "/opt/homebrew/bin/ffmpeg" if Path("/opt/homebrew/bin/ffmpeg").exists() else None)
    if not ffmpeg:
        raise RuntimeError("ffmpeg não encontrado neste Mac.")
    from PIL import Image, ImageFilter
    base_p, final_p = Path(base), Path(final)
    if not base_p.is_file() or not final_p.is_file():
        raise ValueError("Faltou a base ou a peça final do Rabisco para animar.")
    destino = Path(saida_dir) if saida_dir else SAIDAS
    destino.mkdir(parents=True, exist_ok=True)
    nome = nome or ("rabisco-reels-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".mp4")
    arquivo = destino / nome
    W, H, FPS = 1080, 1920, 24
    total = int(duracao * FPS)
    img_base = Image.open(base_p).convert("RGB")
    img_final = Image.open(final_p).convert("RGB")
    # cor do papel na borda da peça, pra margem não virar outro fundo
    borda = img_final.resize((8, 8))
    papel = tuple(int(sum(c[i] for c in borda.getdata()) / 64) for i in range(3))
    if progresso_fn:
        progresso_fn({"etapa": "montagem", "atual": 1, "total": 3,
                      "mensagem": "Montando o Reels no seu Mac: desenho se revelando, frase entrando, respiro no fim…"})
    def quadro(t):
        # escala: estufa de leve até 5,5s e para (respiro final parado)
        k = min(t / 5.5, 1.0); k = k * k * (3 - 2 * k)
        escala = 0.99 + 0.025 * k
        pw = int(W * escala); ph = int(pw * img_final.height / img_final.width)
        x0, y0 = (W - pw) // 2, (H - ph) // 2
        tela = Image.new("RGB", (W, H), papel)
        b = img_base.resize((pw, ph), Image.LANCZOS)
        # revelação diagonal do desenho (0 a 3,2s)
        p = max(0.0, min(t / 3.2, 1.0))
        if p < 1.0:
            masc = Image.linear_gradient("L").resize((pw, ph)).rotate(-35, expand=False, fillcolor=0)
            # limiar suave conforme o progresso
            lim = int(255 * p)
            masc = masc.point(lambda v, lim=lim: 255 if v < lim else max(0, 255 - (v - lim) * 4))
            tela.paste(b, (x0, y0), masc)
        else:
            tela.paste(b, (x0, y0))
        # frase + assinatura entram (3,2 a 4,8s) sobre o mesmo desenho
        a = max(0.0, min((t - 3.2) / 1.6, 1.0)); a = a * a * (3 - 2 * a)
        if a > 0:
            f = img_final.resize((pw, ph), Image.LANCZOS)
            if a < 1.0:
                tela.paste(Image.blend(b, f, a), (x0, y0))
            else:
                tela.paste(f, (x0, y0))
        return tela
    cmd = [ffmpeg, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
           "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-profile:v", "high",
           "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "96k", "-shortest",
           "-movflags", "+faststart", str(arquivo)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        for i in range(total):
            proc.stdin.write(quadro(i / FPS).tobytes())
        proc.stdin.close()
        erro = proc.stderr.read().decode("utf-8", "ignore")
        proc.wait(timeout=300)
    except Exception:
        proc.kill(); raise
    if proc.returncode or not arquivo.is_file() or arquivo.stat().st_size < 10000:
        raise RuntimeError("A montagem do Reels Rabisco falhou: " + erro[-400:])
    if progresso_fn:
        progresso_fn({"etapa": "pronto", "atual": 3, "total": 3,
                      "mensagem": "Reels Rabisco pronto. Assiste aí embaixo."})
    return {"arquivo": str(arquivo), "nome": nome, "resolucao": "1080x1920",
            "duracao": duracao, "telas": 1, "sem_musica": True,
            "frase": str(frase), "bytes": arquivo.stat().st_size}


def _suave(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

def _coracao(n=420, seed=7):
    rnd = random.Random(seed); pts = []
    # jitter suave: soma de senos, não ruído ponto a ponto
    f = [(rnd.uniform(1, 3), rnd.uniform(0, 6.28), rnd.uniform(2, 6)) for _ in range(4)]
    for i in range(n + 1):
        t = 2 * math.pi * i / n
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        j = sum(a * math.sin(k * t + ph) for k, ph, a in f)
        pts.append((x + j * 0.06, -y + j * 0.05))
    return pts  # x em [-16,16], y em [-12,17] aprox, ponta embaixo

def _fio(seed=11):
    """Entrada pela direita + fio enrolando como novelo dentro do
    coração: voltas elípticas girando de eixo, cada vez maiores e mais
    apertadas, até ocupar todos os espaços."""
    rnd = random.Random(seed); pts = []
    for i in range(90):
        u = i / 89
        x = 2.6 + (0.02 - 2.6) * _suave(u)
        y = -0.62 + (0.02 + 0.62) * u + 0.14 * math.sin(u * math.pi)
        pts.append((x, y))
    f = [(rnd.uniform(2, 4), rnd.uniform(0, 6.28), rnd.uniform(0.02, 0.05)) for _ in range(3)]
    for k in range(16):
        s = min(0.98, 0.18 + 0.053 * k)
        rx, ry = 0.96 * s, 0.66 * s
        tilt = k * 0.42 + rnd.uniform(-0.06, 0.06)
        cx, cy = rnd.uniform(-0.03, 0.03), 0.02 + rnd.uniform(-0.03, 0.03)
        for i in range(91):
            a = 2 * math.pi * i / 90
            mod = 1 + sum(am * math.sin(fr * a + ph) for fr, ph, am in f)
            ex, ey = rx * mod * math.cos(a), ry * mod * math.sin(a)
            pts.append((cx + ex * math.cos(tilt) - ey * math.sin(tilt),
                        cy + ex * math.sin(tilt) + ey * math.cos(tilt)))
    for k, s in enumerate([0.58, 0.45, 0.33, 0.21]):
        rx, ry = 0.96 * s, 0.66 * s
        tilt = 1.1 + k * 0.55
        for i in range(91):
            a = 2 * math.pi * i / 90
            ex, ey = rx * math.cos(a), ry * math.sin(a)
            pts.append((ex * math.cos(tilt) - ey * math.sin(tilt),
                        0.02 + ex * math.sin(tilt) + ey * math.cos(tilt)))
    return pts

def animar_fio_no_coracao(base_papel, frase, saida_dir=None, duracao=9.0,
                          progresso_fn=None, nome=None, ffmpeg=None,
                          assinatura=None, fonte=None):
    ffmpeg = ffmpeg or shutil.which("ffmpeg") or (
        "/opt/homebrew/bin/ffmpeg" if Path("/opt/homebrew/bin/ffmpeg").exists() else None)
    if not ffmpeg:
        raise RuntimeError("ffmpeg não encontrado neste Mac.")
    from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance
    destino = Path(saida_dir) if saida_dir else Path.home() / "IA-Local" / "saidas"
    destino.mkdir(parents=True, exist_ok=True)
    nome = nome or ("rabisco-fio-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".mp4")
    arquivo = destino / nome
    W, H, FPS = 1080, 1920, 24
    total = int(duracao * FPS)
    # papel: reaproveita a textura da base, apagando o desenho com blur forte
    # papel limpo: cor amostrada da base + grão e fibras, sem fantasma
    # do desenho anterior (blur da peça antiga vazava a imagem)
    amostra = (Image.open(base_papel).convert("RGB").resize((1, 1)).getpixel((0, 0))
               if base_papel and Path(base_papel).is_file() else (232, 222, 202))
    base_cor = tuple(min(255, int(c * 1.06) + 6) for c in amostra)
    papel = Image.new("RGB", (W, H), base_cor)
    ruido = Image.effect_noise((W, H), 14).convert("L")
    papel = Image.blend(papel, Image.merge("RGB", (ruido, ruido, ruido)), 0.05)
    rnd_p = random.Random(4); dp = ImageDraw.Draw(papel)
    for _ in range(900):
        x, y = rnd_p.uniform(0, W), rnd_p.uniform(0, H)
        l, a = rnd_p.uniform(4, 16), rnd_p.uniform(0, 6.28)
        tom = rnd_p.choice([(210, 198, 178), (238, 230, 214), (222, 210, 190)])
        dp.line([(x, y), (x + l * math.cos(a), y + l * math.sin(a))], fill=tom, width=1)
    papel = papel.filter(ImageFilter.GaussianBlur(0.6))
    cor = _coracao(); fio = _fio()
    CX, CY, ESC = W / 2, 810, 23.5  # coração ~750px de largura
    def transf(p, deform, tremor, t):
        x, y = p
        # deformação: estica pros lados e a ponta desce conforme o fio ocupa
        sx = 1 + 0.11 * deform; sy = 1 + 0.05 * deform
        px = CX + x * ESC * sx + tremor * math.sin(t * 47 + y)
        py = CY + y * ESC * sy + (14 * deform if y > 8 else 0) + tremor * math.cos(t * 53 + x)
        return (px, py)
    def traco(d, pts, largura, alfa):
        if len(pts) < 2: return
        d.line(pts, fill=(38, 34, 30, alfa), width=largura, joint="curve")
    # frase e assinatura em camada própria (entram no fim)
    camada = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dc = ImageDraw.Draw(camada)
    fontes = [fonte or "", str(Path.home() / "Library/Fonts/SnellRoundhand.ttc"),
              "/System/Library/Fonts/Supplemental/SnellRoundhand.ttc",
              "/System/Library/Fonts/Supplemental/Bradley Hand Bold.ttf",
              "/System/Library/Fonts/Supplemental/Apple Chancery.ttf"]
    fnt = None
    for c in fontes:
        if c and Path(c).exists():
            try: fnt = ImageFont.truetype(c, 74); break
            except Exception: pass
    if fnt is None: fnt = ImageFont.load_default()
    palavras, linhas, atual = str(frase).split(), [], ""
    for p in palavras:
        teste = (atual + " " + p).strip()
        if len(teste) <= 22 or not atual: atual = teste
        else: linhas.append(atual); atual = p
    if atual: linhas.append(atual)
    y = 1450
    for linha in linhas:
        b = dc.textbbox((0, 0), linha, font=fnt)
        dc.text(((W - (b[2] - b[0])) // 2 - b[0], y), linha, font=fnt, fill=(38, 34, 30, 255))
        y += 104
    ass = Path(assinatura) if assinatura else Path(__file__).resolve().parent / "assets" / "assinatura-victor.png"
    if not ass.is_file():
        raise RuntimeError("Asset da assinatura não encontrado: " + str(ass))
    aimg = Image.open(ass).convert("RGBA")
    # fundo claro do asset vira transparente de verdade (sem retângulo)
    from PIL import ImageChops as _IC
    cinza = aimg.convert("L").point(lambda v: max(0, min(255, int((248 - v) * 4))))
    aimg.putalpha(_IC.multiply(aimg.getchannel("A"), cinza))
    # recorta o transparente sobrando e escala
    caixa = aimg.getbbox()
    if caixa: aimg = aimg.crop(caixa)
    larg = 190; aimg = aimg.resize((larg, int(aimg.height * larg / aimg.width)), Image.LANCZOS)
    camada.alpha_composite(aimg, ((W - larg) // 2, y + 26))
    if progresso_fn:
        progresso_fn({"etapa": "montagem", "atual": 1, "total": 3,
                      "mensagem": "Animando o fio no papel: ele entra, enrola e empurra as paredes do coração…"})
    def quadro(t):
        tela = papel.copy().convert("RGBA")
        d = ImageDraw.Draw(tela)
        # tempos: coração se desenha 0-1,6 · fio entra/enrola 1,6-6,2 ·
        # limite e silêncio 6,2-7,0 · frase entra 6,8-7,8 · respiro até o fim
        p_cor = _suave(t / 1.6)
        p_fio = _suave((t - 1.6) / 4.6)
        deform = p_fio
        pulso = 0.012 * math.sin(t * 6.4) * (1 - p_fio * 0.7) if t < 6.2 else 0
        tremor = 2.6 * _suave((t - 5.2) / 1.0) * (1 - _suave((t - 6.2) / 0.8)) if t > 5.2 else 0
        def T(p): return transf(p, deform + pulso, tremor, t)
        # fio primeiro (fica dentro), coração por cima
        if p_fio > 0:
            n = max(2, int(len(fio) * p_fio))
            pts = [T((x * 16, y * 17)) for x, y in fio[:n]]
            camada_fio = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            df = ImageDraw.Draw(camada_fio)
            traco(df, pts, 4, 205)
            traco(df, [(x + 2, y + 1) for x, y in pts], 2, 80)
            mascara = Image.new("L", (W, H), 0)
            ImageDraw.Draw(mascara).polygon([T(p) for p in cor], fill=255)
            mascara = mascara.filter(ImageFilter.GaussianBlur(2))
            # a entrada do fio fica fora do coração: desenha o trecho inicial
            # sem máscara e o enrolado com máscara
            traco(d, pts[:90], 4, 205)
            alfa = camada_fio.split()[3]
            from PIL import ImageChops
            camada_fio.putalpha(ImageChops.multiply(alfa, mascara))
            tela.alpha_composite(camada_fio)
            d = ImageDraw.Draw(tela)
        n = max(2, int(len(cor) * p_cor))
        pts = [T(p) for p in cor[:n]]
        traco(d, pts, 7, 240)
        traco(d, [(x + 3, y + 2) for x, y in pts], 2, 80)
        a = _suave((t - 6.8) / 1.0)
        if a > 0:
            c = camada.copy()
            if a < 1:
                alfa = c.split()[3].point(lambda v: int(v * a)); c.putalpha(alfa)
            tela.alpha_composite(c, (0, int(14 * (1 - a))))
        return tela.convert("RGB")
    cmd = [ffmpeg, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-f", "lavfi", "-i",
           "anullsrc=channel_layout=stereo:sample_rate=44100",
           "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-profile:v", "high",
           "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "96k", "-shortest", "-movflags", "+faststart",
           str(arquivo)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        for i in range(total):
            proc.stdin.write(quadro(i / FPS).tobytes())
        proc.stdin.close(); erro = proc.stderr.read().decode("utf-8", "ignore")
        proc.wait(timeout=300)
    except Exception:
        proc.kill(); raise
    if proc.returncode or not arquivo.is_file() or arquivo.stat().st_size < 10000:
        raise RuntimeError("A animação do fio falhou: " + erro[-400:])
    if progresso_fn:
        progresso_fn({"etapa": "pronto", "atual": 3, "total": 3,
                      "mensagem": "Reels do fio pronto. Assiste aí embaixo."})
    return {"arquivo": str(arquivo), "nome": nome, "resolucao": "1080x1920",
            "duracao": duracao, "telas": 1, "sem_musica": True,
            "frase": str(frase), "bytes": arquivo.stat().st_size}
