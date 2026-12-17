#!/usr/bin/env python3
"""Ajudante local do chat VivioMed.

Serve o app texto no traço e expõe ferramentas JSON só para 127.0.0.1:
  POST /api/buscar  {"consulta": "..."}  -> busca na web aberta
  POST /api/abrir   {"url": "..."}       -> texto legível da página
  POST /api/fotos   {"consulta": "..."}  -> fotos do Openverse
  GET  /api/status                       -> saúde do ajudante
  GET  /api/versao                       -> versão dos arquivos do app (a tela
                                            recarrega sozinha quando muda)
  /api/instagram/{status,feed,publish,delete,connect}
                                         -> proxy local pro Worker do Instagram
                                            (o navegador em 127.0.0.1 não chama
                                            o Worker direto: CORS barra)

Só biblioteca padrão do Python 3. Sem chave de API.
Uso: python3 agente-local.py [--port 8765] [--directory CAMINHO]
"""
import argparse
import contextlib
import hashlib
import html
import ipaddress
import json
import re
import shutil
import os
import subprocess
import signal
import threading
import time
import unicodedata
import uuid
import xml.etree.ElementTree as ET
from datetime import datetime
import sys
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import midia_local as midia
except Exception:  # sem o módulo, o agente segue só com texto e avisa
    midia = None
try:
    import workflows_marcas as workflows
except Exception:  # workflows por marca indisponíveis, resto segue
    workflows = None
try:
    import conhecimento
except Exception:
    conhecimento = None
try:
    import instagram_intel
except Exception:  # sem o módulo, o resto do app segue
    instagram_intel = None

VERSAO_AJUDANTE = 19
INICIADO_EM = time.time()
ENDPOINTS = ["/api/status", "/api/versao", "/api/buscar", "/api/abrir", "/api/fotos",
             "/api/midia/status", "/api/midia/foto", "/api/midia/gerar-imagem",
             "/api/midia/editorial", "/api/midia/recorte", "/api/midia/magica", "/api/midia/video", "/api/midia/video/status",
             "/api/midia/video/instalar-modelo", "/api/midia/abrir-pasta",
             "/api/midia/reels", "/api/midia/videos-recentes",
             "/api/midia/montagem-rabisco", "/api/midia/job/", "/api/midia/job/<id>/cancelar",
             "/api/agente/status",
             "/api/agente/rodar", "/api/agente/memoria", "/api/agente/config",
             "/api/metrics", "/api/splash/status", "/api/splash/start",
             "/api/splash/stop", "/api/splash/chat", "/api/splash/stats",
             "/v1/models", "/v1/chat/completions",
             "/api/instagram/status", "/api/instagram/feed",
             "/api/instagram/publish", "/api/instagram/delete",
             "/api/instagram/connect", "/api/instagram/insights",
             "/api/ollama/chat",
             "/api/painel/escolha", "/api/painel/estado", "/api/painel/criacao", "/api/painel/pedido",
             "/api/painel/criacao/decisao", "/api/painel/pedido", "/api/painel/design", "/api/painel/editor",
             "/api/painel/sugerir", "/api/painel/publicadas",
             "/api/workflow/catalogo", "/api/workflow/rabisco", "/api/workflow/rabisco-reels",
             "/api/workflow/rabisco/aprovar", "/api/workflow/rabisco/aprendizado",
             "/api/conversa", "/api/conversa/limpar", "/api/conhecimento/registrar",
             "/api/workflow/viviomed", "/api/workflow/webdiet",
             "/api/conhecimento/buscar", "/api/conhecimento/registrar", "/api/resumo-semana",
             "/api/consumo", "/api/motores/status",
             "/api/motores/liberar-texto", "/api/motores/ciclo-teste",
             "/api/consumo-barra/instalar"]
# Proxy do Instagram: o app local (127.0.0.1) não chama o Worker direto do
# navegador (CORS só libera a origem pública). O helper repassa só estas
# rotas fixas, com a chave que o navegador já manda no cabeçalho. Nada de
# URL arbitrária, e a chave nunca vai pra log.
INSTAGRAM_WORKER_ORIGIN = "https://webdiet-mcp.vmartellacci.workers.dev"
INSTAGRAM_ROTAS = {  # rota local -> (método, rota no Worker)
    "/api/instagram/status": ("GET", "/instagram/status"),
    "/api/instagram/feed": ("GET", "/instagram/feed"),
    "/api/instagram/publish": ("POST", "/instagram/publish"),
    "/api/instagram/delete": ("POST", "/instagram/delete"),
    "/api/instagram/connect": ("POST", "/instagram/connect"),
    "/api/instagram/insights": ("GET", "/instagram/insights"),  # só leitura, pro painel
}
MAX_PROXY_BODY = 32 * 1024 * 1024  # publish é multipart com as imagens
PROXY_TIMEOUTS = {"/instagram/publish": 290}  # a tela espera 180 s; carrossel de 7 telas leva mais que 58 s no Graph e o post saía sem a resposta voltar
PROXY_TIMEOUT = 20
UA = "VivioMedLocal/2.0 (app local no Mac do Victor; busca a pedido dele)"
# APIs científicas (EBI/Europe PMC, NCBI) respondem 403 para UA de app
# desconhecido. Nessas, vai UA de navegador comum, como o Safari do Mac.
UA_NAVEGADOR = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/605.1.15 (KHTML, like Gecko) "
                "Version/17.4 Safari/605.1.15")
TIMEOUT = 10
MAX_BODY = 4 * 1024 * 1024  # conversa com histórico longo passa de 64 KB; imagens do publish vão por multipart
MAX_PAGE = 1_500_000
SPLASH_BIN = "/opt/homebrew/bin/splash"
SPLASH_MODEL_SPEC = "unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_M"
SPLASH_PID_FILE = Path.home() / "IA-Local" / "logs" / "splash-managed.json"
_SPLASH_LOCK = threading.Lock()
_SPLASH_ULTIMO_USO = {"em": time.time()}
# 30 min: o modelo fica quente para a próxima sugestão/peça (o cold start
# do Qwen custa ~6 s aqui). Imagem/vídeo continuam descarregando o Qwen
# antes de começar, então a janela maior não atrapalha os motores pesados.
SPLASH_OCIOSO_S = 30 * 60
_SPLASH_STATUS_TTL = 0.5
_SPLASH_STATUS_CACHE = {"em": 0.0, "dados": None}
_SPLASH_STATUS_LOCK = threading.Lock()
# Ponte OpenBot -> Splash (2026-12-14): o OpenBot aponta pro app do dock
# (127.0.0.1:8765/v1), nunca direto pro Splash. Pedido de texto com o
# Splash parado liga sozinho e espera; ocioso desliga e devolve a
# memória. Um modelo só, o Qwen4-35B-A3B, contexto 64K, saída 4096.
SPLASH_CONTEXTO = 65536
SPLASH_SAIDA_MAX = 4096
_SPLASH_ATIVOS = {"geracoes": 0}
_SPLASH_ATIVOS_LOCK = threading.Lock()
_SPLASH_STATS = []  # últimas gerações da ponte: tempo e tamanho, sem conteúdo
SPLASH_ESFORCO_SUGESTAO = "none"  # respostas curtas: sem raciocínio longo
SPLASH_ESFORCO_TEXTO = "low"      # post completo local: um pouco de raciocínio


def fetch(url, timeout=TIMEOUT, accept="text/html,application/json", ua=None):
    req = urllib.request.Request(
        url, headers={"User-Agent": ua or UA, "Accept": accept,
                      "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read(MAX_PAGE + 1)
        return resp.geturl(), resp.headers.get_content_charset() or "utf-8", data[:MAX_PAGE]


def clean_text(s):
    s = html.unescape(re.sub(r"<[^>]+>", " ", s or ""))
    return re.sub(r"\s+", " ", s).strip()


# ---------------------------------------------------------------- busca web
def parse_bing(page):
    results = []
    for block in re.findall(r'<li class="b_algo".*?</li>', page, re.S | re.I):
        m = re.search(r'<h2[^>]*>\s*<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', block, re.S | re.I)
        if not m:
            continue
        url = html.unescape(m.group(1))
        # Bing às vezes embrulha o destino em /ck/a?...&u=a1<base64>
        if "bing.com/ck/a" in url:
            q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
            u = (q.get("u") or [""])[0]
            if u.startswith("a1"):
                import base64
                try:
                    url = base64.urlsafe_b64decode(u[2:] + "=" * (-len(u[2:]) % 4)).decode()
                except Exception:
                    pass
        p = re.search(r"<p[^>]*>(.*?)</p>", block, re.S | re.I)
        results.append({
            "titulo": clean_text(m.group(2)),
            "url": url,
            "trecho": clean_text(p.group(1))[:400] if p else "",
        })
        if len(results) >= 6:
            break
    return [r for r in results if r["titulo"] and r["url"].startswith("http")]


def parse_ddg(page):
    results = []
    for m in re.finditer(
        r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>'
        r'(?:.*?<a[^>]+class="result__snippet"[^>]*>(.*?)</a>)?',
        page, re.S | re.I,
    ):
        url = html.unescape(m.group(1))
        if "uddg=" in url:
            q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
            url = (q.get("uddg") or [url])[0]
        if url.startswith("//"):
            url = "https:" + url
        results.append({
            "titulo": clean_text(m.group(2)),
            "url": url,
            "trecho": clean_text(m.group(3) or "")[:400],
        })
        if len(results) >= 6:
            break
    return [r for r in results if r["titulo"] and r["url"].startswith("http")]


# ------------------------------------------------------- busca científica
# Pedido do Victor mistura tema + instrução de formato ("monta um
# carrossel sobre GLP-1 e massa magra, com foto distinta em cada tela").
# Instrução não é termo de busca: sai tudo, sobra o tema, traduzido e
# fechado (GLP-1 entre aspas, senão o buscador lê gás de cozinha).
_MAPA_PT_EN = [
    ("massa magra", "lean mass"), ("massa muscular", "muscle mass"),
    ("massa livre de gordura", "fat-free mass"),
    ("tecido magro", "lean tissue"), ("perda de peso", "weight loss"),
    ("treino de forca", "resistance training"),
    ("treino resistido", "resistance training"),
    ("musculacao", "resistance training"),
    ("composicao corporal", "body composition"),
    ("pressao arterial", "blood pressure"),
    ("apneia do sono", "sleep apnea"),
    ("qualidade do sono", "sleep quality"),
    ("tirzepatida", "tirzepatide"), ("semaglutida", "semaglutide"),
    ("retatrutida", "retatrutide"), ("liraglutida", "liraglutide"),
    ("creatina", "creatine"), ("obesidade", "obesity"),
    ("sobrepeso", "overweight"), ("emagrecimento", "weight loss"),
    ("musculo", "muscle"), ("musculos", "muscle"),
    ("forca", "strength"), ("sono", "sleep"), ("proteina", "protein"),
    ("treino", "resistance training"), ("exercicio", "exercise"),
    ("idosos", "older adults"), ("idoso", "older adults"),
    ("idosas", "older adults"), ("idosa", "older adults"),
    ("adultos", "adults"), ("criancas", "children"),
    ("mulheres", "women"), ("homens", "men"),
    ("diabetes", "diabetes"), ("glicose", "glucose"),
    ("acucar", "glucose"), ("insulina", "insulin"),
    ("coracao", "heart"), ("cardiovascular", "cardiovascular"),
    ("inflamacao", "inflammation"), ("intestino", "gut"),
    ("microbiota", "microbiota"), ("vitamina", "vitamin"),
    ("cafeina", "caffeine"), ("jejum", "fasting"), ("dieta", "diet"),
    ("nutricao", "nutrition"), ("memoria", "memory"),
    ("depressao", "depression"), ("ansiedade", "anxiety"),
    ("corrida", "running"), ("sarcopenia", "sarcopenia"),
    ("osteoporose", "osteoporosis"), ("menopausa", "menopause"),
    ("testosterona", "testosterone"), ("colesterol", "cholesterol"),
    ("figado", "liver"), ("rim", "kidney"), ("ossos", "bone"),
    ("articulacao", "joint"), ("dor", "pain"), ("saude", "health"),
    ("revisao", "review"), ("meta-analise", "meta-analysis"),
    ("ensaio clinico", "clinical trial"), ("estudo", "study"),
    ("endocrinologia", "endocrinology"),
    ("medicina esportiva", "sports medicine"),
    ("nutrologia", "clinical nutrition"),
]
# Termos que marcam consulta científica/de saúde (já sem acento).
_TERMOS_CIENCIA = {
    "glp-1", "glp1", "tirzepatida", "tirzepatide", "semaglutida",
    "semaglutide", "retatrutida", "retatrutide", "liraglutida",
    "creatina", "creatine", "obesidade", "obesity", "musculo",
    "muscle", "massa", "sono", "sleep", "proteina", "protein",
    "treino", "exercicio", "exercise", "estudo", "revisao", "review",
    "diabetes", "sarcopenia", "idosos", "idoso", "emagrecimento",
    "endocrinologia", "nutrologia", "vitamina", "cafeina", "jejum",
    "inflamacao", "intestino", "menopausa", "testosterona",
    "colesterol", "osteoporose", "depressao", "ansiedade", "saude",
    "nutricao", "dieta", "forca", "strength", "lean",
}
# Instrução de formato/foto e palavras de ligação: nunca vão pra busca.
_INSTRUCAO = {
    "monta", "montar", "faz", "fazer", "gera", "gerar", "cria", "criar",
    "produz", "carrossel", "carousel", "cartao", "card", "post", "posts",
    "reels", "reel", "story", "stories", "texto", "traco", "foto",
    "fotos", "imagem", "imagens", "distinta", "distintas", "distinto",
    "distintos", "cada", "tela", "telas", "slide", "slides", "capa",
    "formato", "visual", "layout", "legenda", "viviomed", "quero",
    "queria", "pode", "favor", "sobre", "com", "sem", "para", "pra",
    "por", "pelo", "pela", "que", "dos", "das", "nos", "nas", "uma",
    "um", "uns", "umas", "de", "do", "da", "em", "no", "na", "ao",
    "aos", "as", "os", "e", "ou", "a", "o", "me", "hoje", "pauta",
    "busca", "buscar", "procura", "pesquisa", "acha", "noticia",
    "novidade", "novo", "nova", "recente", "gerada", "geradas",
    "local", "aprovado", "aprovo",
}


def _sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", str(s or "").lower())
                   if not unicodedata.combining(c))


def eh_consulta_cientifica(consulta):
    t = _sem_acento(consulta)
    return any(re.search(r"(?<![a-z0-9])" + re.escape(termo) + r"(?![a-z0-9])", t)
               for termo in _TERMOS_CIENCIA)


def termos_cientificos(consulta):
    """Tema limpo e em inglês: sem instrução, traduzido, sem repetir."""
    t = " " + re.sub(r"[^a-z0-9\s-]", " ", _sem_acento(consulta)) + " "
    t = t.replace(" glp1 ", " glp-1 ")
    for pt, en in sorted(_MAPA_PT_EN, key=lambda p: -len(p[0])):
        t = re.sub(r"(?<![a-z0-9])" + re.escape(pt) + r"(?![a-z0-9])",
                   " " + en.replace(" ", "_") + " ", t)
    termos = []
    for w in t.split():
        w = w.replace("_", " ")
        if len(w) <= 2 or w in _INSTRUCAO or w in termos:
            continue
        termos.append(w)
    return termos[:6]


def consulta_cientifica(consulta):
    """Consulta fechada p/ Europe PMC/PubMed: frase e GLP-1 entre aspas."""
    partes = []
    for termo in termos_cientificos(consulta):
        if termo == "glp-1" or " " in termo:
            partes.append('"' + termo.upper() + '"' if termo == "glp-1"
                          else '"' + termo + '"')
        else:
            partes.append(termo)
    return " AND ".join(partes)


def _trecho_estudo(autores, revista, ano, doi, resumo):
    cabeca = " · ".join(x for x in [autores, revista, str(ano or "")] if x)
    if doi:
        cabeca = (cabeca + " · " if cabeca else "") + "doi:" + doi
    resumo = clean_text(resumo or "")[:700]
    return (cabeca + (". Resumo: " + resumo if resumo else "")).strip()


def buscar_europe_pmc(consulta, fetch_fn=None):
    q = consulta_cientifica(consulta)
    if not q:
        return []
    url = ("https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=" +
           urllib.parse.quote("(" + q + ") AND (PUB_YEAR:[2023 TO 2026])") +
           "&format=json&pageSize=6&resultType=core")
    _, _, data = (fetch_fn or fetch)(url, timeout=15, accept="application/json",
                                     ua=UA_NAVEGADOR)
    payload = json.loads(data.decode("utf-8", "ignore"))
    out = []
    for r in (payload.get("resultList") or {}).get("result") or []:
        titulo = clean_text(r.get("title") or "")
        if not titulo:
            continue
        doi = r.get("doi") or ""
        revista = (((r.get("journalInfo") or {}).get("journal") or {}).get("title")
                   or r.get("journalTitle") or "")
        url_artigo = ("https://doi.org/" + doi if doi else
                      "https://europepmc.org/article/" +
                      str(r.get("source") or "MED") + "/" + str(r.get("id") or ""))
        out.append({
            "titulo": titulo, "url": url_artigo,
            "trecho": _trecho_estudo(r.get("authorString") or "", revista,
                                     r.get("pubYear") or "", doi,
                                     r.get("abstractText") or ""),
        })
    return out


def buscar_pubmed(consulta, fetch_fn=None):
    q = consulta_cientifica(consulta)
    if not q:
        return []
    fetch_fn = fetch_fn or fetch
    base = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    url = base + "esearch.fcgi?" + urllib.parse.urlencode(
        {"db": "pubmed", "term": q, "retmode": "json", "retmax": 6,
         "sort": "date"})
    _, _, data = fetch_fn(url, timeout=15, accept="application/json",
                          ua=UA_NAVEGADOR)
    ids = ((json.loads(data.decode("utf-8", "ignore")).get("esearchresult")
            or {}).get("idlist") or [])
    if not ids:
        return []
    url = base + "esummary.fcgi?" + urllib.parse.urlencode(
        {"db": "pubmed", "id": ",".join(ids), "retmode": "json"})
    _, _, data = fetch_fn(url, timeout=15, accept="application/json",
                          ua=UA_NAVEGADOR)
    resumo_meta = json.loads(data.decode("utf-8", "ignore")).get("result") or {}
    # Abstract vem do efetch (XML); esummary não traz.
    abstracts = {}
    try:
        url = base + "efetch.fcgi?" + urllib.parse.urlencode(
            {"db": "pubmed", "id": ",".join(ids), "retmode": "xml"})
        _, _, data = fetch_fn(url, timeout=15, accept="application/xml",
                              ua=UA_NAVEGADOR)
        for artigo in ET.fromstring(data).iter("PubmedArticle"):
            pmid = artigo.findtext(".//PMID") or ""
            partes = [clean_text("".join(el.itertext()))
                      for el in artigo.findall(".//AbstractText")]
            abstracts[pmid] = " ".join(p for p in partes if p)
    except Exception:
        abstracts = {}
    out = []
    for pmid in ids:
        meta = resumo_meta.get(pmid) or {}
        titulo = clean_text(meta.get("title") or "")
        if not titulo:
            continue
        autores = ", ".join(a.get("name") or "" for a in meta.get("authors") or [])
        doi = ""
        for aid in meta.get("articleids") or []:
            if aid.get("idtype") == "doi":
                doi = aid.get("value") or ""
        ano = (meta.get("pubdate") or "")[:4]
        out.append({
            "titulo": titulo,
            "url": ("https://doi.org/" + doi if doi else
                    "https://pubmed.ncbi.nlm.nih.gov/" + pmid + "/"),
            "trecho": _trecho_estudo(autores, meta.get("fulljournalname") or
                                     meta.get("source") or "", ano, doi,
                                     abstracts.get(pmid) or ""),
        })
    return out


def buscar_web(consulta, fetch_fn=None):
    consulta = str(consulta or "").strip()
    if not consulta:
        raise ValueError("Faltou a consulta da busca.")
    fetch_fn = fetch_fn or fetch
    erros = []
    cientifica = eh_consulta_cientifica(consulta)
    consulta_web = consulta
    if cientifica:
        # Ciência primeiro, com abstract e DOI: o modelo monta a peça
        # com isso, sem pedir DOI/PDF a ninguém. Bing/DDG só depois.
        for nome, fn in (("Europe PMC", buscar_europe_pmc),
                         ("PubMed", buscar_pubmed)):
            try:
                results = fn(consulta, fetch_fn=fetch_fn)
                if results:
                    return {"consulta": consulta, "fonte": nome,
                            "consulta_cientifica": consulta_cientifica(consulta),
                            "resultados": results}
                erros.append(f"{nome}: nenhum estudo")
            except Exception as e:
                erros.append(f"{nome}: {e}")
        # Fallback web com a consulta já limpa e fechada, nunca com a
        # instrução de formato nem GLP-1 solto.
        consulta_web = consulta_cientifica(consulta).replace(" AND ", " ") or consulta
    fontes = [
        ("Bing", "https://www.bing.com/search?" + urllib.parse.urlencode(
            {"q": consulta_web, "cc": "BR", "setlang": "pt-BR", "mkt": "pt-BR"}), parse_bing),
        ("DuckDuckGo", "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(consulta_web), parse_ddg),
    ]
    for nome, url, parser in fontes:
        try:
            _, charset, data = fetch_fn(url)
            results = parser(data.decode(charset, "ignore"))
            # Relevância mínima: resultado sem nenhum termo da consulta
            # no título/trecho é ruído de locale do buscador, não serve.
            termos = {t for t in re.findall(r"[a-z0-9-]{4,}", _sem_acento(consulta_web))}
            if termos:
                results = [r for r in results
                           if termos & set(re.findall(r"[a-z0-9-]{4,}",
                                                       _sem_acento(r["titulo"] + " " + r["trecho"])))]
            if results:
                return {"consulta": consulta, "fonte": nome, "resultados": results}
            erros.append(f"{nome}: nenhum resultado legível")
        except Exception as e:
            erros.append(f"{nome}: {e}")
    raise RuntimeError("A busca na web não respondeu agora (" + "; ".join(erros) + ").")



# ---------------------------------------------------------------- abrir página
class TextExtractor(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "nav", "footer", "header", "aside", "form", "button"}
    BLOCK = {"p", "h1", "h2", "h3", "h4", "li", "blockquote", "td", "div", "section", "article"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self._in_title = False
        self._skip = 0
        self.parts = []
        self._buf = []

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self._in_title = True
        if tag in self.SKIP:
            self._skip += 1
        if tag in self.BLOCK:
            self._flush()

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag in self.SKIP and self._skip:
            self._skip -= 1
        if tag in self.BLOCK:
            self._flush()

    def _flush(self):
        text = re.sub(r"\s+", " ", "".join(self._buf)).strip()
        self._buf = []
        if len(text) >= 40:
            self.parts.append(text)

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif not self._skip:
            self._buf.append(data)

    def text(self, limit=12000):
        self._flush()
        seen, out, total = set(), [], 0
        for p in self.parts:
            if p in seen:
                continue
            seen.add(p)
            out.append(p)
            total += len(p) + 2
            if total >= limit:
                break
        return "\n\n".join(out)[:limit]


def _host_publico(host):
    host = (host or "").lower()
    if host in ("localhost", "") or host.endswith(".local"):
        return False
    try:
        ip = ipaddress.ip_address(host)
        return ip.is_global
    except ValueError:
        return True  # nome público; o fetch resolve


def abrir_pagina(url):
    url = str(url or "").strip()
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not _host_publico(parsed.hostname):
        raise ValueError("Só abro página pública http/https. Confira o link.")
    final, charset, data = fetch(url, timeout=12)
    if not _host_publico(urllib.parse.urlparse(final).hostname):
        raise ValueError("O link redirecionou para um endereço local. Não abri.")
    page = data.decode(charset, "ignore")
    ex = TextExtractor()
    try:
        ex.feed(page)
    except Exception:
        pass
    texto = ex.text()
    if len(texto) < 80:
        texto = clean_text(page)[:12000]
    if not texto:
        raise RuntimeError("A página abriu, mas não tinha texto legível (pode exigir login ou JavaScript).")
    return {"url": final, "titulo": clean_text(ex.title)[:300], "texto": texto}


# ---------------------------------------------------------------- fotos
def buscar_fotos_legado(consulta):
    consulta = str(consulta or "").strip()
    if not consulta:
        raise ValueError("Faltou a cena da foto.")
    # Cena específica demais volta vazia no Openverse: simplifica aos poucos.
    tentativas = [consulta]
    palavras = consulta.split()
    while len(palavras) > 2:
        palavras = palavras[:-1]
        tentativas.append(" ".join(palavras))
    payload = None
    for tentativa in tentativas:
        url = "https://api.openverse.org/v1/images/?" + urllib.parse.urlencode({
            "q": tentativa, "page_size": 20,
            "fields": "title,url,foreign_landing_url,license,license_url,width,height,creator",
        })
        ultimo_erro = None
        for _retry in range(2):
            try:
                _, _, data = fetch(url, timeout=20, accept="application/json")
                break
            except Exception as e:
                ultimo_erro = e
        else:
            raise RuntimeError(f"O banco de fotos não respondeu agora ({ultimo_erro}). Tente de novo em instantes.")
        payload = json.loads(data.decode("utf-8", "ignore"))
        termos = {t for t in re.findall(r"[a-z]{3,}", tentativa.lower())}
        relevantes = [r for r in payload.get("results") or []
                      if termos & set(re.findall(r"[a-z]{3,}", (r.get("title") or "").lower()))]
        if relevantes:
            payload["results"] = relevantes
            consulta = tentativa
            break
    fotos, seen = [], set()
    for r in payload.get("results") or []:
        img = r.get("url") or ""
        if not img.startswith("http") or img in seen:
            continue
        seen.add(img)
        fotos.append({
            "titulo": r.get("title") or "Foto sem título",
            "url": img,
            "origem": r.get("foreign_landing_url") or "",
            "licenca": (r.get("license") or "").upper(),
            "licenca_url": r.get("license_url") or "",
            "autor": r.get("creator") or "",
            "largura": r.get("width") or 0,
            "altura": r.get("height") or 0,
        })
    fotos.sort(key=lambda f: (f["largura"] * f["altura"]), reverse=True)
    if not fotos:
        raise RuntimeError(f"Nenhuma foto encontrada para “{consulta}”. Tente a cena em inglês, mais simples.")
    return {"consulta": consulta, "fonte": "Openverse", "fotos": fotos[:8]}


def buscar_fotos(consulta):
    """Fotos pontuadas pelo gosto VivioMed, melhor primeiro, com nota,
    motivos, escolhida e alternativas para trocar com um toque."""
    if midia is None:
        r = buscar_fotos_legado(consulta)
        return {**r, "escolhida": r["fotos"][0], "alternativas": r["fotos"][1:3],
                "aviso": "midia_local.py não está ao lado do agente; foto sem pontuação de gosto."}
    r = midia.buscar_fotos_pontuadas(consulta)
    return {"consulta": r["consulta"], "fonte": ", ".join(r["bancos"]),
            "bancos": r["bancos"], "fotos": r["fotos"],
            "escolhida": r["escolhida"], "alternativas": r["alternativas"],
            "aviso": r.get("aviso") or ""}


# ---------------------------------------------------------------- agente autônomo
# Memória persistente + rotina de pauta + fila de aprovação.
# A autonomia vale enquanto este processo estiver rodando no Mac.
# Nada publica sem o toque do Victor: aprovar só abre a peça no app.
AGENT_HOME = Path(os.environ.get("VIVIOMED_AGENT_HOME") or (Path.home() / "IA-Local" / "agente-viviomed"))
MEMORY_FILE = AGENT_HOME / "memoria.json"
SPLASH_URL = os.environ.get("SPLASH_URL", "http://127.0.0.1:8000")
SPLASH_MODEL = os.environ.get("SPLASH_MODEL", "qwen4-35b-a3b")
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
MODEL = os.environ.get("VIVIOMED_MODEL", "qwen4:35b-a3b")
TIPOS = ["carrossel", "cartao", "reels", "texto", "story"]
SPEC_TIPO = {"reels": "cartao", "story": "cartao"}
_mem_lock = threading.Lock()
_agent_state = {"rodando": False, "ultima_rodada": None, "ultimo_erro": None, "_slots_feitos": set()}

# ---- conversa local: a janela pode fechar, a linha do tempo não pode sumir
# Uma fita por marca. Fechar a janela não apaga o fio nem troca a marca.
CONVERSA_ARQUIVO = Path(__file__).resolve().parent / "conversa-local.json"
CONVERSA_MEMORIA = Path(__file__).resolve().parent / "memoria-conversa.md"
_conversa_lock = threading.Lock()
CONVERSA_MAX = 200
CONVERSA_MARCAS = ("viviomed", "webdiet", "rabisco")
# Frases gravadas só no teste da memória. Não entram na conversa de verdade.
_CONVERSA_TESTE = {
    "monte uma peça com gotas de água e óleo",
    "agora faz a legenda dessa peça",
    "teste de memória: responda só ok",
}


def _texto_curto(s, limite=160):
    return " ".join(str(s or "").split())[:limite]


def _marca_conversa(valor):
    marca = str(valor or "").strip().lower()
    return marca if marca in CONVERSA_MARCAS else None


def _limpar_msgs(brutas):
    limpas = []
    for m in brutas or []:
        if not isinstance(m, dict) or m.get("role") not in ("user", "assistant", "system"):
            continue
        c = str(m.get("content") or "")
        if not c.strip():
            continue
        limpas.append({"role": m["role"], "content": c[:20000], "quando": m.get("quando") or None})
    return limpas[-CONVERSA_MAX:]


def _eh_conversa_teste(msgs):
    users = [m["content"].strip() for m in msgs if m.get("role") == "user"]
    return bool(users) and "teste de memória: responda só ok" in users and all(u in _CONVERSA_TESTE for u in users)


def _resumo_da_conversa(mensagens):
    """Memória curta: pedidos antigos e onde a conversa parou. Cabe no modelo mesmo com a janela fechada."""
    if not mensagens:
        return ""
    corte = mensagens[:-8] if len(mensagens) > 8 else []
    pedidos = []
    for m in corte:
        if m.get("role") != "user":
            continue
        t = _texto_curto(m.get("content"), 140)
        if t and (not pedidos or pedidos[-1] != t):
            pedidos.append(t)
    onde = []
    for m in mensagens[-8:]:
        quem = "Victor" if m.get("role") == "user" else ("Ême" if m.get("role") == "assistant" else "sistema")
        t = _texto_curto(m.get("content"), 180)
        if t:
            onde.append(f"{quem}: {t}")
    partes = []
    if pedidos:
        partes.append("Pedidos anteriores:\n" + "\n".join(pedidos[-12:]))
    if onde:
        partes.append("Onde paramos:\n" + "\n".join(onde))
    return "\n\n".join(partes)


def _bloco_vazio():
    return {"resumo": "", "mensagens": [], "atualizado": None}


def _ler_conversas():
    try:
        d = json.loads(CONVERSA_ARQUIVO.read_text("utf-8"))
        if not isinstance(d, dict):
            raise ValueError("formato")
    except Exception:
        return {"versao": 2, "ativa": None, "marcas": {}}
    if d.get("versao") == 2 and isinstance(d.get("marcas"), dict):
        marcas = {}
        for nome, bloco in d["marcas"].items():
            if nome not in CONVERSA_MARCAS or not isinstance(bloco, dict):
                continue
            msgs = _limpar_msgs(bloco.get("mensagens"))
            if _eh_conversa_teste(msgs):
                continue
            marcas[nome] = {"resumo": bloco.get("resumo") or _resumo_da_conversa(msgs),
                            "mensagens": msgs, "atualizado": bloco.get("atualizado")}
        ativa = _marca_conversa(d.get("ativa"))
        if ativa not in marcas:
            ativa = next(iter(marcas), None)
        return {"versao": 2, "ativa": ativa, "marcas": marcas}
    msgs = _limpar_msgs(d.get("mensagens"))
    if _eh_conversa_teste(msgs):
        return {"versao": 2, "ativa": None, "marcas": {}}
    marca = _marca_conversa(d.get("marca")) or "viviomed"
    return {"versao": 2, "ativa": marca, "marcas": {
        marca: {"resumo": d.get("resumo") or _resumo_da_conversa(msgs),
                "mensagens": msgs, "atualizado": d.get("atualizado")}
    }}


def _escrever_memoria_legivel(dados):
    agora = datetime.now().isoformat(timespec="seconds")
    linhas = ["# Memória da conversa local",
              f"Atualizado em {agora}. Cada marca tem o próprio fio. A janela pode fechar.",
              ""]
    ativa = dados.get("ativa")
    for nome in CONVERSA_MARCAS:
        bloco = (dados.get("marcas") or {}).get(nome) or _bloco_vazio()
        msgs = bloco.get("mensagens") or []
        marca = " (aberta por último)" if nome == ativa else ""
        linhas.append(f"## {nome}{marca} · {len(msgs)} mensagens")
        if not msgs:
            linhas.append("(ainda vazia)")
            linhas.append("")
            continue
        if bloco.get("resumo"):
            linhas.append(bloco["resumo"])
            linhas.append("")
        linhas.append("Últimas falas:")
        for m in msgs[-8:]:
            quem = "Victor" if m["role"] == "user" else ("Ême" if m["role"] == "assistant" else "sistema")
            linhas.append(f"- {quem}: {_texto_curto(m['content'], 220)}")
        linhas.append("")
    CONVERSA_MEMORIA.write_text("\n".join(linhas).rstrip() + "\n", "utf-8")


def _gravar_conversas(dados):
    tmp = CONVERSA_ARQUIVO.with_suffix(".tmp")
    tmp.write_text(json.dumps(dados, ensure_ascii=False), "utf-8")
    tmp.replace(CONVERSA_ARQUIVO)
    _escrever_memoria_legivel(dados)


def _resposta_conversa(dados, marca):
    bloco = (dados.get("marcas") or {}).get(marca) or _bloco_vazio() if marca else _bloco_vazio()
    msgs = bloco.get("mensagens") or []
    ativas = {nome: len((bloco_m or {}).get("mensagens") or [])
              for nome, bloco_m in (dados.get("marcas") or {}).items()}
    return {"ok": True, "mensagens": msgs, "resumo": bloco.get("resumo") or "",
            "marca": marca, "ativa": dados.get("ativa"), "atualizado": bloco.get("atualizado"),
            "total": len(msgs), "ativas": ativas,
            "arquivo": str(CONVERSA_ARQUIVO), "memoria": str(CONVERSA_MEMORIA)}


def carregar_conversa(marca=None):
    with _conversa_lock:
        dados = _ler_conversas()
    pedida = _marca_conversa(marca)
    marca_eff = pedida or dados.get("ativa")
    return _resposta_conversa(dados, marca_eff)


def salvar_conversa(payload):
    """Guarda o fio desta marca e reescreve a memória legível. Sobrevive a fechar a janela."""
    msgs = payload.get("mensagens") or []
    if not isinstance(msgs, list):
        raise ValueError("mensagens precisa ser uma lista")
    marca = _marca_conversa(payload.get("marca")) or "viviomed"
    limpas = _limpar_msgs(msgs)
    if _eh_conversa_teste(limpas):
        limpas = []
    resumo = _resumo_da_conversa(limpas)
    agora = datetime.now().isoformat(timespec="seconds")
    with _conversa_lock:
        dados = _ler_conversas()
        dados["versao"] = 2
        dados["ativa"] = marca
        dados.setdefault("marcas", {})[marca] = {
            "resumo": resumo, "mensagens": limpas, "atualizado": agora}
        _gravar_conversas(dados)
    return _resposta_conversa(dados, marca)


def limpar_conversa(marca=None):
    pedida = _marca_conversa(marca)
    with _conversa_lock:
        if not pedida:
            for p in (CONVERSA_ARQUIVO, CONVERSA_MEMORIA):
                try:
                    p.unlink()
                except FileNotFoundError:
                    pass
            dados = {"versao": 2, "ativa": None, "marcas": {}}
        else:
            dados = _ler_conversas()
            (dados.get("marcas") or {}).pop(pedida, None)
            if dados.get("ativa") == pedida:
                dados["ativa"] = next(iter(dados.get("marcas") or {}), None)
            _gravar_conversas(dados)
    return _resposta_conversa(dados, pedida)


def _recolher_splash_zumbi(pid):
    """O Splash é filho deste processo. Depois de um os.execv o objeto
    Popen se perde, mas o filho continua registrado; se ele morre e vira
    zumbi, os.kill(pid, 0) ainda responde vivo. waitpid(WNOHANG) recolhe
    o zumbi e libera o PID para uma próxima subida."""
    try:
        wpid, _ = os.waitpid(int(pid), os.WNOHANG)
        return wpid == int(pid)
    except (ChildProcessError, OSError):
        return False


def _splash_pid_valid(pid):
    if _recolher_splash_zumbi(pid):
        return False
    try:
        cmd = subprocess.run(["ps", "-p", str(int(pid)), "-o", "command="],
                             capture_output=True, text=True, timeout=3).stdout.strip()
        return bool(cmd and "server.server" in cmd and SPLASH_MODEL_SPEC in cmd and "--port 8000" in cmd)
    except Exception:
        return False


def _splash_pid():
    for path in (SPLASH_PID_FILE, Path.home() / "IA-Local" / "logs" / "splash.pid"):
        try:
            raw = json.loads(path.read_text()) if path.suffix == ".json" else {"pid": int(path.read_text().strip())}
            pid = int(raw.get("pid") or 0)
            if pid and _splash_pid_valid(pid):
                return pid
        except Exception:
            continue
    return None


def _splash_modelo_atual(models):
    """O modelo que já está ligado é o modelo que usamos (Victor,
    2026-12-11): reconhece o id que o Splash anuncia, seja o nome curto
    servido pelo app, seja o id completo servido pelos bots/OpenBot.
    Nunca exige um nome específico nem sobe uma segunda cópia."""
    models = [m for m in models if m]
    for preferido in (SPLASH_MODEL_SPEC, SPLASH_MODEL):
        if preferido in models:
            return preferido
    for m in models:
        if "qwen4" in m.lower():
            return m
    return models[0] if models else None


def _splash_status_calcular():
    info = {"ok": True, "ligado": False, "modelo_pronto": False,
            "gerenciado": False, "modelo": SPLASH_MODEL}
    try:
        with urllib.request.urlopen(SPLASH_URL + "/health", timeout=1.5) as r:
            info["ligado"] = r.status == 200
    except Exception:
        return info
    if not info["ligado"]:
        return info
    try:
        with urllib.request.urlopen(SPLASH_URL + "/v1/models", timeout=2.0) as r:
            payload = json.loads(r.read().decode("utf-8"))
        models = [str(x.get("id") or x.get("name") or "") for x in (payload.get("data") or payload.get("models") or [])]
        atual = _splash_modelo_atual(models)
        if atual:
            info["modelo"] = atual
            info["modelo_pronto"] = True
    except Exception:
        pass
    info["gerenciado"] = bool(_splash_pid())
    return info


def splash_status(forcar=False):
    """Status do Splash com cache curto. Cada chamada sem cache faz
    /health + /v1/models + um `ps` só para confirmar o PID; num pedido de
    sugestão isso rodava duas/três vezes. 0,5 s evita a repetição sem
    esconder uma subida/queda real por mais que um piscar."""
    if not forcar:
        with _SPLASH_STATUS_LOCK:
            dados = _SPLASH_STATUS_CACHE.get("dados")
            if dados is not None and time.time() - _SPLASH_STATUS_CACHE["em"] < _SPLASH_STATUS_TTL:
                return dict(dados)
    info = _splash_status_calcular()
    with _SPLASH_STATUS_LOCK:
        _SPLASH_STATUS_CACHE["em"] = time.time()
        _SPLASH_STATUS_CACHE["dados"] = dict(info)
    return info


def _invalidar_status_splash():
    with _SPLASH_STATUS_LOCK:
        _SPLASH_STATUS_CACHE["em"] = 0.0
        _SPLASH_STATUS_CACHE["dados"] = None


def _splash_processo_vivo():
    """PID do splash-managed.json ainda vivo? Evita duas subidas ao mesmo
    tempo: dois agentes pedindo juntos viravam dois `splash serve`, um
    morria com 'already serving' e sobrescrevia o arquivo de PID."""
    try:
        pid = int(json.loads(SPLASH_PID_FILE.read_text()).get("pid") or 0)
        if pid:
            if _recolher_splash_zumbi(pid):
                return None
            os.kill(pid, 0)
            return pid
    except Exception:
        pass
    return None


def iniciar_splash():
    _SPLASH_ULTIMO_USO["em"] = time.time()
    with _SPLASH_LOCK:
        atual = splash_status(forcar=True)
        if atual["ligado"]:
            return {**atual, "iniciado_agora": False, "mensagem": "O Splash já estava ligado."}
        if _splash_processo_vivo():
            return {"ok": True, "ligado": True, "modelo_pronto": False,
                    "gerenciado": True, "modelo": SPLASH_MODEL,
                    "iniciado_agora": False,
                    "mensagem": "O Splash já está subindo; aguardando o modelo."}
        logs = Path.home() / "IA-Local" / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        comando = [SPLASH_BIN, "serve", "--model", SPLASH_MODEL_SPEC,
                   "--max-memory", "32G", "--max-context", "64K", "--state-format", "bf16",
                   "--idle-release", f"{SPLASH_OCIOSO_S // 60}m",
                   "--persistent-cache",
                   "--allowed-origin", "http://127.0.0.1:8765",
                   "--allowed-origin", "http://localhost:8765",
                   "--served-model-name", SPLASH_MODEL]
        try:
            with (logs / "splash.log").open("ab") as log:
                proc = subprocess.Popen(comando, cwd=str(Path.home()), stdin=subprocess.DEVNULL,
                                        stdout=log, stderr=subprocess.STDOUT,
                                        start_new_session=True, close_fds=True)
            SPLASH_PID_FILE.parent.mkdir(parents=True, exist_ok=True)
            SPLASH_PID_FILE.write_text(json.dumps({"pid": proc.pid, "pgid": proc.pid,
                                                    "started": datetime.now().isoformat(timespec="seconds")}))
            (logs / "splash.pid").write_text(str(proc.pid))
            _invalidar_status_splash()
            return {"ok": True, "ligado": True, "modelo_pronto": False,
                    "gerenciado": True, "modelo": SPLASH_MODEL, "iniciado_agora": True,
                    "mensagem": "Splash iniciado; aguardando carregar o modelo."}
        except Exception as e:
            return {"ok": False, "ligado": False, "erro": str(e)}


def parar_splash():
    with _SPLASH_LOCK:
        pid = _splash_pid()
        if not pid:
            info = splash_status()
            if info["ligado"]:
                return {**info, "ok": False,
                        "erro": "O Splash está ativo, mas não consigo confirmar que foi iniciado pelo app. Não vou encerrar um processo desconhecido."}
            return {**info, "mensagem": "O Splash já estava desligado."}
        try:
            pgid = os.getpgid(pid)
            if pgid != pid:
                raise RuntimeError("grupo de processo inesperado; parada cancelada por segurança")
            if not _recolher_splash_zumbi(pid):
                try:
                    os.killpg(pgid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
            fim = time.time() + 20
            vivo = True
            while time.time() < fim:
                if _recolher_splash_zumbi(pid):
                    vivo = False
                    break
                try:
                    os.kill(pid, 0)
                except ProcessLookupError:
                    vivo = False
                    break
                time.sleep(0.25)
            if vivo:
                try:
                    os.killpg(pgid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            for path in (SPLASH_PID_FILE, Path.home() / "IA-Local" / "logs" / "splash.pid"):
                try:
                    if path.suffix == ".json":
                        path.unlink(missing_ok=True)
                    elif path.read_text().strip() == str(pid):
                        path.unlink(missing_ok=True)
                except Exception:
                    pass
            _invalidar_status_splash()
            return {"ok": True, "ligado": False, "modelo_pronto": False,
                    "gerenciado": False, "modelo": SPLASH_MODEL, "mensagem": "Splash desligado; memória do modelo liberada."}
        except Exception as e:
            return {"ok": False, "ligado": True, "erro": str(e)}



def _splash_sem_memoria():
    """Última subida morreu por memória? Lê o fim do splash.log."""
    try:
        log = Path.home() / "IA-Local" / "logs" / "splash.log"
        if time.time() - log.stat().st_mtime > 600:
            return False
        with log.open("rb") as f:
            f.seek(max(0, log.stat().st_size - 20000))
            fim_log = f.read().decode("utf-8", "ignore")
        return "not enough free memory" in fim_log
    except Exception:
        return False


def garantir_splash_pronto(timeout_s=300):
    """Liga o Splash sob demanda e espera o modelo ficar pronto.

    É o coração da integração OpenBot: agente nenhum precisa do Splash
    aberto na mão, e rotina nenhuma falha porque ele estava desligado.
    Devolve o status pronto; levanta RuntimeError em português simples
    se não subir."""
    _SPLASH_ULTIMO_USO["em"] = time.time()
    info = splash_status()
    if info.get("modelo_pronto"):
        return info
    # Victor, 14/12/2026: Splash morreu na subida por memória cheia
    # (Draw Things aberto) e a ponte esperou 5 min sem tentar de novo.
    # Agora: processo morreu, tenta subir de novo (até 3x, a memória pode
    # liberar no meio); morreu por memória nas tentativas, erro claro e
    # rápido, sem segurar o agente por 5 minutos.
    tentativas = 0
    ultima_subida = 0.0
    fim = time.time() + timeout_s
    while time.time() < fim:
        info = splash_status()
        if info.get("modelo_pronto"):
            _SPLASH_ULTIMO_USO["em"] = time.time()
            return info
        subindo = bool(info.get("ligado")) or bool(_splash_processo_vivo())
        if not subindo and time.time() - ultima_subida > 10:
            if tentativas >= 3:
                break
            tentativas += 1
            ultima_subida = time.time()
            r = iniciar_splash()
            if not r.get("ok"):
                raise RuntimeError("Não consegui ligar o Splash neste Mac: "
                                   + str(r.get("erro") or "erro desconhecido")
                                   + ". Confira o app Texto no Traço e tente de novo.")
        time.sleep(0.5)  # cold start do Qwen leva ~6 s; não perder 1–2 s no polling
    if _splash_sem_memoria():
        raise RuntimeError("O Splash não subiu: memória do Mac cheia "
                           "(outro motor pesado aberto, como o Draw Things). "
                           "Feche o motor de foto ou use o Desligar tudo na "
                           "barra de menus e peça de novo.")
    raise RuntimeError("O Splash ligou, mas o modelo não ficou pronto a tempo. "
                       "Tente de novo em instantes; se repetir, desligue pelo "
                       "Desligar tudo na barra de menus e peça outra vez.")


def _splash_stats_registrar(duracao_s, bytes_pedido, stream, ok, erro=None):
    with _SPLASH_ATIVOS_LOCK:
        _SPLASH_STATS.append({
            "em": datetime.now().isoformat(timespec="seconds"),
            "duracao_s": round(duracao_s, 2),
            "pedido_kb": round(bytes_pedido / 1024),
            "stream": bool(stream), "ok": bool(ok),
            "erro": (str(erro)[:200] if erro else None)})
        del _SPLASH_STATS[:-20]


def _memoria_padrao():
    return {
        "config": {"ligado": True, "horarios": ["09:10", "15:00"]},
        "ultimo_tipo": None,
        "pautas_propostas": [],
        "aprovados": [],
        "rejeitados": [],
        "preferencias": [],
        "fila": [],
    }


def carregar_memoria(path=None):
    path = Path(path) if path else MEMORY_FILE
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        base = _memoria_padrao()
        base.update({k: v for k, v in data.items() if k in base})
        base["config"] = {**_memoria_padrao()["config"], **(data.get("config") or {})}
        return base
    except Exception:
        return _memoria_padrao()


def salvar_memoria(mem, path=None):
    path = Path(path) if path else MEMORY_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(mem, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)
    return mem


def proximo_tipo(mem):
    ultimo = mem.get("ultimo_tipo")
    if ultimo in TIPOS:
        return TIPOS[(TIPOS.index(ultimo) + 1) % len(TIPOS)]
    return "carrossel"


def _ja_visto(mem, titulo):
    t = re.sub(r"\W+", " ", (titulo or "").lower()).strip()
    vistos = []
    for chave in ("pautas_propostas", "aprovados", "rejeitados", "fila"):
        for item in mem.get(chave) or []:
            vistos.append(re.sub(r"\W+", " ", str(item.get("titulo") or item.get("manchete") or "").lower()).strip())
    return any(t and (t in v or v in t) for v in vistos if v)


def buscar_estudos_recentes():
    q = ('TITLE_ABS:("GLP-1" OR tirzepatide OR semaglutide OR retatrutide) '
         'AND (FIRST_PDATE:[2025-01-01 TO 2026-12-31])')
    url = ("https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=" +
           urllib.parse.quote(q) +
           "&format=json&pageSize=8&resultType=core&sort=FIRST_PDATE_D%20desc")
    _, _, data = fetch(url, timeout=15, accept="application/json", ua=UA_NAVEGADOR)
    payload = json.loads(data.decode("utf-8", "ignore"))
    out = []
    for r in (payload.get("resultList") or {}).get("result") or []:
        out.append({
            "titulo": r.get("title") or "",
            "autores": r.get("authorString") or "",
            "revista": ((r.get("journalInfo") or {}).get("journal") or {}).get("title") or "",
            "ano": r.get("pubYear") or "",
            "doi": r.get("doi") or "",
            "resumo": clean_text(r.get("abstractText") or "")[:900],
        })
    return [e for e in out if e["titulo"]]




def _chamar_splash(mensagens, timeout, reasoning=None, max_tokens=4096,
                   thinking_budget=None):
    _SPLASH_ULTIMO_USO["em"] = time.time()
    # Usa O MESMO modelo que já está ligado no Splash, com o id que ele
    # anuncia. Desligado de verdade continua erro honesto, sem religar.
    estado = splash_status()
    if not estado.get("modelo_pronto"):
        raise RuntimeError("O modelo local está desligado no Splash.")
    corpo = {
        "model": estado["modelo"], "messages": mensagens, "stream": False,
        "temperature": 0.35, "max_tokens": int(max_tokens or 4096),
    }
    if reasoning:
        corpo["reasoning_effort"] = reasoning
    if thinking_budget is not None:
        corpo["thinking_token_budget"] = int(thinking_budget)
    body = json.dumps(corpo).encode("utf-8")
    req = urllib.request.Request(
        SPLASH_URL + "/v1/chat/completions", data=body,
        headers={"Content-Type": "application/json", "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8", "ignore"))
    choices = payload.get("choices") or []
    if not choices:
        return ""
    return ((choices[0].get("message") or {}).get("content") or "").strip()


def _chamar_ollama(mensagens, timeout):
    body = json.dumps({
        "model": MODEL, "messages": mensagens, "stream": False,
        "options": {"temperature": 0.35, "num_ctx": 16384},
    }).encode("utf-8")
    req = urllib.request.Request(
        OLLAMA_URL + "/api/chat", data=body,
        headers={"Content-Type": "application/json", "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8", "ignore"))
    return ((payload.get("message") or {}).get("content") or "").strip()


def chamar_modelo(mensagens, timeout=240, reasoning=None, max_tokens=4096,
                  thinking_budget=None):
    # Texto entra na fila dos motores: se imagem/vídeo está produzindo,
    # espera terminar em vez de brigar pela memória. O Splash recarrega
    # os pesos sob demanda depois de um descarregamento.
    with motor_pesado("texto"):
        texto = _chamar_splash(mensagens, timeout, reasoning=reasoning,
                               max_tokens=max_tokens,
                               thinking_budget=thinking_budget)
        if not texto:
            raise RuntimeError("O Splash respondeu vazio; confira o modelo local.")
        return texto


def _extrair_json(texto):
    m = re.search(r"```(?:spec-json|json)?\s*(\{.*?\})\s*```", texto or "", re.S)
    bruto = m.group(1) if m else (texto or "")
    inicio, fim = bruto.find("{"), bruto.rfind("}")
    if inicio < 0 or fim <= inicio:
        return None
    try:
        return json.loads(bruto[inicio:fim + 1])
    except Exception:
        return None


MARCAS = {
    "viviomed": {"tema": "viviomed", "handle": "@vivio.med", "swatch": "lima", "theme": "viviomed"},
    "webdiet": {"tema": None, "handle": "@webdiet.com.br", "swatch": "grafite", "theme": "webdiet"},
    "rabisco": {"tema": None, "handle": "@vicmartellacci", "swatch": "claro", "theme": "nanquim"},
}


def _link_do_post(tipo, spec, marca="viviomed"):
    import base64
    m = MARCAS.get(marca) or MARCAS["viviomed"]
    spec = dict(spec or {})
    spec.pop("tipo", None)
    if m["tema"]:
        spec["tema"] = m["tema"]
    else:
        spec.pop("tema", None)
    spec["handle"] = m["handle"]
    spec["swatch"] = m["swatch"]
    enc = base64.urlsafe_b64encode(
        json.dumps(spec, ensure_ascii=False).encode("utf-8")).decode().rstrip("=")
    if tipo == "texto" or (marca == "rabisco" and tipo in SPEC_TIPO):
        params = {"text": spec.get("text", ""), "theme": m["theme"],
                  "format": spec.get("format", "story" if tipo in SPEC_TIPO else "post")}
        if marca != "rabisco":
            params["handle"] = m["handle"]
        return f"./#texto?{urllib.parse.urlencode(params)}"
    if tipo in SPEC_TIPO:
        spec["formato"] = "story"
        enc = base64.urlsafe_b64encode(
            json.dumps(spec, ensure_ascii=False).encode("utf-8")).decode().rstrip("=")
        return f"./#cartao?spec={enc}"
    return f"./#{tipo}?spec={enc}"


def montar_proposta(mem, estudos, web, chamar_modelo_fn=None):
    """Escolhe a pauta mais forte e gera a proposta completa.
    Com modelo: ele escreve. Sem modelo: proposta determinística a
    partir do estudo, marcada como tal, para a fila nunca ficar muda."""
    tipo = proximo_tipo(mem)
    candidatos = [e for e in estudos if not _ja_visto(mem, e["titulo"])] or estudos
    if not candidatos:
        raise RuntimeError("Nenhum estudo recente encontrado para propor pauta agora.")
    estudo = candidatos[0]
    prefs = "; ".join(mem.get("preferencias") or []) or "nenhuma registrada"
    rejeitados = "; ".join(
        f"{r.get('titulo', '')} ({r.get('motivo', 'sem motivo')})"
        for r in (mem.get("rejeitados") or [])[-5:]) or "nenhum"
    contexto = "\n".join(
        f"{i+1}. {e['titulo']} — {e['revista']} {e['ano']} doi:{e['doi']}\n   {e['resumo']}"
        for i, e in enumerate(candidatos[:5]))
    web_txt = "\n".join(
        f"- {r['titulo']} ({r['url']}): {r['trecho']}" for r in (web or {}).get("resultados", [])[:4])
    ctx_local = conhecimento.contexto("pauta " + " ".join(e.get("titulo","") for e in estudos[:3]), "viviomed") if conhecimento else ""
    prompt = [
        {"role": "system", "content": (
            "Você é o Ême, agente local da VivioMed. Tema VivioMed sempre, produzido local neste app. WebDiet é outro tema, só quando ele pedir. Regra sem MCP: nunca peça reconectar WebDiet/MCP/convite para produzir peça, foto, reel ou acompanhar produção; estudo é Europe PMC/PubMed direto, foto é motor local, link é do app local. Manchete nunca "
            "promete mais que o estudo, sem clickbait, número só com fonte do contexto, "
            "nada de rótulo clínico em pessoas. Responda SÓ com um JSON válido, sem markdown, "
            "neste formato: {\"manchete\":\"...\",\"numero\":\"...\",\"fonte\":\"revista ano doi\","
            "\"legenda\":\"...\",\"cena_foto\":\"english editorial scene, object close up\",\"spec\":{\"tipo\":\"" + tipo + "\",\"tema\":\"viviomed\","
            "\"handle\":\"@vivio.med\",\"layout\":\"cartao\",\"swatch\":\"lima\",\"formato\":\"post\","
            "\"capa\":{\"tag\":\"Estudo · Revista Ano\",\"headline\":\"...\",\"sub\":\"...\"},\"legenda\":\"...\"}} "
            "Se o tipo for carrossel, inclua slides (uma foto distinta por tela é buscada pelo Ême); "
            "se reels ou story, spec de cartão com formato story e slides curtos de leitura; "
            "se texto, spec com text/theme/format. A foto é escolhida e injetada pelo Ême, "
            "você só descreve a cena editorial em cena_foto, em inglês, objeto em close, sem gente sorrindo.")},
        {"role": "user", "content": (
            f"Tipo desta rodada (intercalação): {tipo}. Preferências do Victor: {prefs}. "
            f"Rejeitados recentes, evite repetir: {rejeitados}.\n\nESTUDOS:\n{contexto}\n\nWEB:\n{web_txt}\n\n"
            "Escolha a pauta mais forte e monte a proposta completa.")},
    ]
    proposta = None
    if chamar_modelo_fn is not None:
        if ctx_local:
            prompt.append({"role": "system", "content": ctx_local})
        proposta = _extrair_json(chamar_modelo_fn(prompt))
    if not proposta or not proposta.get("manchete"):
        proposta = {
            "manchete": estudo["titulo"][:110],
            "numero": "",
            "fonte": f"{estudo['revista']} {estudo['ano']} doi:{estudo['doi']}".strip(),
            "legenda": f"{estudo['titulo']}\n\nFonte: {estudo['revista']} {estudo['ano']}. {estudo['doi']}",
            "spec": {"tipo": tipo, "tema": "viviomed", "handle": "@vivio.med",
                     "layout": "cartao", "swatch": "lima", "formato": "post",
                     "capa": {"tag": f"Estudo · {estudo['revista']} {estudo['ano']}",
                              "headline": estudo["titulo"][:110], "sub": estudo["autores"][:90]},
                     "legenda": estudo["titulo"]},
            "sem_modelo": True,
        }
    spec = proposta.get("spec") or {}
    spec["tipo"] = tipo
    if proposta.get("legenda") and not spec.get("legenda"):
        spec["legenda"] = proposta["legenda"]
    return {
        "id": uuid.uuid4().hex[:12],
        "criado_em": datetime.now().isoformat(timespec="seconds"),
        "status": "aguardando",
        "tipo": tipo,
        "titulo": estudo["titulo"],
        "manchete": proposta.get("manchete") or estudo["titulo"],
        "numero": proposta.get("numero") or "",
        "fonte": proposta.get("fonte") or f"{estudo['revista']} {estudo['ano']} doi:{estudo['doi']}",
        "legenda": proposta.get("legenda") or spec.get("legenda") or "",
        "spec": spec,
        "cena_foto": proposta.get("cena_foto") or "",
        "link": _link_do_post(tipo, spec),
        "sem_modelo": bool(proposta.get("sem_modelo")),
    }


def _notificar(titulo, texto):
    try:
        subprocess.run(
            ["osascript", "-e",
             f'display notification "{texto}" with title "{titulo}"'],
            timeout=5, capture_output=True)
    except Exception:
        pass


def anexar_midia(proposta, fotos_fn=None, reels_fn=None, gerar_fn=None):
    """Entrega completa: foto escolhida injetada no spec, alternativas,
    fotos distintas por tela e, se o formato for Reels, o vídeo pronto.
    Falha de mídia vira aviso honesto na proposta, nunca trava a pauta."""
    proposta = dict(proposta)
    tipo = proposta.get("tipo")
    if midia is None:
        proposta["midia"] = {"aviso": "midia_local.py não está ao lado do agente; proposta só com texto."}
        return proposta
    if tipo == "texto":
        proposta["midia"] = {"aviso": "Texto no traço vive da frase e do traço; sem foto de banco."}
        return proposta
    cena = midia.cena_editorial(
        (proposta.get("manchete") or "") + " " + (proposta.get("titulo") or ""),
        proposta.get("cena_foto") or "")
    midia_info = {"cena": cena}
    try:
        # Foto distinta por tela, nunca repetida: gera no Draw Things e só
        # cai pra banco (distinto) se a geração falhar. fotos_fn injetado
        # (teste) vira a fonte de banco do fallback.
        formato = "reels" if tipo in ("reels", "story") else "post"
        if fotos_fn is not None and gerar_fn is None:
            # Fonte de banco injetada (teste/chamada controlada): não chama
            # o Draw Things de verdade, o fallback distinto resolve.
            def gerar_fn(cena_, seed_):
                raise RuntimeError("geração local desligada nesta chamada")
        resultado = _magica(proposta.get("spec") or {}, cena, formato,
                            gerar_fn=gerar_fn, fotos_fn=fotos_fn)
        proposta["spec"] = resultado["spec"]
        proposta["link"] = _link_do_post(tipo, proposta["spec"])
        imagens = resultado["imagens"]
        capa_img = imagens[0] if imagens else {}
        midia_info.update({
            "foto": {"titulo": "Foto da capa", "url": capa_img.get("url") or "",
                     "url_local": capa_img.get("url") or "",
                     "banco": "drawthings" if capa_img.get("origem") == "gerada_local" else capa_img.get("banco") or "",
                     "licenca": "local" if capa_img.get("origem") == "gerada_local" else capa_img.get("licenca") or "",
                     "nota": 100 if capa_img.get("origem") == "gerada_local" else capa_img.get("nota")},
            "imagens": imagens,
            # Alternativas da capa: candidatas do banco que não entraram em
            # tela nenhuma (trocar a capa nunca repete foto de outra tela).
            "alternativas": [a for im in imagens for a in (im.get("alternativas") or [])
                             if a.get("url") and a["url"] not in
                             {x["url"] for x in imagens if x.get("url")}],
            "fotos_telas": [im["url"] for im in imagens if im.get("url")],
        })
        if resultado.get("aviso"):
            midia_info["aviso_foto"] = resultado["aviso"]
    except Exception as e:
        midia_info["aviso_foto"] = f"Foto não entrou nesta rodada: {e}"
    if tipo == "reels":
        fotos = midia_info.get("fotos_telas") or []
        if fotos:
            try:
                video = (reels_fn or (lambda: midia.render_reels(
                    proposta.get("spec"), fotos,
                    manchete=proposta.get("manchete") or "",
                    numero=proposta.get("numero") or "",
                    fonte=proposta.get("fonte") or "")))()
                video = {**video, "url": "/midia/" + video["nome"]}
                midia_info["video"] = video
            except Exception as e:
                midia_info["aviso_video"] = f"Reels não renderizou nesta rodada: {e}"
        else:
            midia_info["aviso_video"] = "Sem foto, o Reels não renderiza. Gere a imagem local ou busque outra cena."
    proposta["midia"] = midia_info
    return proposta


def rodar_pauta_agora(memoria_path=None, estudos_fn=None, web_fn=None, modelo_fn=None, notificar=True, fotos_fn=None, reels_fn=None):
    """Uma rodada completa: busca, escolhe, propõe e enfileira."""
    with _mem_lock:
        if _agent_state["rodando"]:
            return {"ok": False, "erro": "O Ême já está rodando uma pauta."}
        _agent_state["rodando"] = True
    try:
        mem = carregar_memoria(memoria_path)
        estudos = (estudos_fn or buscar_estudos_recentes)()
        try:
            web = (web_fn or buscar_web)("GLP-1 obesidade endocrinologia estudo novo notícia")
        except Exception:
            web = {"resultados": []}
        fn = modelo_fn
        if fn is None:
            try:
                fn = lambda msgs: chamar_modelo(msgs)  # noqa: E731
                proposta = montar_proposta(mem, estudos, web, fn)
            except Exception:
                proposta = montar_proposta(mem, estudos, web, None)
        else:
            proposta = montar_proposta(mem, estudos, web, fn)
        proposta = anexar_midia(proposta, fotos_fn=fotos_fn, reels_fn=reels_fn)
        with _mem_lock:
            mem = carregar_memoria(memoria_path)
            mem["fila"] = [p for p in mem["fila"] if p.get("status") == "aguardando"] + [proposta]
            mem["pautas_propostas"] = (mem["pautas_propostas"] + [{
                "titulo": proposta["titulo"], "manchete": proposta["manchete"],
                "tipo": proposta["tipo"], "em": proposta["criado_em"]}])[-60:]
            salvar_memoria(mem, memoria_path)
            _agent_state["ultima_rodada"] = proposta["criado_em"]
            _agent_state["ultimo_erro"] = None
        if notificar:
            _notificar("Ême · pauta nova", proposta["manchete"][:120])
        return {"ok": True, "proposta": proposta}
    except Exception as e:
        _agent_state["ultimo_erro"] = str(e)
        return {"ok": False, "erro": str(e)}
    finally:
        _agent_state["rodando"] = False


def decidir_fila(item_id, decisao, motivo="", memoria_path=None):
    with _mem_lock:
        mem = carregar_memoria(memoria_path)
        item = next((p for p in mem["fila"] if p.get("id") == item_id), None)
        if not item:
            return {"ok": False, "erro": "Essa pauta não está mais na fila."}
        mem["fila"] = [p for p in mem["fila"] if p.get("id") != item_id]
        registro = {**item, "decidido_em": datetime.now().isoformat(timespec="seconds")}
        if decisao == "aprovar":
            mem["aprovados"] = (mem["aprovados"] + [registro])[-60:]
            mem["ultimo_tipo"] = item.get("tipo") or mem.get("ultimo_tipo")
        else:
            registro["motivo"] = str(motivo or "sem motivo")[:300]
            mem["rejeitados"] = (mem["rejeitados"] + [registro])[-60:]
            if motivo:
                mem["preferencias"] = (mem["preferencias"] + [f"Evitar: {motivo}"]) [-30:]
        salvar_memoria(mem, memoria_path)
        return {"ok": True, "item": registro, "link": item.get("link")}


def status_agente(memoria_path=None):
    mem = carregar_memoria(memoria_path)
    agora = datetime.now()
    horarios = sorted((mem.get("config") or {}).get("horarios") or [])
    proximas = [h for h in horarios if h > agora.strftime("%H:%M")]
    return {
        "ok": True,
        "versao": VERSAO_AJUDANTE,
        "endpoints": ENDPOINTS,
        "provedor": "splash",
        "modelo": SPLASH_MODEL,
        "splash_url": SPLASH_URL,
        "fallback": None,
        "ligado": bool((mem.get("config") or {}).get("ligado", True)),
        "rodando": _agent_state["rodando"],
        "horarios": horarios,
        "ultima_rodada": _agent_state["ultima_rodada"],
        "proxima_rodada": (proximas[0] if proximas else (horarios[0] + " (amanhã)" if horarios else None)),
        "ultimo_erro": _agent_state["ultimo_erro"],
        "ultimo_tipo": mem.get("ultimo_tipo"),
        "proximo_tipo": proximo_tipo(mem),
        "fila": [p for p in mem["fila"] if p.get("status") == "aguardando"],
        "memoria_em": str(Path(memoria_path) if memoria_path else MEMORY_FILE),
        "aviso": "A autonomia vale enquanto o ajudante local estiver rodando neste Mac.",
    }


# ---------------------------------------------------------------- métricas
SPLASH_LOG = Path(os.environ.get("SPLASH_LOG", str(Path.home() / "IA-Local" / "logs" / "splash.log")))
_METRICS = {"em": 0.0, "dados": None}
_METRICS_LOCK = threading.Lock()
_TOTAL_RAM = None
_CPU_SNAP = {"pct": None, "em": 0.0}


def _para_gb(valor, unidade):
    f = {"K": 1 / 1024 ** 2, "M": 1 / 1024, "G": 1.0, "T": 1024.0}.get(unidade, 1.0)
    return round(float(valor) * f, 2)


def _total_ram():
    global _TOTAL_RAM
    if _TOTAL_RAM is None:
        try:
            saida = subprocess.run(["/usr/sbin/sysctl", "-n", "hw.memsize"], capture_output=True, text=True, timeout=3).stdout
            _TOTAL_RAM = round(int(saida.strip()) / 1024 ** 3, 1)
        except Exception:
            try:
                _TOTAL_RAM = round(os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 1024 ** 3, 1)
            except Exception:
                _TOTAL_RAM = 0.0
    return _TOTAL_RAM


def _cpu_top():
    """CPU instantânea. -l 2: a primeira amostra é a média desde o boot."""
    saida = subprocess.run(["/usr/bin/top", "-l", "2", "-n", "0", "-s", "1"], capture_output=True, text=True, timeout=15).stdout
    amostras = re.findall(r"CPU usage:\s*([\d.]+)% user,\s*([\d.]+)% sys", saida)
    if amostras:
        usuario, sistema = amostras[-1]
        return round(float(usuario) + float(sistema), 1)
    return None


def _cpu_sob_demanda():
    """CPU só quando alguém pede métrica, com cache de 15s. Nada de top
    rodando a cada 2s o dia inteiro (pedido do Victor: nada pesado 24h)."""
    agora = time.time()
    if agora - _CPU_SNAP["em"] >= 15:
        try:
            pct = _cpu_top()
            if pct is not None:
                _CPU_SNAP.update({"pct": pct, "em": agora})
        except Exception:
            _CPU_SNAP["em"] = agora
    return _CPU_SNAP["pct"]


def _cpu_e_ram():
    """Devolve (cpu%, usada_gb, disponivel_gb). Disponível = livre + inativa + especulativa + purgável."""
    cpu = _cpu_sob_demanda()
    usada = disp = None
    try:
        vm = subprocess.run(["/usr/bin/vm_stat"], capture_output=True, text=True, timeout=3).stdout
        pagina = re.search(r"page size of (\d+) bytes", vm)
        def pg(nome):
            m = re.search(nome + r":\s+(\d+)", vm)
            return int(m.group(1)) if m else 0
        if pagina:
            tam = int(pagina.group(1))
            usada = round((pg("Pages active") + pg("Pages wired down") + pg("Pages occupied by compressor")) * tam / 1024 ** 3, 2)
            disp = round((pg("Pages free") + pg("Pages inactive") + pg("Pages speculative") + pg("Pages purgeable")) * tam / 1024 ** 3, 2)
    except Exception:
        pass
    return cpu, usada, disp


def _mw(valor):
    """O ioreg mostra inteiros sem sinal de 64 bits; valores negativos chegam como 2^64 - n."""
    v = int(valor)
    return v - 2 ** 64 if v >= 2 ** 63 else v


def _energia():
    """Consumo do Mac em watts: SystemLoad (carga total) vale na tomada e na bateria."""
    try:
        saida = subprocess.run(["/usr/sbin/ioreg", "-rn", "AppleSmartBattery"], capture_output=True, text=True, timeout=4).stdout
    except Exception:
        return {"w": None, "fonte": None, "bateria_pct": None}
    ext = re.search(r'"ExternalConnected"\s*=\s*(Yes|No)', saida)
    na_tomada = bool(ext and ext.group(1) == "Yes")
    w = None
    m = re.search(r'"SystemLoad"\s*=\s*(\d+)', saida)
    if m and int(m.group(1)) > 0:
        w = round(int(m.group(1)) / 1000, 1)
    if w is None:
        a = re.search(r'"Amperage"\s*=\s*(\d+)', saida)
        v = re.search(r'"Voltage"\s*=\s*(\d+)', saida)
        if a and v and not na_tomada:
            w = round(abs(_mw(a.group(1))) * int(v.group(1)) / 1e6, 1) or None
    pct = None
    try:
        p = subprocess.run(["/usr/bin/pmset", "-g", "batt"], capture_output=True, text=True, timeout=3).stdout
        mp = re.search(r"(\d{1,3})%", p)
        if mp:
            pct = int(mp.group(1))
    except Exception:
        pass
    return {"w": w, "fonte": "tomada" if na_tomada else "bateria", "bateria_pct": pct}


def _tok_s_splash():
    """Lê o fim do log do Splash: última geração e se há uma em curso."""
    vazio = {"tok_s": None, "ttft_s": None, "saida": None, "entrada": None,
             "gerando": False, "ha_s": None}
    if not SPLASH_LOG.is_file():
        return vazio
    try:
        with open(SPLASH_LOG, "rb") as f:
            f.seek(0, os.SEEK_END)
            tamanho = f.tell()
            f.seek(max(0, tamanho - 65536))
            texto = f.read().decode("utf-8", "replace")
    except Exception:
        return vazio
    ultimo_inicio = None
    ultimo_fim = None
    dados = dict(vazio)
    for linha in texto.splitlines():
        mi = re.search(r"Started · request (\d+)", linha)
        if mi:
            ultimo_inicio = int(mi.group(1))
        md = re.search(r"Done · request (\d+) · input ([\d,]+).*?output ([\d,]+).*?TTFT ([\d.]+)s · ([\d.,]+) tok/s", linha)
        if md:
            ultimo_fim = int(md.group(1))
            dados.update({
                "tok_s": float(md.group(5).replace(",", ".")),
                "ttft_s": float(md.group(4)),
                "saida": int(md.group(3).replace(",", "")),
                "entrada": int(md.group(2).replace(",", "")),
                "gerando": False,
            })
    if ultimo_inicio is not None and (ultimo_fim is None or ultimo_inicio > ultimo_fim):
        dados["gerando"] = True
    try:
        dados["ha_s"] = int(time.time() - SPLASH_LOG.stat().st_mtime)
    except Exception:
        pass
    return dados


def _splash_no_ar():
    try:
        with urllib.request.urlopen(SPLASH_URL + "/health", timeout=1.0) as r:
            return r.status == 200
    except Exception:
        return False



_MOTOR_ESTADO_LOCK = threading.Lock()

# ------------------------------------------------- orquestração de motores
# Victor (2026-12-11): enquanto produz imagem, não faz sentido o motor de
# texto segurar a memória. Um motor pesado por vez nos 48 GB: imagem
# (Draw Things) descarrega o Qwen, vídeo (LTX/ComfyUI) descarrega Qwen e
# fecha o Draw Things, texto espera a fila e o Splash recarrega sob demanda.
# O descarregamento usa POST /v1/memory/release do próprio Splash: libera
# pesos e cache sem encerrar o servidor, valha ele ter sido ligado pelo app
# ou pelos bots. Nada de matar processo desconhecido.
_MOTOR_LOCK = threading.Lock()
_MOTOR_ESTADO = {"ativo": None, "fila": 0, "desde": None, "ultimo": None}
_MOTOR_ARQUIVO = Path(__file__).resolve().parent / "motores-atual.json"


def _motor_estado_gravar():
    try:
        tmp = _MOTOR_ARQUIVO.with_suffix(".tmp")
        tmp.write_text(json.dumps(_MOTOR_ESTADO, ensure_ascii=False, indent=2),
                       encoding="utf-8")
        tmp.replace(_MOTOR_ARQUIVO)
    except Exception:
        pass


def _memoria_snapshot():
    try:
        _, usada, disp = _cpu_e_ram()
    except Exception:
        usada = disp = None
    grupos = {}
    try:
        for g in consumo_processos().get("grupos") or []:
            grupos[g["nome"]] = {"processos": g["processos"],
                                 "memoria_mb": g["memoria_mb"],
                                 "cpu_pct": g["cpu_pct"]}
    except Exception:
        pass
    return {"ram_usada_gb": usada, "ram_disponivel_gb": disp,
            "ram_total_gb": _total_ram(), "grupos": grupos,
            "em": datetime.now().isoformat(timespec="seconds")}


def descarregar_qwen(progresso=None):
    """Libera os pesos do Qwen sem encerrar o Splash. Devolve o ciclo
    medido: memória antes/depois e como foi liberado."""
    def avisar(m):
        if progresso:
            progresso({"etapa": "motor", "mensagem": m})
    antes = _memoria_snapshot()
    info = splash_status()
    if not info.get("ligado"):
        return {"ok": True, "liberado": False, "antes": antes,
                "depois": antes, "mensagem": "Qwen já estava desligado."}
    # Geração de texto em curso termina primeiro: descarregar no meio
    # quebraria a resposta do agente. Espera no máximo 2 min.
    fim_espera = time.time() + 120
    while time.time() < fim_espera:
        with _SPLASH_ATIVOS_LOCK:
            if _SPLASH_ATIVOS["geracoes"] <= 0:
                break
        time.sleep(1)
    avisar("Descarregando o Qwen pra liberar memória pro motor pesado…")
    erro = None
    try:
        req = urllib.request.Request(
            SPLASH_URL + "/v1/memory/release", data=b"{}",
            headers={"Content-Type": "application/json", "User-Agent": UA},
            method="POST")
        with urllib.request.urlopen(req, timeout=60) as r:
            corpo = r.read().decode("utf-8", "ignore")[:500]
        metodo = "POST /v1/memory/release"
    except Exception as e:
        erro = str(e)
        corpo = ""
        metodo = None
    if metodo is None and info.get("gerenciado"):
        r = parar_splash()
        if r.get("ok"):
            metodo = "parar Splash gerenciado pelo app"
    # O POST /v1/memory/release só responde depois que o Splash liberou os
    # pesos; 2 s fixos aqui atrasavam toda produção de imagem sem motivo.
    time.sleep(0.2)
    depois = _memoria_snapshot()
    liberado = metodo is not None
    if liberado:
        avisar("Qwen descarregado, memória liberada. Ele recarrega sozinho "
               "no próximo pedido de texto.")
    else:
        avisar("Não consegui descarregar o Qwen (" + str(erro) +
               "). Sigo mesmo assim, pode ficar mais lento.")
    return {"ok": liberado, "liberado": liberado, "metodo": metodo,
            "erro": erro, "resposta": corpo, "antes": antes, "depois": depois}


@contextlib.contextmanager
def motor_pesado(tipo, progresso=None):
    """Fila única dos motores pesados. Quem chega espera, com aviso."""
    with _MOTOR_ESTADO_LOCK:
        _MOTOR_ESTADO["fila"] += 1
        esperando = _MOTOR_ESTADO["ativo"]
        _motor_estado_gravar()
    if esperando and progresso:
        progresso({"etapa": "motor",
                   "mensagem": "Na fila: o motor de " + str(esperando) +
                               " está usando a memória. Espero ele terminar."})
    _MOTOR_LOCK.acquire()
    try:
        with _MOTOR_ESTADO_LOCK:
            _MOTOR_ESTADO["fila"] = max(0, _MOTOR_ESTADO["fila"] - 1)
            _MOTOR_ESTADO["ativo"] = tipo
            _MOTOR_ESTADO["desde"] = datetime.now().isoformat(timespec="seconds")
            _motor_estado_gravar()
        ciclo = {"tipo": tipo, "antes": _memoria_snapshot(), "liberacoes": []}
        if tipo in ("imagem", "video"):
            ciclo["liberacoes"].append({"qwen": descarregar_qwen(progresso)})
        if tipo == "video" and midia is not None:
            try:
                fechou = midia.fechar_drawthings()
            except Exception:
                fechou = False
            ciclo["liberacoes"].append({"drawthings_fechado": bool(fechou)})
            if progresso and fechou:
                progresso({"etapa": "motor",
                           "mensagem": "Draw Things fechado pra liberar memória pro vídeo."})
        ciclo["apos_liberar"] = _memoria_snapshot()
        _MOTOR_ESTADO["ciclo"] = ciclo
        _motor_estado_gravar()
        yield ciclo
    finally:
        with _MOTOR_ESTADO_LOCK:
            _MOTOR_ESTADO["ultimo"] = {"tipo": tipo,
                                       "terminou": datetime.now().isoformat(timespec="seconds"),
                                       "memoria": _memoria_snapshot()}
            _MOTOR_ESTADO["ativo"] = None
            _MOTOR_ESTADO["desde"] = None
            _motor_estado_gravar()
        _MOTOR_LOCK.release()


# ------------------------------------------------- auditoria/desligar real
# Victor (2026-12-13 noite): "garanta que as funcoes de desligar servicos
# de IA realmente funcionem. Sinto que isso está sempre ligado e na
# realidade nao está". Auditoria mostra processo, pai, tempo de vida,
# CPU e memória; desligar verifica processo morto e memória devolvida.
def _etime_segundos(texto):
    try:
        dias = 0
        if "-" in texto:
            d, texto = texto.split("-", 1)
            dias = int(d)
        partes = [int(p) for p in texto.split(":")]
        while len(partes) < 3:
            partes.insert(0, 0)
        return dias * 86400 + partes[0] * 3600 + partes[1] * 60 + partes[2]
    except Exception:
        return None


def _ps_detalhe():
    marcas = ("ffmpeg", "ollama", "splash", "server.server",
              "Draw Things", "comfyui", "ComfyUI", "ltx", "LTX",
              "ConsumoBarra", "agente-local.py", "watcher.py")
    saida = []
    try:
        bruto = subprocess.run(
            ["/bin/ps", "-axo", "pid=,ppid=,etime=,%cpu=,rss=,stat=,command="],
            capture_output=True, text=True, timeout=10).stdout
    except Exception as e:
        return [{"erro": str(e)}]
    for linha in bruto.splitlines():
        partes = linha.strip().split(None, 6)
        if len(partes) < 7:
            continue
        pid, ppid, etime, cpu, rss, stat, cmd = partes
        if "ps -axo" in cmd or not any(m in cmd for m in marcas):
            continue
        saida.append({"pid": int(pid), "ppid": int(ppid), "etime": etime,
                      "etime_s": _etime_segundos(etime),
                      "cpu_pct": float(cpu), "memoria_mb": int(rss) // 1024,
                      "stat": stat, "comando": cmd[:300]})
    return saida


def _porta_aberta(porta):
    import socket as _socket
    try:
        with _socket.create_connection(("127.0.0.1", porta), timeout=1):
            return True
    except Exception:
        return False


def _http_json(url, dados=None, timeout=5):
    try:
        req = urllib.request.Request(
            url, data=(json.dumps(dados).encode() if dados is not None else None),
            headers={"Content-Type": "application/json", "User-Agent": UA},
            method="POST" if dados is not None else "GET")
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8", "ignore") or "{}")
    except Exception as e:
        return None, {"erro": str(e)}


def auditoria_motores():
    codigo_ps, ollama_ps = _http_json("http://127.0.0.1:11434/api/ps")
    codigo_h, splash_h = _http_json("http://127.0.0.1:8000/health", timeout=2)
    return {"ok": True, "em": datetime.now().isoformat(timespec="seconds"),
            "memoria": _memoria_snapshot(), "processos": _ps_detalhe(),
            "portas": {str(p): _porta_aberta(p) for p in (8000, 7860, 8188, 11434, 8765)},
            "ollama_modelos_carregados": (ollama_ps.get("models")
                                          if codigo_ps == 200 else ollama_ps),
            "splash_health": splash_h if codigo_h == 200 else None,
            "splash": splash_status(), "estado_motor": dict(_MOTOR_ESTADO)}


def _matar_pids(pids, espera=8):
    vivos = []
    for pid in pids:
        try:
            os.kill(pid, signal.SIGTERM)
        except Exception:
            pass
    fim = time.time() + espera
    while time.time() < fim:
        vivos = [p for p in pids if _pid_vivo(p)]
        if not vivos:
            return []
        time.sleep(0.5)
    for pid in vivos:
        try:
            os.kill(pid, signal.SIGKILL)
        except Exception:
            pass
    time.sleep(1)
    return [p for p in pids if _pid_vivo(p)]


def _pid_vivo(pid):
    try:
        os.kill(pid, 0)
        return True
    except Exception:
        return False


def desligar_real(quais):
    antes = _memoria_snapshot()
    linhas = []
    detalhe = _ps_detalhe()
    if "qwen" in quais:
        r = descarregar_qwen()
        parada = parar_splash()
        linhas.append("Splash servidor: " + (parada.get("mensagem") or
                      ("parado" if parada.get("ok") else str(parada.get("erro")))))
        linhas.append("Splash/Qwen: " + (r.get("mensagem") or
                      ("descarregado via " + str(r.get("metodo"))) if r.get("liberado")
                      else "não descarregou: " + str(r.get("erro"))))
        codigo, ps = _http_json("http://127.0.0.1:11434/api/ps")
        modelos = [m.get("name") for m in (ps.get("models") or [])] if codigo == 200 else []
        for nome in modelos:
            c, _ = _http_json("http://127.0.0.1:11434/api/generate",
                              {"model": nome, "keep_alive": 0}, timeout=30)
            linhas.append("Ollama: descarreguei " + str(nome) +
                          (" (ok)" if c and c < 300 else " (falhou)"))
        if not modelos:
            linhas.append("Ollama: nenhum modelo carregado")
        time.sleep(3)
        runners = [p["pid"] for p in _ps_detalhe()
                   if "ollama" in p["comando"] and p["memoria_mb"] > 1024]
        if runners:
            restam = _matar_pids(runners)
            linhas.append("Ollama runner pesado: " +
                          ("morto, memória devolvida" if not restam
                           else "ainda vivo " + str(restam)))
    if "drawthings" in quais:
        pids = [p["pid"] for p in detalhe if "Draw Things" in p["comando"]]
        if not pids:
            linhas.append("Draw Things: já estava desligado")
        else:
            subprocess.run(["/usr/bin/osascript", "-e",
                            'tell application "Draw Things" to quit'],
                           capture_output=True, timeout=15)
            fim = time.time() + 10
            while time.time() < fim and any(_pid_vivo(p) for p in pids):
                time.sleep(0.5)
            restam = [p for p in pids if _pid_vivo(p)]
            if restam:
                restam = _matar_pids(restam, espera=5)
            linhas.append("Draw Things: " + ("fechado, processo morto"
                          if not restam else "ainda encerrando " + str(restam)))
    if "comfy" in quais:
        pids = [p["pid"] for p in detalhe
                if ("comfyui" in p["comando"] or "ComfyUI" in p["comando"])
                and "main.py" in p["comando"]]
        if not pids:
            linhas.append("ComfyUI/LTX: já estava desligado")
        else:
            restam = _matar_pids(pids)
            linhas.append("ComfyUI/LTX: " + ("parado, processo morto"
                          if not restam else "ainda vivo " + str(restam)))
    time.sleep(2)
    depois = _memoria_snapshot()
    return {"ok": True, "linhas": linhas, "antes": antes, "depois": depois,
            "auditoria_depois": auditoria_motores()}


def matar_ffmpeg_preso(forcar=False):
    """ffmpeg de verdade é montagem curta. Preso = pai morto, ou vida
    longa com CPU alta e memória mínima (girando sem produzir), ou
    forcar=True vindo do Victor. Sem isso, não mata produção real."""
    antes = _memoria_snapshot()
    linhas = []
    for p in _ps_detalhe():
        cmd = p["comando"]
        binario = cmd.split(" ")[0].split("/")[-1]
        if binario != "ffmpeg":
            continue
        preso = forcar or p["ppid"] == 1 and (p["etime_s"] or 0) > 600 or \
            ((p["etime_s"] or 0) > 1800 and p["cpu_pct"] > 90
             and p["memoria_mb"] < 50)
        if preso:
            restam = _matar_pids([p["pid"]], espera=5)
            linhas.append("ffmpeg pid " + str(p["pid"]) + " etime " + p["etime"] +
                          " cpu " + str(p["cpu_pct"]) + "% mem " +
                          str(p["memoria_mb"]) + "MB ppid " + str(p["ppid"]) +
                          ": " + ("morto" if not restam else "ainda vivo"))
        else:
            linhas.append("ffmpeg pid " + str(p["pid"]) + " etime " + p["etime"] +
                          " cpu " + str(p["cpu_pct"]) + "% mem " +
                          str(p["memoria_mb"]) + "MB ppid " + str(p["ppid"]) +
                          ": parece produção real, não matei")
    if not linhas:
        linhas.append("nenhum ffmpeg rodando")
    return {"ok": True, "linhas": linhas, "antes": antes,
            "depois": _memoria_snapshot()}


def _vigia_comando_motores():
    """Agentes fora do app demandam pela orquestração escrevendo
    motores-comando.json {"acao":"liberar-texto"|"ciclo-teste"} ao lado
    do app; o resultado vai para motores-resultado.json."""
    comando = Path(__file__).resolve().parent / "motores-comando.json"
    resultado = Path(__file__).resolve().parent / "motores-resultado.json"
    visto = None
    while True:
        time.sleep(2)
        try:
            if not comando.is_file():
                continue
            marca = comando.stat().st_mtime
            if marca == visto:
                continue
            visto = marca
            dados = json.loads(comando.read_text(encoding="utf-8"))
            acao = str(dados.get("acao") or "")
            if acao == "liberar-texto":
                r = descarregar_qwen()
            elif acao == "ciclo-teste":
                r = ciclo_teste_motores()
            elif acao == "status":
                r = motores_status()
            elif acao == "sondar-temperatura":
                sonda = Path.home() / "Projetos/consumo-barra/sonda-temperatura.swift"
                proc = subprocess.run(["/usr/bin/swift", str(sonda)],
                                      capture_output=True, text=True, timeout=120)
                r = {"ok": proc.returncode == 0, "codigo": proc.returncode,
                     "saida": (proc.stdout or "")[-6000:],
                     "erro": (proc.stderr or "")[-2000:]}
            elif acao == "auditoria":
                r = auditoria_motores()
            elif acao == "desligar-tudo-real":
                r = desligar_real(["qwen", "drawthings", "comfy"])
            elif acao in ("desligar-qwen", "desligar-drawthings", "desligar-comfy"):
                r = desligar_real([acao.replace("desligar-", "")])
            elif acao == "matar-ffmpeg-preso":
                r = matar_ffmpeg_preso(forcar=bool(dados.get("forcar")))
            elif acao == "instalar-consumo-barra":
                script = Path.home() / "Projetos/consumo-barra/instalar.sh"
                proc = subprocess.run(["/bin/zsh", str(script)],
                                      capture_output=True, text=True, timeout=180)
                r = {"ok": proc.returncode == 0, "codigo": proc.returncode,
                     "saida": (proc.stdout or "")[-2000:],
                     "erro": (proc.stderr or "")[-2000:]}
            else:
                r = {"ok": False, "erro": "ação desconhecida: " + acao}
            tmp = resultado.with_suffix(".tmp")
            tmp.write_text(json.dumps({"acao": acao, "resultado": r},
                                      ensure_ascii=False, indent=2),
                           encoding="utf-8")
            tmp.replace(resultado)
        except Exception as e:
            try:
                resultado.write_text(json.dumps(
                    {"ok": False, "erro": str(e)}, ensure_ascii=False),
                    encoding="utf-8")
            except Exception:
                pass


def motores_status():
    return {"ok": True, "estado": dict(_MOTOR_ESTADO),
            "splash": splash_status(), "memoria": _memoria_snapshot(),
            "regra": "Um motor pesado por vez: imagem descarrega o Qwen, "
                     "vídeo descarrega Qwen e fecha o Draw Things, texto "
                     "espera a fila e recarrega sob demanda."}


def ciclo_teste_motores():
    """Prova segura: mede, descarrega o Qwen ocioso, confirma a liberação
    e recarrega sob demanda com uma resposta curta."""
    if not splash_status().get("ligado"):
        iniciar_splash()
        fim = time.time() + 240
        while time.time() < fim and not splash_status().get("modelo_pronto"):
            time.sleep(3)
    with motor_pesado("imagem") as ciclo:
        liberacao = (ciclo["liberacoes"][0]["qwen"]
                     if ciclo["liberacoes"] else {})
    resposta = None
    erro = None
    try:
        resposta = chamar_modelo(
            [{"role": "user", "content": "Responda só: ok"}], timeout=300,
            reasoning="none", max_tokens=32)
    except Exception as e:
        erro = str(e)
    return {"ok": bool(liberacao.get("liberado")) and bool(resposta),
            "liberacao": liberacao, "resposta_apos_recarregar": resposta,
            "erro": erro, "memoria_final": _memoria_snapshot()}



# ------------------------------------------------- consumo (leve, sob demanda)
# Pedido do Victor (2026-12-11): monitorar o que criamos e quanto consome,
# nada pesado rodando 24h. A base de conhecimento BM25 é só arquivo e busca
# sob demanda dentro deste ajudante: sem processo próprio, sem embedding
# residente. O Qwen (Splash) carrega ao usar o Ême e desliga após 30 min
# ocioso. Draw Things/LTX/ComfyUI só ao produzir.
_GRUPOS_CONSUMO = [
    ("Ajudante do app (Ême + base de conhecimento)", ("agente-local.py",), "24h, leve"),
    ("Vigia de jobs", ("IA-Local/jobs/watcher.py",), "24h, leve"),
    ("Qwen no Splash (modelo de texto)", ("server.server", "splash serve"), "só ao usar o Ême; desliga após 30 min ocioso"),
    ("Ollama", ("ollama",), "só se chamado"),
    ("Draw Things (imagem)", ("Draw Things.app",), "só ao produzir imagem"),
    ("ComfyUI / LTX (vídeo)", ("comfyui", "ComfyUI", "ltx"), "só ao produzir vídeo"),
    ("ffmpeg (montagem)", ("ffmpeg",), "só durante a montagem"),
]


def consumo_processos():
    """Foto real via ps: CPU e memória dos nossos processos agora."""
    grupos = {nome: {"nome": nome, "regime": regime, "processos": 0,
                     "cpu_pct": 0.0, "memoria_mb": 0, "pids": []}
              for nome, _, regime in _GRUPOS_CONSUMO}
    try:
        saida = subprocess.run(
            ["/bin/ps", "-axo", "pid=,%cpu=,rss=,command="],
            capture_output=True, text=True, timeout=10).stdout
    except Exception as e:
        return {"ok": False, "erro": str(e)}
    for linha in saida.splitlines():
        partes = linha.strip().split(None, 3)
        if len(partes) < 4:
            continue
        pid, cpu, rss, cmd = partes
        if "ps -axo" in cmd:
            continue
        for nome, marcas, _ in _GRUPOS_CONSUMO:
            if any(m in cmd for m in marcas):
                g = grupos[nome]
                g["processos"] += 1
                g["pids"].append(int(pid))
                try:
                    g["cpu_pct"] = round(g["cpu_pct"] + float(cpu), 1)
                    g["memoria_mb"] += int(rss) // 1024
                except ValueError:
                    pass
                break
    dados = {"ok": True, "em": datetime.now().isoformat(timespec="seconds"),
             "grupos": list(grupos.values()),
             "qwen_ocioso_desliga_min": SPLASH_OCIOSO_S // 60}
    try:
        destino = Path(__file__).resolve().parent / "consumo-atual.json"
        tmp = destino.with_suffix(".tmp")
        tmp.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(destino)
    except Exception:
        pass
    return dados


def _foto_consumo_inicial():
    time.sleep(4)
    try:
        consumo_processos()
    except Exception:
        pass


def _vigia_ociosidade_splash():
    """Qwen não fica residente: 30 min sem uso e sem job = desliga e
    libera a memória. Religa sozinho na próxima mensagem ao Ême."""
    while True:
        time.sleep(60)
        try:
            if time.time() - _SPLASH_ULTIMO_USO["em"] < SPLASH_OCIOSO_S:
                continue
            if _agent_state.get("rodando"):
                continue
            with _SPLASH_ATIVOS_LOCK:
                if _SPLASH_ATIVOS["geracoes"] > 0:
                    continue
            with _jobs_lock:
                if any(j.get("status") == "rodando" for j in _jobs.values()):
                    continue
            info = splash_status()
            if info.get("ligado") and info.get("gerenciado"):
                parar_splash()
        except Exception:
            pass


def metricas_sistema():
    with _METRICS_LOCK:
        agora = time.time()
        if _METRICS["dados"] and agora - _METRICS["em"] < 1.2:
            return _METRICS["dados"]
        try:
            cpu, ram, disp = _cpu_e_ram()
        except Exception:
            cpu, ram, disp = None, None, None
        total = _total_ram()
        energia = _energia()
        tok = _tok_s_splash()
        dados = {
            "ok": True,
            "em": datetime.now().isoformat(timespec="seconds"),
            "cpu": {"pct": cpu, "nucleos": os.cpu_count() or 0},
            "ram": {"usada_gb": ram, "disponivel_gb": disp, "total_gb": total,
                    "pct": round(ram / total * 100, 1) if ram and total else None},
            "energia": energia,
            "splash": {"no_ar": _splash_no_ar(), "modelo": SPLASH_MODEL, **tok},
            "agente": {"rodando": bool(_agent_state["rodando"])},
        }
        _METRICS.update({"em": agora, "dados": dados})
        return dados


def _agendador():
    while True:
        time.sleep(30)
        try:
            mem = carregar_memoria()
            cfg = mem.get("config") or {}
            if not cfg.get("ligado", True):
                continue
            agora = datetime.now()
            slot = agora.strftime("%Y-%m-%d %H:%M")
            if agora.strftime("%H:%M") in (cfg.get("horarios") or []) and slot not in _agent_state["_slots_feitos"]:
                _agent_state["_slots_feitos"].add(slot)
                threading.Thread(target=rodar_pauta_agora, daemon=True).start()
        except Exception:
            pass



# ---------------------------------------------------------------- mídia (Ême)
_jobs = {}
_jobs_lock = threading.Lock()
_job_cancelamentos = {}  # job_id -> threading.Event (nunca vai pro JSON)


def _novo_job(fn, cancelavel=False, tipo="midia"):
    job_id = uuid.uuid4().hex[:12]
    cancel_event = threading.Event() if cancelavel else None
    criado_ts = time.time()
    with _jobs_lock:
        _jobs[job_id] = {"id": job_id, "status": "rodando", "progresso": [],
                         "tipo": tipo, "cancelavel": bool(cancelavel),
                         "criado_em": datetime.now().isoformat(timespec="seconds"),
                         "criado_em_ts": criado_ts}
        if cancel_event is not None:
            _job_cancelamentos[job_id] = cancel_event

    def progresso(evento):
        with _jobs_lock:
            job = _jobs.get(job_id)
            if job is not None and job.get("status") == "rodando":
                evento = {**evento,
                          "decorrido_s": round(time.time() - criado_ts, 1)}
                job.setdefault("progresso", []).append(
                    {**evento, "em": datetime.now().isoformat(timespec="seconds")})
                job["etapa"] = evento.get("etapa") or job.get("etapa")
                job["mensagem"] = evento.get("mensagem") or job.get("mensagem")
                job["decorrido_s"] = evento["decorrido_s"]

    def correr():
        try:
            resultado = fn(progresso, cancel_event) if cancelavel else fn(progresso)
            with _jobs_lock:
                if _jobs[job_id].get("status") == "cancelado":
                    return
                _jobs[job_id].update({"status": "pronto", "resultado": resultado,
                                      "terminado_em_ts": time.time(),
                                      "decorrido_s": round(time.time() - criado_ts, 1)})
            _guardar_ultima(_jobs[job_id].get("tipo"), resultado)
        except Exception as e:
            with _jobs_lock:
                if _jobs[job_id].get("status") == "cancelado":
                    return
                cancelado = bool(getattr(e, "cancelado", False)) or \
                    (cancel_event is not None and cancel_event.is_set())
                _jobs[job_id].update(
                    {"status": "cancelado" if cancelado else "erro",
                     "erro": str(e), "cancelado": cancelado,
                     "mensagem": str(e) if cancelado else _jobs[job_id].get("mensagem"),
                     "etapa": getattr(e, "etapa", None) or _jobs[job_id].get("etapa"),
                     "instalavel": bool(getattr(e, "instalavel", False)),
                     "faltando": getattr(e, "faltando", []) or [],
                     "terminado_em_ts": time.time(),
                     "decorrido_s": round(time.time() - criado_ts, 1)})
    threading.Thread(target=correr, daemon=True).start()
    return {"ok": True, "job": job_id, "status": "rodando",
            "cancelavel": bool(cancelavel)}


def _cancelar_job(job_id):
    """Cancelar de verdade: sinaliza a thread, interrompe e limpa a fila
    do ComfyUI e marca cancelado na hora. Download para mantendo o .part
    pra retomar depois; montagem mata o ffmpeg."""
    with _jobs_lock:
        job = _jobs.get(job_id)
        if not job:
            return None
        if job.get("status") != "rodando":
            return {"ok": True, "job": job_id, "status": job.get("status")}
        evento = _job_cancelamentos.get(job_id)
        if evento is not None:
            evento.set()
        job.update({
            "status": "cancelado", "cancelado": True,
            "mensagem": "Cancelado por você. Parei a produção e limpei a "
                        "fila; nada continua rodando.",
            "erro": "Cancelado por você.",
            "terminado_em_ts": time.time(),
            "decorrido_s": round(time.time() - (job.get("criado_em_ts") or time.time()), 1),
        })
        tipo = job.get("tipo")
    if tipo == "video" and midia is not None:
        try:
            midia.cancelar_comfy()
        except Exception:
            pass
    return {"ok": True, "job": job_id, "status": "cancelado",
            "mensagem": "Cancelado por você. Nada continua rodando."}


def midia_status():
    if midia is None:
        return {"ok": True, "midia": False,
                "aviso": "midia_local.py não está ao lado do agente-local.py. Copie os dois juntos."}
    return {"ok": True, "midia": True,
            "bancos_foto": midia.bancos_disponiveis(),
            "drawthings": midia.drawthings_disponivel(),
            "drawthings_passo": midia.DRAWTHINGS_PASSO,
            "ffmpeg": bool(shutil.which("ffmpeg")),
            "saidas": str(midia.SAIDAS)}


def _job_imagem(cena, formato, marca=None, preset_modelo=None, prompt_pronto=False,
                seed=None, sem_fallback=False, progresso=None):
    with motor_pesado("imagem", progresso):
        return _job_imagem_motor(cena, formato, marca, preset_modelo,
                                 prompt_pronto, seed, sem_fallback)


def _job_imagem_motor(cena, formato, marca=None, preset_modelo=None, prompt_pronto=False,
                seed=None, sem_fallback=False):
    r = midia.gerar_ou_fallback(cena, formato, marca=marca, preset_modelo=preset_modelo,
                                prompt_pronto=prompt_pronto, seed=seed,
                                sem_fallback=sem_fallback)
    if r.get("imagem"):
        r["imagem"] = {**r["imagem"], "url": "/midia/" + r["imagem"]["nome"]}
        r["escolhida"] = {"titulo": "Imagem gerada no Draw Things", "url": r["imagem"]["url"],
                          "url_local": r["imagem"]["url"],
                          "arquivo": r["imagem"]["arquivo"], "banco": "drawthings",
                          "licenca": "local", "nota": 100, "motivos": ["gerada no seu Mac, no gosto VivioMed"]}
    return r


def _job_editorial(cena, preset, formato, seed, progresso=None):
    with motor_pesado("imagem", progresso):
        return {"ok": True, **midia.gerar_foto_com_recorte(cena, preset=preset, formato=formato, seed=seed)}


def _job_editorial_antigo(cena, preset, formato, seed):
    """Foto realista no Draw Things + recorte do sujeito, para o efeito de profundidade
    (texto atrás, texto vazado ou cartões de dashboard). Vale para qualquer tema."""
    return {"ok": True, **midia.gerar_foto_com_recorte(cena, preset=preset, formato=formato, seed=seed)}


def _magica(spec, cena, formato="post", gerar_fn=None, fotos_fn=None):
    """Um pedido só: contextos das telas -> cenas distintas -> uma imagem
    distinta por tela -> spec pronto pra aprovar. Nunca repete foto."""
    spec = dict(spec or {})
    cena_base = midia.cena_editorial(
        ((spec.get("capa") or {}).get("headline") or ""), cena or spec.get("cena_foto") or "")
    contextos = midia.contextos_do_spec(spec)
    cenas = midia.cenas_distintas(cena_base, contextos)
    if str(spec.get("handle") or "") == "@vicmartellacci" or str(spec.get("theme") or "") == "nanquim":
        raise ValueError("Peça Rabisco não entra na mágica de fotos editoriais. "
                         "Use o workflow Rabisco (desenho no papel).")
    marca = "viviomed" if str(spec.get("tema") or "") == "viviomed" else "webdiet"
    imagens = midia.gerar_imagens_distintas(
        cenas, formato, gerar_fn=gerar_fn, fotos_fn=fotos_fn, marca=marca)
    for ctx, imagem in zip(contextos, imagens):
        imagem["rotulo"] = ctx["rotulo"]
        imagem["slide"] = ctx["slide"]
    novo_spec = midia.injetar_fotos_no_spec(spec, imagens)
    avisos = [f"{im['rotulo']}: {im['aviso']}" for im in imagens if im.get("aviso")]
    resultado = {"ok": True, "spec": novo_spec, "cena": cena_base,
                 "imagens": imagens}
    if avisos:
        resultado["aviso"] = " ".join(avisos)
    return resultado


def _job_magica(spec, cena, formato, progresso=None):
    with motor_pesado("imagem", progresso):
        return _magica(spec, cena, formato)


def _liberar_memoria_qwen(progresso=None):
    """Compatibilidade: a liberação de verdade é descarregar_qwen()."""
    return bool(descarregar_qwen(progresso).get("liberado"))

def _job_montagem_rabisco(payload):
    video = midia.montar_reels_rabisco(
        payload.get("video") or "",
        payload.get("frase") or payload.get("text") or "",
        respiro_seg=float(payload.get("respiro_seg") or 3))
    return {"ok": True, **video, "url": "/midia/" + video["nome"]}


def _job_reels(spec, fotos, payload, progresso=None):
    with motor_pesado("video", progresso):
        return _job_reels_motor(spec, fotos, payload, progresso)


def _job_reels_motor(spec, fotos, payload, progresso=None):
    fotos = [f for f in fotos if f]
    if not fotos and (str(payload.get("marca") or "").lower() == "rabisco"
                      or str(spec.get("handle") or "") == "@vicmartellacci"
                      or str(spec.get("theme") or "") == "nanquim"):
        raise ValueError("Reels Rabisco não procura foto de banco. "
                         "Produza pelo workflow Rabisco, com a descrição do desenho.")
    if not fotos:
        if progresso:
            progresso({"etapa": "imagens",
                       "mensagem": "Procurando foto pra cada cena do Reels…"})
        cena = midia.cena_editorial(payload.get("texto") or "", payload.get("cena") or "")
        busca = midia.buscar_fotos_pontuadas(cena, quantas=8)
        fotos = [f.get("url_local") or f["url"] for f in busca["fotos"]]
    if progresso:
        progresso({"etapa": "montagem",
                   "mensagem": "Montando o vídeo, cena por cena…"})
    video = midia.render_reels(
        spec, fotos,
        duracao_tela=float(payload.get("duracao_tela") or 6.8),
        manchete=payload.get("manchete") or "",
        numero=payload.get("numero") or "",
        fonte=payload.get("fonte") or "",
        progresso_fn=progresso)
    if progresso:
        progresso({"etapa": "pronto", "mensagem": "Reels pronto."})
    return {**video, "url": "/midia/" + video["nome"]}


def _job_rabisco_reels(payload, progresso=None):
    """Reels Rabisco de ponta a ponta, tudo no Mac: Draw Things desenha
    no papel a cena que o Victor descreveu, frase e assinatura entram
    na tinta, e a montagem local anima. Sem banco, sem prompt médico."""
    frase = str(payload.get("frase") or payload.get("text") or "").strip()
    cena = str(payload.get("cena") or "").strip()
    if not frase:
        raise ValueError("Faltou a frase do Victor, exata.")
    if not cena:
        raise ValueError("Faltou a descrição do desenho do Rabisco. "
                         "Sem ela eu não invento cena.")
    conceito = str(payload.get("conceito") or "").lower()
    if conceito == "fio" or any(k in cena.lower() for k in
                                ("thread", "yarn", "novelo", "fio enrol")):
        # Conceito do fio: traço animado na montagem local, sem difusão.
        # O coração se desenha, o fio entra e enrola apertando dentro.
        if progresso:
            progresso({"etapa": "desenho", "atual": 1, "total": 3,
                       "mensagem": "Conceito do fio: traço animado no seu Mac, "
                                   "sem foto de banco e sem cena médica."})
        bases = sorted(midia.SAIDAS.glob("rabisco-base-*.png"),
                       key=lambda p: p.stat().st_mtime, reverse=True)
        video = midia.animar_fio_no_coracao(
            str(bases[0]) if bases else None, frase, progresso_fn=progresso)
        return {"ok": True, "modelo": "traço animado local (montagem no Mac)",
                "seed": None, "prompt": cena,
                "video": {**video, "url": "/midia/" + video["nome"]},
                "url": "/midia/" + video["nome"], "nome": video["nome"],
                "duracao": video["duracao"], "telas": 1}
    with motor_pesado("imagem", progresso):
        import poesia_papel
        _estilo = str(payload.get("estilo") or "traco").strip().lower()
        if _estilo not in poesia_papel.ESTILOS:
            _estilo = "traco"
        peca = poesia_papel.produzir(frase, estilo=_estilo, cena=cena,
                                     seed=payload.get("seed"),
                                     progresso=progresso)
        video = midia.animar_peca_rabisco(peca["base"], peca["arquivo"], frase,
                                          progresso_fn=progresso)
    return {"ok": True, **peca, "video": {**video, "url": "/midia/" + video["nome"]},
            "url": "/midia/" + video["nome"], "nome": video["nome"],
            "duracao": video["duracao"], "telas": 1}


def _job_workflow_rabisco(frase, conceito_id=None, estilo=None, cena=None,
                          seed=None, progresso=None):
    """Mesma fila dos outros jobs de imagem: descarrega o Qwen e serializa
    com vídeo/imagem antes de entregar o Draw Things."""
    with motor_pesado("imagem", progresso):
        return workflows.produzir_rabisco(
            frase, conceito_id, progresso=progresso, estilo=estilo,
            cena=cena, seed=seed)


def _job_workflow_editorial(marca, cena, manchete, apoio="", progresso=None):
    with motor_pesado("imagem", progresso):
        return workflows.produzir_editorial(
            marca, cena, manchete, apoio, progresso=progresso)


def _job_instalar_modelo_video(payload=None, progresso=None, cancel_event=None):
    """Um toque na tela Vídeo baixa o motor que falta (LTX padrão)."""
    motor = (payload or {}).get("motor_video") or "ltx"
    return midia.instalar_modelo_video(progresso_fn=progresso, motor=motor,
                                       cancel_event=cancel_event)


def _job_video(payload, progresso=None, cancel_event=None):
    """Menu Vídeo: um botão na interface, pipeline inteiro aqui dentro.
    Progresso por etapa vai pro job e a tela mostra ao vivo."""
    with motor_pesado("video", progresso):
        return midia.produzir_video(payload, progresso_fn=progresso,
                                    cancel_event=cancel_event)


# ------------------------------------------------- painel por marca (2026-12-15)
# O Texto no Traco nao inicia nada: so mostra o que o motor esta fazendo,
# as pecas que sairam e, no fim, guarda como o Victor quer postar. Estado
# separado por marca: rabisco, viviomed e webdiet nao se misturam.
ESCOLHAS_POST = Path(__file__).resolve().parent / "escolhas-post.json"
SAIDAS_PAINEL = Path.home() / "IA-Local" / "saidas"
_PREFIXO_MARCA = {"rabisco": "rabisco", "viviomed": "viviomed", "webdiet": "webdiet"}
def _marca_do_tipo(tipo):
    t = str(tipo or "").lower()
    for m in _PREFIXO_MARCA:
        if m in t:
            return m
    return ""
def _ler_escolhas():
    try:
        return json.loads(ESCOLHAS_POST.read_text(encoding="utf-8")) or {}
    except (OSError, ValueError):
        return {}
ULTIMAS_ARQ = Path(__file__).resolve().parent / "ultima-producao.json"
def _guardar_ultima(tipo, resultado):
    """Guarda a ultima peca por marca: o painel reabre com ela mesmo depois
    de reiniciar o ajudante (os jobs vivem so na memoria)."""
    marca = _marca_do_tipo(tipo)
    if not marca or not isinstance(resultado, dict):
        return
    try:
        dados = json.loads(ULTIMAS_ARQ.read_text(encoding="utf-8")) if ULTIMAS_ARQ.exists() else {}
    except (OSError, ValueError):
        dados = {}
    dados[marca] = {"tipo": tipo, "resultado": resultado,
                    "em": datetime.now().isoformat(timespec="seconds")}
    try:
        tmp = str(ULTIMAS_ARQ) + ".tmp"
        Path(tmp).write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, str(ULTIMAS_ARQ))
    except OSError:
        pass
def _ler_ultima(marca):
    try:
        return (json.loads(ULTIMAS_ARQ.read_text(encoding="utf-8")) or {}).get(marca)
    except (OSError, ValueError):
        return None

# Cache curto da pasta de saídas: o painel pergunta o estado a cada 2,5 s e,
# sem cache, cada pergunta fazia stat() em todos os arquivos de
# ~/IA-Local/saidas para achar as 12 peças recentes de cada marca. Uma varredura
# a cada 5 s atende as duas marcas com folga; peça nova aparece na jornada
# pelo estado da criação, então a defasagem da listagem lateral é invisível.
_PECAS_TTL = 5.0
_PECAS_CACHE = {"ts": 0.0, "lista": None}
_PECAS_LOCK = threading.Lock()
_EXTENSOES_PECA = (".png", ".jpg", ".jpeg", ".mp4")

def _pecas_recentes(marca):
    """Últimas 12 peças de mídia da marca em SAIDAS_PAINEL, por data."""
    with _PECAS_LOCK:
        agora = time.monotonic()
        if _PECAS_CACHE["lista"] is None or agora - _PECAS_CACHE["ts"] > _PECAS_TTL:
            por_marca = {}
            try:
                arquivos = []
                for arq in SAIDAS_PAINEL.iterdir():
                    try:
                        st = arq.stat()
                    except OSError:
                        continue
                    if arq.suffix.lower() in _EXTENSOES_PECA:
                        arquivos.append((st.st_mtime, arq))
                for m, prefixo in _PREFIXO_MARCA.items():
                    meus = sorted(((mt, a) for mt, a in arquivos
                                   if a.name.startswith(prefixo)),
                                  key=lambda par: par[0], reverse=True)[:12]
                    por_marca[m] = [{"nome": a.name, "url": "/midia/" + a.name,
                                     "video": a.suffix.lower() == ".mp4",
                                     "quando": datetime.fromtimestamp(mt).strftime("%d/%m %H:%M")}
                                    for mt, a in meus]
            except OSError:
                por_marca = {}
            _PECAS_CACHE["lista"] = por_marca
            _PECAS_CACHE["ts"] = agora
        return list(_PECAS_CACHE["lista"].get(marca) or [])

def painel_estado(marca):
    marca = (str(marca or "rabisco").lower())
    if marca not in _PREFIXO_MARCA:
        marca = "rabisco"
    with _jobs_lock:
        jobs = list(_jobs.values())
    meus = [j for j in jobs if _marca_do_tipo(j.get("tipo")) == marca]
    meus.sort(key=lambda j: j.get("criado_em_ts") or 0, reverse=True)
    atual = None
    for j in meus:
        if j.get("status") == "rodando":
            atual = j
            break
    ultimo = meus[0] if meus else None
    pecas = _pecas_recentes(marca)
    if ultimo is None:
        guardada = _ler_ultima(marca)
        if guardada:
            ultimo = {"tipo": guardada.get("tipo"), "status": "pronto",
                      "resultado": guardada.get("resultado"), "guardada": True}
    todas = _ler_criacoes().get(marca, [])
    criacoes = [c for c in todas if c.get("estado") != "descartada"]
    descartadas = [c for c in todas if c.get("estado") == "descartada"]
    resumo = {estado: sum(1 for c in todas if c.get("estado") == estado)
              for estado in ("produzindo", "pronta", "publicada", "descartada")}
    return {"ok": True, "marca": marca, "atual": atual, "ultimo": ultimo,
            "pecas": pecas, "criacoes": criacoes,
            "descartadas": descartadas[:12], "resumo": resumo,
            "historico": _historico_variacao(todas),
            "ias": [{"id": k, "nome": v["nome"], "modo": v["modo"],
                     "onde": v["onde"], "nota": v["nota"]}
                    for k, v in IAS_PAINEL.items()],
            "escolha": _ler_escolhas().get(marca)}
def salvar_escolha(marca, formato, destino, quando, peca="", estilo="", legenda="", aprovado=False):
    marca = str(marca or "").lower()
    if marca not in _PREFIXO_MARCA:
        raise ValueError("Marca desconhecida.")
    escolhas = _ler_escolhas()
    escolhas[marca] = {"formato": str(formato or ""), "destino": str(destino or ""),
                       "quando": str(quando or ""), "peca": str(peca or ""),
                       "estilo": str(estilo or ""), "legenda": str(legenda or ""),
                       "aprovado": bool(aprovado),
                       "em": datetime.now().isoformat(timespec="seconds")}
    tmp = str(ESCOLHAS_POST) + ".tmp"
    Path(tmp).write_text(json.dumps(escolhas, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, str(ESCOLHAS_POST))
    return escolhas[marca]


# --- criações que chegam prontas ou em produção (acompanhador, 15/12) ---
# Nada inicia no app. A criação nasce fora (Muse, Grok, Claude, Manus,
# OpenBot) e é registrada aqui, na jornada da marca certa, com estado
# produzindo/pronta/publicada. O app só mostra e, no fim, deixa o Victor
# escolher como postar. Registro separado por marca: nada vaza de uma
# jornada pra outra.
CRIACOES_ARQ = Path(__file__).resolve().parent / "criacoes.json"
_CRIACOES_LOCK = threading.Lock()
_ESTADOS_CRIACAO = ("produzindo", "pronta", "publicada", "descartada")

def _ler_criacoes():
    try:
        dados = json.loads(CRIACOES_ARQ.read_text(encoding="utf-8")) or {}
    except (OSError, ValueError):
        dados = {}
    return {m: list(dados.get(m) or []) for m in ("rabisco", "viviomed", "webdiet")}

def _gravar_criacoes(dados):
    tmp = str(CRIACOES_ARQ) + ".tmp"
    Path(tmp).write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, str(CRIACOES_ARQ))


# --- inteligência do Instagram: o que já está publicado não volta pra fila ---
# O app não pode confiar só no que está marcado localmente: a conta pode
# receber post por fora (Muse, Instagram, agendador antigo). O feed do Worker
# é a fonte da verdade. Cache em disco, sincronização de fundo, ingestão das
# leituras do próprio painel e reconciliação das criações ativas.
IG_CACHE_ARQ = Path(__file__).resolve().parent / "instagram-cache.json"
IG_CONTAS = {"viviomed": "viviomed", "rabisco": "vicmartellacci"}
IG_MARCA_POR_CONTA = {v: k for k, v in IG_CONTAS.items()}
IG_SYNC_SEGUNDOS = max(60, int(os.environ.get("TNT_IG_SYNC_S", "300") or 300))
IG_FEED_TTL = 90
_IG_DADOS_LOCK = threading.Lock()
_IG_FETCH_LOCK = threading.RLock()


class CriacaoRepetida(ValueError):
    """A criação que chegou repete uma publicação já existente."""
    def __init__(self, mensagem, publicacao=None, motivo=""):
        super().__init__(mensagem)
        self.publicacao = publicacao or {}
        self.motivo = motivo


def _ig_cache_ler():
    try:
        dados = json.loads(IG_CACHE_ARQ.read_text(encoding="utf-8")) or {}
    except (OSError, ValueError):
        dados = {}
    if not isinstance(dados, dict):
        dados = {}
    dados["versao"] = 1
    dados.setdefault("marcas", {})
    return dados


def _ig_cache_gravar(dados):
    tmp = str(IG_CACHE_ARQ) + ".tmp"
    Path(tmp).write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, str(IG_CACHE_ARQ))


def _ig_agora():
    return datetime.now().isoformat(timespec="seconds")


def _ig_gravar_feed(marca, feed, quando=None):
    if not isinstance(feed, dict) or feed.get("connected") is False:
        return False
    agora = time.time()
    with _IG_DADOS_LOCK:
        dados = _ig_cache_ler()
        m = dados["marcas"].setdefault(marca, {})
        m["feed"] = feed
        m["feed_em"] = quando or _ig_agora()
        m["feed_ts"] = agora
        m["feed_erro"] = ""
        # Memória rolante: mesmo que o Graph devolva só os últimos N um dia,
        # tudo que já foi visto na conta fica sabido como publicado. Guarda
        # só os campos usados na comparação/prompt (nada de URL assinada).
        try:
            vistos = {str(p.get("id")): p for p in (m.get("historico") or [])
                      if isinstance(p, dict) and p.get("id")}
            for p in (feed.get("media") or []):
                if not isinstance(p, dict) or not p.get("id"):
                    continue
                vistos[str(p["id"])] = {
                    k: p.get(k) for k in ("id", "caption", "timestamp",
                                         "permalink", "media_type")
                    if p.get(k) is not None}
            m["historico"] = sorted(
                vistos.values(), key=lambda x: str(x.get("timestamp") or ""),
                reverse=True)[:500]
        except Exception:
            pass
        _ig_cache_gravar(dados)
    return True


def _ig_gravar_insights(marca, insights, quando=None):
    if not isinstance(insights, dict) or insights.get("connected") is False:
        return False
    agora = time.time()
    with _IG_DADOS_LOCK:
        dados = _ig_cache_ler()
        m = dados["marcas"].setdefault(marca, {})
        m["insights"] = insights
        m["insights_em"] = quando or _ig_agora()
        m["insights_ts"] = agora
        m["insights_erro"] = ""
        _ig_cache_gravar(dados)
    return True


def _ig_anotar_erro(marca, campo, erro):
    try:
        with _IG_DADOS_LOCK:
            dados = _ig_cache_ler()
            m = dados["marcas"].setdefault(marca, {})
            m[campo] = str(erro or "")[:240]
            _ig_cache_gravar(dados)
    except Exception:
        pass


def _ig_marca_publicados(marca, cache=None, criacoes=None):
    if instagram_intel is None or marca not in IG_CONTAS:
        return []
    cache = cache if cache is not None else _ig_cache_ler()
    m = (cache.get("marcas") or {}).get(marca) or {}
    feed = _ig_feed_efetivo(m)
    if criacoes is None:
        criacoes = _ler_criacoes().get(marca, [])
    return instagram_intel.listar_publicados(feed, criacoes)


def _ig_feed_efetivo(m):
    """Feed atual + o que já foi visto na conta antes (histórico rolante)."""
    atual = m.get("feed") or {}
    media = [p for p in (atual.get("media") or []) if isinstance(p, dict)]
    vistos = {str(p.get("id")) for p in media if p.get("id")}
    for p in (m.get("historico") or []):
        if isinstance(p, dict) and p.get("id") and str(p.get("id")) not in vistos:
            media.append(p)
    return {**atual, "media": media}


def _ig_texto_publicados(marca, criacoes=None, limite=25):
    if instagram_intel is None:
        return ""
    pubs = _ig_marca_publicados(marca, criacoes=criacoes)
    return instagram_intel.texto_publicados(pubs, limite=limite)


def _ig_melhores_texto(marca, limite=3):
    if instagram_intel is None:
        return []
    m = (_ig_cache_ler().get("marcas") or {}).get(marca) or {}
    try:
        return instagram_intel.melhores_posts(m.get("feed") or {},
                                               m.get("insights") or {}, limite)
    except Exception:
        return []


def _ig_reconciliar(marca):
    """Incorpora o feed ao estado local: pronta/produzindo que já está no
    Instagram vira publicada. Devolve as mudanças (para log/testes)."""
    if instagram_intel is None or marca not in IG_CONTAS:
        return []
    feed = ((_ig_cache_ler().get("marcas") or {}).get(marca) or {}).get("feed") or {}
    with _CRIACOES_LOCK:
        dados = _ler_criacoes()
        pubs = instagram_intel.listar_publicados(feed, dados.get(marca, []))
        mudancas = instagram_intel.reconciliar(dados.get(marca, []), pubs)
        if mudancas:
            _gravar_criacoes(dados)
        return mudancas


def _ig_sincronizar(marca, incluir_insights=False, timeout=None):
    """Busca o feed (e, opcionalmente, insights) do Worker e reconcilia."""
    if instagram_intel is None or marca not in IG_CONTAS:
        return {"ok": False, "erro": "Marca sem conta do Instagram configurada."}
    if not _chave_salva():
        return {"ok": False, "erro": "Sem chave do Instagram neste Mac."}
    conta = IG_CONTAS[marca]
    resultado = {"ok": False, "marca": marca}
    with _IG_FETCH_LOCK:
        try:
            status, _tipo, corpo = proxy_instagram(
                "GET", "/api/instagram/feed", {"X-TNT-Conta": conta}, b"",
                timeout=timeout)
            if status == 200:
                feed = json.loads(corpo.decode("utf-8"))
                if feed.get("connected") is False:
                    _ig_anotar_erro(marca, "feed_erro", "Instagram não conectado.")
                elif _ig_gravar_feed(marca, feed):
                    resultado.update({"ok": True, "feed": True})
                    resultado["mudancas"] = _ig_reconciliar(marca)
            else:
                _ig_anotar_erro(marca, "feed_erro", "Worker respondeu HTTP " + str(status))
        except Exception as e:
            _ig_anotar_erro(marca, "feed_erro", e)
        if incluir_insights:
            try:
                status, _tipo, corpo = proxy_instagram(
                    "GET", "/api/instagram/insights", {"X-TNT-Conta": conta}, b"",
                    timeout=timeout)
                if status == 200:
                    insights = json.loads(corpo.decode("utf-8"))
                    if insights.get("connected") is False:
                        _ig_anotar_erro(marca, "insights_erro", "Instagram não conectado.")
                    elif _ig_gravar_insights(marca, insights):
                        resultado["insights"] = True
                else:
                    _ig_anotar_erro(marca, "insights_erro", "Worker respondeu HTTP " + str(status))
            except Exception as e:
                _ig_anotar_erro(marca, "insights_erro", e)
    return resultado


def _ig_garantir_recente(marca, idade=IG_FEED_TTL, timeout=None):
    """Para registro/pedido: se o feed guardado está velho, tenta atualizar
    agora. Falha de rede cai para o cache; nunca impede o fluxo local."""
    if marca not in IG_CONTAS or instagram_intel is None or not _chave_salva():
        return {"ok": False, "cache": True}
    m = (_ig_cache_ler().get("marcas") or {}).get(marca) or {}
    if time.time() - float(m.get("feed_ts") or 0) < idade:
        return {"ok": True, "cache": True}
    # Não deixa um registro esperando a sincronização de fundo (que também
    # busca insights) por muito tempo: espera um pouco e cai pro cache.
    if not _IG_FETCH_LOCK.acquire(timeout=4):
        return {"ok": False, "cache": True, "ocupado": True}
    try:
        m = (_ig_cache_ler().get("marcas") or {}).get(marca) or {}
        if time.time() - float(m.get("feed_ts") or 0) < idade:
            return {"ok": True, "cache": True}
        return _ig_sincronizar(marca, timeout=timeout)
    finally:
        _IG_FETCH_LOCK.release()


def _ig_sincronizar_depois(marca, atraso=2.0, incluir_insights=False):
    if marca not in IG_CONTAS:
        return
    def correr():
        time.sleep(atraso)
        try:
            _ig_sincronizar(marca, incluir_insights=incluir_insights, timeout=12)
        except Exception:
            pass
    threading.Thread(target=correr, daemon=True).start()


def _ig_absorver_resposta(method, path, conta, status, corpo):
    """Aproveita uma leitura do próprio painel e invalida após publicação."""
    marca = IG_MARCA_POR_CONTA.get(str(conta or ""))
    if not marca:
        return
    try:
        if method == "GET" and status == 200 and path in (
                "/api/instagram/feed", "/api/instagram/insights"):
            payload = json.loads(corpo.decode("utf-8"))
            if path.endswith("/feed"):
                if _ig_gravar_feed(marca, payload):
                    _ig_reconciliar(marca)
            else:
                _ig_gravar_insights(marca, payload)
        elif method == "POST" and 200 <= status < 300 and path in (
                "/api/instagram/publish", "/api/instagram/delete"):
            _ig_sincronizar_depois(marca, atraso=2.5)
    except Exception:
        pass


def _ig_vigia():
    """Mantém o feed/insights atualizados mesmo com o painel fechado."""
    time.sleep(2)
    ciclo = 0
    while True:
        for marca in IG_CONTAS:
            try:
                _ig_sincronizar(marca, incluir_insights=(ciclo % 3 == 0), timeout=12)
            except Exception:
                pass
        ciclo += 1
        time.sleep(IG_SYNC_SEGUNDOS)


def painel_publicadas(marca):
    marca = str(marca or "rabisco").lower()
    if marca not in IG_CONTAS:
        raise ValueError("Marca sem conta do Instagram configurada.")
    cache = _ig_cache_ler()
    m = (cache.get("marcas") or {}).get(marca) or {}
    ids_atuais = {str(p.get("id")) for p in ((m.get("feed") or {}).get("media") or [])
                  if isinstance(p, dict) and p.get("id")}
    pubs = _ig_marca_publicados(marca, cache=cache)
    itens = []
    for p in pubs:
        itens.append({
            "id": p.get("id") or "",
            "local_id": p.get("local_id") or "",
            "titulo": p.get("titulo") or "",
            "primeira": p.get("primeira") or "",
            "legenda": str(p.get("legenda") or "")[:1200],
            "quando": p.get("quando") or "",
            "quando_local": (instagram_intel.quando_local(p.get("quando"))
                             if instagram_intel else p.get("quando") or ""),
            "link": p.get("link") or "",
            "media_type": p.get("media_type") or "",
            "origem": p.get("origem") or "",
            "fora_do_feed": bool(p.get("fora_do_feed")
                                 or (p.get("origem") in ("instagram", "instagram+local")
                                     and str(p.get("id")) not in ids_atuais)),
        })
    return {
        "ok": True, "marca": marca, "conta": IG_CONTAS.get(marca, ""),
        "sincronizado_em": m.get("feed_em") or "",
        "feed_ts": m.get("feed_ts") or 0,
        "insights_em": m.get("insights_em") or "",
        "erro": m.get("feed_erro") or "",
        "total": len(itens), "publicados": itens,
        "melhores": _ig_melhores_texto(marca, 5),
    }


# --- início da jornada: escolher a IA (Victor, 15/12) ---
# Muse pega sozinha na ronda de 10 min. IA local leve produz só texto,
# aqui no Mac. Manus, Grok e Claude não têm caminho automático hoje: o
# pedido nasce pronto pra colar, com dono e hora, sem fingir andamento.
IAS_PAINEL = {
    "muse":   {"nome": "Muse", "modo": "auto",
               "onde": "Muse · ronda de 10 min",
               "nota": "pega sozinha em até 10 min e produz a peça inteira"},
    "manus":  {"nome": "Manus", "modo": "manual",
               "onde": "Manus · pedido pronto pra colar",
               "nota": "sem caminho automático: copie o pedido e cole na Manus"},
    "grok":   {"nome": "Grok", "modo": "manual",
               "onde": "Grok · pedido pronto pra colar",
               "nota": "sem caminho automático: copie o pedido e cole no Grok"},
    "claude": {"nome": "Claude", "modo": "manual",
               "onde": "Claude · pedido pronto pra colar",
               "nota": "sem caminho automático: copie o pedido e cole no Claude"},
    "local":  {"nome": "IA local leve", "modo": "texto",
               "onde": "neste Mac · Qwen local, só texto",
               "nota": "proposta de post ou story em texto, sem imagem"},
}

def _combo_visual(c):
    combo = str(c.get("combo") or "").strip()
    if combo:
        return combo
    partes = [str(c.get(k) or "").strip()
              for k in ("estilo", "modelo_post", "formato")]
    frase = str(c.get("frase") or "").strip()
    if frase:
        partes.append('frase "' + frase[:60] + '"')
    return " · ".join(x for x in partes if x) or str(c.get("titulo") or "")[:80]

def _historico_variacao(lista):
    """O que já foi proposto, aprovado ou negado nesta marca, pra variar."""
    out = []
    for c in lista[:14]:
        out.append({"titulo": str(c.get("titulo") or "")[:90],
                    "estado": c.get("estado") or "",
                    "combo": _combo_visual(c),
                    "formato": c.get("formato") or "",
                    "em": c.get("em") or ""})
    return out

def _texto_variacao(marca, dados):
    hist = _historico_variacao(dados.get(marca, []))
    combos = [h["combo"] for h in hist if h["combo"]][:6]
    base = ("Variação obrigatória: propor arte correlata ao que já funcionou, "
            "mas visivelmente diferente. Nunca repetir o mesmo combo visual "
            "(estilo + formato + frase); arte parecida demais com a anterior reprova.")
    if combos:
        base += " Combos recentes a não repetir: " + "; ".join(combos) + "."
    # Inteligência do que já está no ar. Atualizado pelo feed/conferência do
    # Instagram; entra em todo pedido e em toda refação, não só no painel.
    publicados = _ig_texto_publicados(marca, criacoes=dados.get(marca, []), limite=25)
    if publicados:
        base += (" Já publicados no Instagram desta marca (não proponha de novo, "
                 "não repita legenda, título nem o mesmo tema/ângulo; o app "
                 "rejeita peça repetida): " + publicados + ".")
    try:
        melhores = _ig_melhores_texto(marca, 3)
    except Exception:
        melhores = []
    if melhores:
        base += (" Posts de maior alcance recentes (use como referência de estilo "
                 "e tema que funciona, sem repetir): "
                 + " | ".join((x.get("primeira") or "")[:120]
                              + " (alcance " + str(x.get("alcance") or 0) + ")"
                              for x in melhores) + ".")
    return base

def _etapa_da_ia(ia):
    info = IAS_PAINEL[ia]
    if info["modo"] == "auto":
        return "Pedido disparado pra Muse"
    if info["modo"] == "texto":
        return "IA local escrevendo a proposta em texto"
    return "Pedido pronto pra colar na " + info["nome"]

def _atualizar_criacao(marca, cid, campos):
    with _CRIACOES_LOCK:
        dados = _ler_criacoes()
        alvo = next((c for c in dados[marca] if c.get("id") == cid), None)
        if alvo is None:
            return None
        alvo.update(campos)
        alvo["etapa_em"] = datetime.now().isoformat(timespec="seconds")
        _gravar_criacoes(dados)
        return alvo

def _produzir_texto_local(marca, cid, pedido):
    """IA local leve: só texto. Proposta de post/story com 3 frases e
    legenda curta. Sem imagem, sem fingir peça pronta visual."""
    nome = {"rabisco": "Rabisco (@vicmartellacci), poesia visual no papel",
            "viviomed": "VivioMed (@vivio.med), material científico com número, fonte e ressalva",
            "webdiet": "WebDiet"}.get(marca, marca)
    try:
        _atualizar_criacao(marca, cid, {"etapa": "IA local ligando o modelo neste Mac"})
        info = garantir_splash_pronto()
        if not info.get("ok"):
            raise RuntimeError(str(info.get("erro") or "modelo local não ligou"))
        _atualizar_criacao(marca, cid, {"etapa": "IA local escrevendo a proposta em texto"})
        mensagens = [
            {"role": "system", "content":
             "Você propõe posts em português para " + nome + ". Responda só JSON válido, "
             "sem markdown, com as chaves titulo, proposta, frases (lista de 3) e legenda. "
             "Três frases diferentes entre si. Legenda curta, só fecha o sentimento, "
             "sem repetir a frase. Varie de verdade em relação ao histórico citado."},
            {"role": "user", "content": pedido}]
        dados, frases, legenda = {}, [], ""
        # "low" já corta o raciocínio longo do modelo; se a resposta vier
        # quebrada, uma segunda tentativa com o esforço padrão evita
        # perder o pedido (só paga esse custo no caminho de erro).
        for esforco, limite in ((SPLASH_ESFORCO_TEXTO, 3072), (None, 4096)):
            texto = chamar_modelo(mensagens, timeout=300, reasoning=esforco,
                                  max_tokens=limite)
            dados = _extrair_json(texto) or {}
            frases = [str(f).strip()[:200] for f in (dados.get("frases") or [])
                      if str(f).strip()]
            legenda = str(dados.get("legenda") or "").strip()[:2200]
            if len(frases) == 3 and legenda:
                break
        if len(frases) != 3 or not legenda:
            raise RuntimeError("a proposta voltou sem 3 frases ou sem legenda")
        titulo = str(dados.get("titulo") or "Proposta em texto")[:160]
        if instagram_intel is not None:
            # A proposta local também passa pela mesma porta: não entra em
            # "prontas" se repetir legenda/título de algo já publicado.
            try:
                _ig_garantir_recente(marca, idade=IG_FEED_TTL, timeout=6)
            except Exception:
                pass
            pubs = _ig_marca_publicados(marca)
            achado = instagram_intel.procurar_repetida(
                {"titulo": titulo, "legenda": legenda, "frases": frases}, pubs)
            if achado:
                pub = achado.get("publicacao") or {}
                raise RuntimeError(
                    "a proposta repetiu uma publicação do Instagram ("
                    + achado.get("motivo", "") + ": "
                    + str(pub.get("titulo") or pub.get("primeira") or "")[:110]
                    + "). Peça outro tema.")
        _atualizar_criacao(marca, cid, {
            "estado": "pronta", "etapa": "",
            "titulo": titulo,
            "detalhe": str(dados.get("proposta") or "")[:2000],
            "frases": frases, "legenda": legenda, "formato": "Texto",
            "origem": "IA local leve (só texto)",
            "gates": {"clareza": False, "pele_natural": False,
                      "brasil": False, "sentimento": True,
                      "anatomia": False}})
    except Exception as e:
        _atualizar_criacao(marca, cid, {
            "etapa": "IA local não conseguiu: " + str(e)[:160]
                     + ". Escolha outra IA pra este pedido."})

def sugerir_texto(payload):
    """Sugestão de frase/legenda com o modelo local, só sob demanda.
    Regras locais conferem primeiro no painel; aqui só gera texto novo."""
    marca = str(payload.get("marca") or "").lower()
    if marca not in ("rabisco", "viviomed"):
        raise ValueError("Marca desconhecida.")
    tipo = str(payload.get("tipo") or "").lower()
    if tipo not in ("frases", "legenda", "tema"):
        raise ValueError("Sugestão desconhecida.")
    contexto = str(payload.get("contexto") or "")[:3000]
    nome = ("Rabisco (@vicmartellacci), poesia visual: frase curta, concreta, "
            "sem aforismo montado" if marca == "rabisco" else
            "VivioMed (@vivio.med), material científico: número, fonte e "
            "ressalva quando couber, sem promessa maior que o estudo")
    info = garantir_splash_pronto()
    if not info.get("ok"):
        raise RuntimeError(str(info.get("erro") or "modelo local não ligou"))
    publicados = _ig_texto_publicados(marca, limite=25)
    if tipo == "tema":
        pedido = ("Proponha 3 temas ou ângulos editoriais específicos e inéditos para a marca. "
                  "Não repita nem reformule nenhum dos publicados abaixo; pense em "
                  "assuntos que ainda não existem no perfil. Proponha só o assunto/pergunta, "
                  "sem citar estudo, número, data, revista, universidade ou link: a fonte "
                  "será procurada depois por quem pegar o pedido.")
        sistema = ("Você propõe temas em português para " + nome + ". Responda só JSON válido, "
                   "sem markdown: {\"sugestoes\":[\"...\",\"...\",\"...\"]}. "
                   "Cada sugestão é uma pauta específica (assunto + ângulo), não uma "
                   "categoria genérica; até 140 caracteres, sem rótulos e sem numeração. "
                   "Não cite artigo, journal, universidade, ano, porcentagem, DOI ou link. "
                   "Não afirme que um estudo existe; a pauta é só o assunto/pergunta. "
                   "A lista de publicados é um limite rígido do que não pode voltar.")
        extra = ("\n\nJá publicados no Instagram (não repetir): " + publicados) if publicados else ""
        try:
            melhores = _ig_melhores_texto(marca, 3)
        except Exception:
            melhores = []
        if melhores:
            extra += ("\n\nAssuntos com melhor alcance recentes (inspiração, não copiar): "
                      + " | ".join((x.get("primeira") or "")[:110] for x in melhores))
        conteudo = pedido + extra
        limite = 160
    else:
        pedido = ("Proponha 3 frases curtas e diferentes que conversam com a imagem e os textos abaixo."
                  if tipo == "frases" else
                  "Proponha 3 legendas curtas que só fecham o sentimento, sem repetir a frase.")
        sistema = ("Você escreve em português para " + nome + ". Responda só JSON válido, "
                   "sem markdown: {\"sugestoes\":[\"...\",\"...\",\"...\"]}. "
                   "Cada sugestão é curta e autônoma: frases com até 110 caracteres, "
                   "legendas com até 220; sem fonte, DOI, parênteses ou explicação, "
                   "sem rótulos como '1)' e sem repetir a frase. "
                   "Humanizer: ponto direto, sem contraste encenado, sem frase de efeito "
                   "fechando, sem tríade forçada, sem inflar relevância. "
                   "Nunca reescreva uma frase do Victor citada no contexto.")
        conteudo = pedido + "\n\nContexto da peça:\n" + contexto
        if tipo == "legenda" and publicados:
            conteudo += "\n\nLegendas já publicadas no Instagram (não repetir): " + publicados
        limite = 120 if tipo == "frases" else 240
    mensagens = [{"role": "system", "content": sistema},
                 {"role": "user", "content": conteudo}]

    def extrai(txt):
        dados = _extrair_json(txt) or {}
        return [str(x).strip()[:limite] for x in (dados.get("sugestoes") or [])
                if str(x).strip() and len(str(x).strip()) <= limite]

    # Frase/legenda curta não precisa de raciocínio longo: "none" responde
    # em ~0,5 s em vez de 2–4 s. Se o JSON vier torto, tenta "low".
    texto = chamar_modelo(mensagens, timeout=300,
                          reasoning=SPLASH_ESFORCO_SUGESTAO, max_tokens=512)
    sugestoes = extrai(texto)
    if (tipo == "tema" and len(sugestoes) < 3) or not sugestoes:
        texto = chamar_modelo(mensagens, timeout=300,
                              reasoning=SPLASH_ESFORCO_TEXTO, max_tokens=768)
        sugestoes = extrai(texto)
    if len(sugestoes) < 1:
        raise RuntimeError("o modelo local não devolveu sugestão")
    if tipo == "tema" and instagram_intel is not None:
        # O modelo pode desobedecer a lista: a última peneira também tira
        # tema igual ao título de algo que já está publicado.
        pubs = _ig_marca_publicados(marca)
        sugestoes = [s for s in sugestoes
                     if not instagram_intel.procurar_repetida({"titulo": s}, pubs)]
        if not sugestoes:
            raise RuntimeError("o modelo local só devolveu tema já publicado.")
    return {"sugestoes": sugestoes[:3]}


def novo_pedido(payload):
    """Início da jornada: Victor escolhe a IA e o pedido dispara pra ela."""
    marca = str(payload.get("marca") or "").lower()
    if marca not in _PREFIXO_MARCA:
        raise ValueError("Marca desconhecida: use rabisco ou viviomed.")
    ia = str(payload.get("ia") or "muse").lower()
    if ia not in IAS_PAINEL:
        raise ValueError("IA desconhecida.")
    tema = str(payload.get("tema") or "").strip()[:600]
    tipo = str(payload.get("tipo") or "Post").strip()[:40]
    estilo = str(payload.get("estilo") or "").strip()[:80]
    assinatura = str(payload.get("assinatura") or "").strip()[:80]
    modelo = str(payload.get("modelo_post") or "").strip()[:80]
    handle = {"rabisco": "@vicmartellacci", "viviomed": "@vivio.med",
              "webdiet": "@webdiet.com.br"}[marca]
    # Garante que o pedido nasça sabendo o que já está no Instagram (e, de
    # quebra, tira da fila uma pronta que foi publicada por fora).
    _ig_garantir_recente(marca, idade=IG_FEED_TTL, timeout=6)
    with _CRIACOES_LOCK:
        dados = _ler_criacoes()
        variacao = _texto_variacao(marca, dados)
        pedido = ("Nova criação do " + marca + " (" + handle + "), tipo " + tipo + ". "
                  + ("Tema: " + tema + ". " if tema else
                     "Tema livre dentro da marca, curioso e forte. ")
                  + (("Estilo: " + estilo + ". ") if estilo else "")
                  + (("Modelo de post: " + modelo + ". ") if modelo else "")
                  + (("Assinatura: " + assinatura + ". ") if assinatura else "")
                  + variacao
                  + " Legenda sempre presente, curta, só fechando o sentimento, "
                    "sem repetir a frase nem explicar demais. Propor 3 frases que "
                    "conversam com a imagem pra ele escolher uma; frase que não "
                    "conversa com a foto reprova a peça. Gates de imagem e "
                    "identidade da marca valem como sempre. Nenhum texto sobrepõe outro texto, selo, assinatura ou contador: conferir as caixas e ajustar respiro ou tamanho antes de gravar. Anatomia conferida quadro a quadro em vídeo e foto a foto: mãos e dedos naturais, dedo deformado, fundido ou a mais reprova a peça antes de ficar pronta. Ao fechar, registrar "
                    "a peça pronta no acompanhador, na jornada do " + marca
                    + ", com legenda, 3 frases, formato e combo visual.")
        agora = datetime.now().isoformat(timespec="seconds")
        criacao = {
            "id": marca + "-pedido-" + datetime.now().strftime("%Y%m%d%H%M%S") + "-" + uuid.uuid4().hex[:4],
            "marca": marca, "estado": "produzindo",
            "titulo": "Novo " + tipo.lower() + " · " + IAS_PAINEL[ia]["nome"],
            "etapa": _etapa_da_ia(ia), "detalhe": pedido,
            "origem": "pedido do Victor no painel", "formato": tipo,
            "legenda": "", "frases": [], "arquivos": [], "link": "",
            "gates": {"clareza": False, "pele_natural": False,
                      "brasil": False, "sentimento": False,
                      "anatomia": False},
            "ia": ia, "dono": IAS_PAINEL[ia]["nome"],
            "onde": IAS_PAINEL[ia]["onde"], "disparado_em": agora,
            "etapa_em": agora, "pedido_tipo": "nova",
            "estilo": estilo, "assinatura": assinatura, "tema": tema,
            "modelo_post": modelo, "variacao": variacao, "em": agora,
        }
        dados[marca].insert(0, criacao)
        dados[marca] = dados[marca][:40]
        _gravar_criacoes(dados)
    if ia == "local":
        threading.Thread(target=_produzir_texto_local,
                         args=(marca, criacao["id"], pedido), daemon=True).start()
    return criacao


def registrar_criacao(payload):
    marca = str(payload.get("marca") or "").lower()
    if marca not in _PREFIXO_MARCA:
        raise ValueError("Marca desconhecida: use rabisco ou viviomed.")
    estado = str(payload.get("estado") or "pronta").lower()
    if estado not in _ESTADOS_CRIACAO:
        raise ValueError("Estado desconhecido: produzindo, pronta ou publicada.")
    if estado == "pronta" and not str(payload.get("legenda") or "").strip():
        raise ValueError("Criação pronta sempre vem com legenda: "
                         "registre a legenda ou deixe em produzindo.")
    frases = [str(f).strip()[:200] for f in (payload.get("frases") or []) if str(f).strip()]
    if estado == "pronta" and len(frases) != 3:
        raise ValueError("Peça pronta chega com 3 opções de frase que conversam "
                         "com a imagem, pra ele escolher uma. Frase que não "
                         "conversa com a foto reprova a peça.")
    arquivos = []
    for a in (payload.get("arquivos") or [])[:10]:
        nome = str(a or "").strip().rsplit("/", 1)[-1]
        if re.match(r"^[A-Za-z0-9._-]+$", nome):
            arquivos.append({"nome": nome, "url": "/midia/" + nome,
                             "video": nome.lower().endswith(".mp4")})
    # O registro é a porta de entrada das IAs fortes (Muse, Claude, Grok,
    # Manus). Antes de aceitar uma peça nova, olha o feed atual e o histórico
    # já publicado da marca: peça repetida não entra na fila.
    if estado != "descartada":
        _ig_garantir_recente(marca, idade=IG_FEED_TTL, timeout=6)
    with _CRIACOES_LOCK:
        dados = _ler_criacoes()
        cid = str(payload.get("id") or "").strip() or (
            marca + "-" + datetime.now().strftime("%Y%m%d%H%M%S"))
        criacao = {
            "id": cid, "marca": marca, "estado": estado,
            "titulo": str(payload.get("titulo") or "Criação sem título")[:160],
            "etapa": str(payload.get("etapa") or "")[:200],
            "detalhe": str(payload.get("detalhe") or "")[:500],
            "origem": str(payload.get("origem") or "")[:60],
            "formato": str(payload.get("formato") or "")[:40],
            "legenda": str(payload.get("legenda") or "")[:2200],
            "frases": frases,
            "arquivos": arquivos,
            "link": str(payload.get("link") or "")[:300],
            # gates de imagem registrados por quem produziu (spec curta):
            # clareza 2s, pele natural, Brasil, sentimento da marca,
            # anatomia: mãos e dedos quadro a quadro, deformado reprova
            "gates": {g: bool((payload.get("gates") or {}).get(g))
                      for g in ("clareza", "pele_natural", "brasil", "sentimento",
                            "anatomia")},
            "ia": str(payload.get("ia") or "")[:20],
            "dono": str(payload.get("dono") or payload.get("origem") or "")[:60],
            "onde": str(payload.get("onde") or "")[:120],
            "combo": str(payload.get("combo") or "")[:200],
            "estilo": str(payload.get("estilo") or "")[:80],
            "assinatura": str(payload.get("assinatura") or "")[:80],
            "modelo_post": str(payload.get("modelo_post") or "")[:80],
            "tema": str(payload.get("tema") or "")[:600],
            "design": _design_limpo(payload.get("design")),
            "telas": _telas_limpas(payload.get("telas")),
            "pedido_tipo": str(payload.get("pedido_tipo") or "")[:30],
            "disparado_em": str(payload.get("disparado_em") or "")[:30],
            "etapa_em": datetime.now().isoformat(timespec="seconds"),
            "em": datetime.now().isoformat(timespec="seconds"),
        }
        if (estado == "pronta"
                or (estado == "produzindo" and str(criacao.get("legenda") or "").strip())) \
                and instagram_intel is not None:
            pubs = _ig_marca_publicados(marca, criacoes=dados.get(marca, []))
            achado = instagram_intel.procurar_repetida(criacao, pubs)
            if achado:
                pub = achado.get("publicacao") or {}
                quando = instagram_intel.data_curta(pub.get("quando"))
                titulo_pub = (pub.get("titulo") or pub.get("primeira") or "")[:140]
                link = pub.get("link") or ""
                raise CriacaoRepetida(
                    "Peça repetida: " + achado["motivo"] + " no Instagram"
                    + ((" em " + quando) if quando else "")
                    + ((" — \"" + titulo_pub + "\"") if titulo_pub else "")
                    + ((" (" + link + ")") if link else "")
                    + ". Escolha outro assunto ou ângulo que ainda não foi "
                      "divulgado e registre de novo.", pub, achado.get("motivo") or "")
        lista = [c for c in dados[marca] if c.get("id") != cid]
        lista.insert(0, criacao)
        dados[marca] = lista[:40]
        _gravar_criacoes(dados)
    return criacao


_DESIGN_CAMPOS = ("layout", "posicao", "tamanho", "destaque", "assinatura")

def _design_limpo(design):
    if not isinstance(design, dict):
        return {}
    return {k: str(design.get(k) or "")[:40] for k in _DESIGN_CAMPOS
            if str(design.get(k) or "").strip()}

def _num(valor, minimo, maximo, padrao):
    try:
        return max(minimo, min(maximo, int(float(valor))))
    except (TypeError, ValueError):
        return padrao

def _telas_limpas(telas):
    """Editor completo (Victor, 15/12): cada tela guarda os textos e o
    enquadramento que aparecem nela, pra ele editar tudo no app."""
    out = []
    for t in (telas or [])[:10]:
        if not isinstance(t, dict):
            continue
        foto = str(t.get("foto") or "").strip().rsplit("/", 1)[-1]
        if not re.match(r"^[A-Za-z0-9._-]+$", foto):
            foto = ""
        out.append({
            "chamada": str(t.get("chamada") or "")[:300],
            "selo": str(t.get("selo") or "")[:80],
            "titulo": str(t.get("titulo") or "")[:300],
            "apoio": str(t.get("apoio") or "")[:600],
            "numero": str(t.get("numero") or "")[:60],
            "ressalva": str(t.get("ressalva") or "")[:400],
            "foto": foto, "sem_foto": bool(t.get("sem_foto")),
            "altura": _num(t.get("altura"), 25, 85, 42),
            "respiro": _num(t.get("respiro"), 4, 14, 8),
            "zoom": _num(t.get("zoom"), 100, 200, 100),
            "foco_x": _num(t.get("foco_x"), 0, 100, 50),
            "foco_y": _num(t.get("foco_y"), 0, 100, 50),
            "layout": t.get("layout") if t.get("layout") in (
                "capa-tipografico", "faixa-solida", "dashboard", "tipografico",
                "papel-traco", "macro-papel", "respiro", "texto-traco") else "",
            "tamanho": t.get("tamanho") if t.get("tamanho") in ("P", "M", "G") else "M",
            "posicao": t.get("posicao") if t.get("posicao") in ("topo", "centro", "base") else "base",
        })
    return out

def aplicar_editor(payload):
    """Edição completa resolvida no app, sem produção: as telas
    renderizadas no painel (texto, altura, foto entre arquivos
    existentes, capa) entram como arquivos da peça, originais
    guardados pra voltar. Foto nova gerada pede produção, não aqui."""
    import base64
    marca = str(payload.get("marca") or "").lower()
    cid = str(payload.get("id") or "").strip()
    if marca not in _PREFIXO_MARCA or not cid:
        raise ValueError("Faltou a marca ou a criação.")
    imagens = payload.get("imagens_base64") or []
    if not isinstance(imagens, list) or not 1 <= len(imagens) <= 10:
        raise ValueError("O editor precisa de 1 a 10 telas renderizadas.")
    telas = _telas_limpas(payload.get("telas"))
    if len(telas) != len(imagens):
        raise ValueError("Telas e imagens do editor não batem.")
    SAIDAS_PAINEL.mkdir(parents=True, exist_ok=True)
    novos = []
    for i, bruto in enumerate(imagens, 1):
        bruto = str(bruto or "")
        if not bruto or len(bruto) > 3_500_000:
            raise ValueError("Imagem do editor vazia ou grande demais.")
        try:
            dados_img = base64.b64decode(bruto, validate=True)
        except Exception:
            raise ValueError("Imagem do editor inválida.")
        if dados_img[:3] == b"\xff\xd8\xff":
            ext = ".jpg"
        elif dados_img[:8] == b"\x89PNG\r\n\x1a\n":
            ext = ".png"
        else:
            raise ValueError("Imagem do editor precisa ser JPEG ou PNG.")
        nome = ("editor-" + marca + "-" + datetime.now().strftime("%Y%m%d%H%M%S")
                + "-" + uuid.uuid4().hex[:4] + "-" + str(i) + ext)
        (SAIDAS_PAINEL / nome).write_bytes(dados_img)
        novos.append({"nome": nome, "url": "/midia/" + nome, "video": False})
    with _CRIACOES_LOCK:
        dados = _ler_criacoes()
        alvo = next((c for c in dados[marca] if c.get("id") == cid), None)
        if alvo is None:
            raise ValueError("Essa criação não está na jornada desta marca.")
        if alvo.get("arquivos") and not alvo.get("arquivos_originais"):
            alvo["arquivos_originais"] = list(alvo["arquivos"])
            alvo["telas_originais"] = list(alvo.get("telas") or [])
        alvo["arquivos"] = novos
        alvo["telas"] = telas
        if isinstance(payload.get("design"), dict):
            alvo["design"] = _design_limpo(payload.get("design"))
        if str(payload.get("titulo") or "").strip():
            alvo["titulo"] = str(payload["titulo"]).strip()[:160]
        if payload.get("legenda") is not None:
            alvo["legenda"] = str(payload["legenda"])[:2200]
        frases = [str(f).strip()[:200] for f in (payload.get("frases") or [])
                  if str(f).strip()]
        if len(frases) == 3:
            alvo["frases"] = frases
            if alvo.get("frase") not in frases:
                alvo["frase"] = frases[0]
        alvo["decisao_em"] = datetime.now().isoformat(timespec="seconds")
        _gravar_criacoes(dados)
    return alvo

def aplicar_design(payload):
    """Design de apresentação resolvido no app, sem produção: a capa
    renderizada no painel entra como arquivo da peça, original guardado
    pra voltar. Só dentro da marca da peça."""
    import base64
    marca = str(payload.get("marca") or "").lower()
    cid = str(payload.get("id") or "").strip()
    if marca not in _PREFIXO_MARCA or not cid:
        raise ValueError("Faltou a marca ou a criação.")
    bruto = str(payload.get("imagem_base64") or "")
    if not bruto or len(bruto) > 3_500_000:
        raise ValueError("Imagem do design vazia ou grande demais.")
    try:
        dados_img = base64.b64decode(bruto, validate=True)
    except Exception:
        raise ValueError("Imagem do design inválida.")
    if dados_img[:3] == b"\xff\xd8\xff":
        ext = ".jpg"
    elif dados_img[:8] == b"\x89PNG\r\n\x1a\n":
        ext = ".png"
    else:
        raise ValueError("Imagem do design precisa ser JPEG ou PNG.")
    nome = ("design-" + marca + "-" + datetime.now().strftime("%Y%m%d%H%M%S")
            + "-" + uuid.uuid4().hex[:4] + ext)
    SAIDAS_PAINEL.mkdir(parents=True, exist_ok=True)
    (SAIDAS_PAINEL / nome).write_bytes(dados_img)
    with _CRIACOES_LOCK:
        dados = _ler_criacoes()
        alvo = next((c for c in dados[marca] if c.get("id") == cid), None)
        if alvo is None:
            raise ValueError("Essa criação não está na jornada desta marca.")
        arquivos = list(alvo.get("arquivos") or [])
        if arquivos and not alvo.get("arquivo_original"):
            alvo["arquivo_original"] = arquivos[0]
        novo = {"nome": nome, "url": "/midia/" + nome, "video": False}
        alvo["arquivos"] = [novo] + arquivos[1:]
        alvo["design"] = _design_limpo(payload.get("design"))
        layout = alvo["design"].get("layout") or ""
        if layout:
            combo = str(alvo.get("combo") or "")
            alvo["combo"] = (combo + " · design " + layout).strip(" ·")[:200]
        alvo["decisao_em"] = datetime.now().isoformat(timespec="seconds")
        _gravar_criacoes(dados)
    return alvo

def decisao_criacao(payload):
    """Decisão do Victor sobre uma criação, só dentro da marca dela."""
    marca = str(payload.get("marca") or "").lower()
    cid = str(payload.get("id") or "").strip()
    if marca not in _PREFIXO_MARCA or not cid:
        raise ValueError("Faltou a marca ou a criação.")
    with _CRIACOES_LOCK:
        dados = _ler_criacoes()
        alvo = next((c for c in dados[marca] if c.get("id") == cid), None)
        if alvo is None:
            raise ValueError("Essa criação não está na jornada desta marca.")
        acao = str(payload.get("acao") or "guardar").lower()
        if acao == "produzir":
            # Não gostei (entrevista guiada) ou troca de formato: registra
            # produção pedida na jornada da marca, peça atual intacta.
            tipo = str(payload.get("tipo") or "refacao").lower()
            pedido = str(payload.get("pedido") or "").strip()[:2000]
            if not pedido:
                raise ValueError("Produção pedida precisa do pedido montado.")
            ia = str(payload.get("ia") or "muse").lower()
            if ia not in IAS_PAINEL:
                raise ValueError("IA desconhecida.")
            variacao = _texto_variacao(marca, dados)
            if "Variação obrigatória" not in pedido:
                pedido = pedido + " " + variacao
            agora = datetime.now().isoformat(timespec="seconds")
            nova = dict(alvo)
            nova.update({
                "id": cid + "-" + tipo + "-" + datetime.now().strftime("%Y%m%d%H%M%S"),
                "estado": "produzindo",
                "titulo": ("Refazer: " if tipo == "refacao" else "Novo formato: ")
                          + str(alvo.get("titulo") or ""),
                "etapa": _etapa_da_ia(ia),
                "ia": ia, "dono": IAS_PAINEL[ia]["nome"],
                "onde": IAS_PAINEL[ia]["onde"],
                "disparado_em": agora, "etapa_em": agora,
                "detalhe": pedido, "variacao": variacao,
                "origem": "pedido do Victor no painel",
                "formato": str(payload.get("formato") or alvo.get("formato") or "")[:40],
                "estilo": str(payload.get("estilo") or alvo.get("estilo") or "")[:80],
                "assinatura": str(payload.get("assinatura") or alvo.get("assinatura") or "")[:80],
                "modelo_post": str(payload.get("modelo_post") or alvo.get("modelo_post") or "")[:80],
                "legenda": str(payload.get("legenda") or alvo.get("legenda") or "")[:2200],
                "arquivos": [], "link": "",
                "respostas": payload.get("respostas") or {},
                "pedido_tipo": tipo, "pedido_de": cid,
                "em": agora,
            })
            dados[marca].insert(0, nova)
            dados[marca] = dados[marca][:40]
            _gravar_criacoes(dados)
            if ia == "local":
                threading.Thread(target=_produzir_texto_local,
                                 args=(marca, nova["id"], pedido), daemon=True).start()
            return nova
        if acao == "design_original":
            if alvo.get("arquivos_originais"):
                alvo["arquivos"] = list(alvo.pop("arquivos_originais"))
                alvo["telas"] = list(alvo.pop("telas_originais", []) or [])
                alvo.pop("design", None)
            original = alvo.get("arquivo_original")
            if original:
                arquivos = list(alvo.get("arquivos") or [])
                alvo["arquivos"] = [original] + arquivos[1:]
                alvo.pop("arquivo_original", None)
                alvo.pop("design", None)
            alvo["decisao_em"] = datetime.now().isoformat(timespec="seconds")
            _gravar_criacoes(dados)
            return alvo
        if acao == "remover":
            dados[marca] = [c for c in dados[marca] if c.get("id") != cid]
            _gravar_criacoes(dados)
            return {"removida": cid, "marca": marca}
        if isinstance(payload.get("design"), dict):
            alvo["design"] = _design_limpo(payload.get("design"))
        if isinstance(payload.get("telas"), list):
            alvo["telas"] = _telas_limpas(payload.get("telas"))
        if str(payload.get("titulo") or "").strip():
            alvo["titulo"] = str(payload["titulo"]).strip()[:160]
        frases = [str(f).strip()[:200] for f in (payload.get("frases") or [])
                  if str(f).strip()]
        if len(frases) == 3:
            alvo["frases"] = frases
        for campo in ("legenda", "formato", "destino", "quando", "link", "frase",
                      "estilo", "assinatura", "modelo_post", "ia"):
            if payload.get(campo) is not None:
                alvo[campo] = str(payload.get(campo))[:2200]
        if acao == "agendar":
            # Agendar é escolha separada e explícita, com data e hora dele.
            bruto = str(payload.get("agendado_para") or "").strip()
            try:
                quando = datetime.fromisoformat(bruto.replace("Z", "+00:00"))
            except ValueError:
                raise ValueError("Escolha a data e a hora do agendamento.")
            if quando.tzinfo is not None:
                quando = quando.astimezone().replace(tzinfo=None)
            if quando <= datetime.now():
                raise ValueError("A data do agendamento precisa ser no futuro.")
            if alvo.get("estado") != "pronta":
                raise ValueError("Só peça pronta agenda.")
            if any(a.get("video") for a in (alvo.get("arquivos") or [])):
                raise ValueError("Vídeo sai pelo Instagram, pra pôr a música antes.")
            alvo["agendado_para"] = quando.isoformat(timespec="seconds")
            alvo["quando"] = "Agendar"
        elif acao == "cancelar_agendamento":
            alvo.pop("agendado_para", None)
            alvo["quando"] = ""
        elif acao == "publicada":
            alvo["estado"] = "publicada"
            alvo.pop("agendado_para", None)
        elif acao == "descartar":
            if alvo.get("estado") != "descartada":
                alvo["estado_anterior"] = alvo.get("estado") or "pronta"
            alvo["estado"] = "descartada"
        elif acao == "restaurar":
            # Material de produção cancelado volta para a fila de onde saiu;
            # peça pronta/descartada à mão volta para "pronta".
            anterior = alvo.pop("estado_anterior", None)
            alvo["estado"] = anterior if anterior in ("produzindo", "pronta", "publicada") else "pronta"
        alvo["decisao_em"] = datetime.now().isoformat(timespec="seconds")
        _gravar_criacoes(dados)
    return alvo

def _publicar_agendado(marca, criacao):
    """Publica uma peça agendada pelo caminho do proxy, conta da marca."""
    conta = {"viviomed": "viviomed", "rabisco": "vicmartellacci"}.get(marca)
    arquivos = [a for a in (criacao.get("arquivos") or []) if not a.get("video")]
    videos = [a for a in (criacao.get("arquivos") or []) if a.get("video")]
    if not conta or (not arquivos and not videos):
        raise RuntimeError("peça agendada sem imagem nem vídeo pra publicar")
    limite = "----acompanhador" + uuid.uuid4().hex
    corpo = b""
    if videos:
        nome = str(videos[0].get("nome") or "").rsplit("/", 1)[-1]
        if not re.match(r"^[A-Za-z0-9._-]+$", nome):
            raise RuntimeError("arquivo da peça agendada inválido")
        corpo += ("--" + limite + "\r\nContent-Disposition: form-data; "
                  'name="video"; filename="' + nome + '"\r\n'
                  "Content-Type: video/mp4\r\n\r\n").encode() + (SAIDAS_PAINEL / nome).read_bytes() + b"\r\n"
        if arquivos:
            nome_capa = str(arquivos[0].get("nome") or "").rsplit("/", 1)[-1]
            if re.match(r"^[A-Za-z0-9._-]+$", nome_capa):
                corpo += ("--" + limite + "\r\nContent-Disposition: form-data; "
                          'name="cover"; filename="' + nome_capa + '"\r\n'
                          "Content-Type: image/png\r\n\r\n").encode() + (SAIDAS_PAINEL / nome_capa).read_bytes() + b"\r\n"
        arquivos = []
    for i, a in enumerate(arquivos, 1):
        nome = str(a.get("nome") or "").rsplit("/", 1)[-1]
        if not re.match(r"^[A-Za-z0-9._-]+$", nome):
            raise RuntimeError("arquivo da peça agendada inválido")
        dados = (SAIDAS_PAINEL / nome).read_bytes()
        corpo += ("--" + limite + "\r\nContent-Disposition: form-data; "
                  'name="images"; filename="tela-' + str(i) + '.jpg"\r\n'
                  "Content-Type: image/jpeg\r\n\r\n").encode() + dados + b"\r\n"
    corpo += ("--" + limite + "\r\nContent-Disposition: form-data; "
              'name="caption"\r\n\r\n').encode()
    corpo += str(criacao.get("legenda") or "").encode("utf-8")
    corpo += ("\r\n--" + limite + "--\r\n").encode()
    status, _tipo, bruto = proxy_instagram(
        "POST", "/api/instagram/publish",
        {"X-TNT-Conta": conta,
         "Content-Type": "multipart/form-data; boundary=" + limite}, corpo)
    try:
        resposta = json.loads(bruto.decode("utf-8"))
    except Exception:
        resposta = {}
    if status >= 300 or not resposta.get("post_url"):
        raise RuntimeError(str(resposta.get("error") or resposta.get("erro")
                               or "o Instagram não confirmou a publicação")[:200])
    return resposta["post_url"]

def _vigia_agendados():
    """Agendamento explícito do Victor: na hora marcada, publica e marca.
    Falha não retenta sozinha, pra não duplicar; o motivo fica na peça."""
    while True:
        time.sleep(30)
        try:
            devidas = []
            with _CRIACOES_LOCK:
                dados = _ler_criacoes()
                mudou = False
                for marca, lista in dados.items():
                    for c in lista:
                        bruto = str(c.get("agendado_para") or "")
                        if c.get("estado") != "pronta" or not bruto:
                            continue
                        try:
                            quando = datetime.fromisoformat(bruto)
                        except ValueError:
                            continue
                        if quando <= datetime.now():
                            # reserva antes de publicar: restart no meio
                            # não publica de novo
                            c.pop("agendado_para", None)
                            c["etapa"] = "Publicando o agendamento…"
                            devidas.append((marca, dict(c)))
                            mudou = True
                if mudou:
                    _gravar_criacoes(dados)
            for marca, criacao in devidas:
                try:
                    link = _publicar_agendado(marca, criacao)
                    _atualizar_criacao(marca, criacao["id"], {
                        "estado": "publicada", "link": link, "etapa": "",
                        "quando": ""})
                except Exception as e:
                    _atualizar_criacao(marca, criacao["id"], {
                        "etapa": "Agendamento não saiu: " + str(e)[:180]
                                 + " Confira o feed antes de publicar de novo."})
        except Exception:
            pass

def _exigir_midia():
    if midia is None:
        raise RuntimeError("Mídia indisponível: midia_local.py não está ao lado do agente-local.py.")


# ------------------------------------------------- atualização sem atrito
# Regra do Victor: tudo que fazemos tem que refletir no app da mesa dele.
# O navegador nunca segura versão velha (Cache-Control: no-store), a tela
# pergunta a versão em /api/versao e recarrega sozinha quando ociosa, e o
# helper se reinicia sozinho quando o código muda no disco — sem launchctl
# manual a cada correção, sem derrubar job em andamento e sem loop.
ARQUIVOS_APP = ["index.html", "painel.html", "manifest.json",
                "midia_local.py", "agente-local.py", "poesia_papel.py"]
ARQUIVOS_CODIGO = ["agente-local.py", "midia_local.py", "conhecimento.py",
                   "poesia_papel.py", "workflows_marcas.py"]
# espera o arquivo parar de mudar (escrita de vários arquivos em sequência),
# o cliente coletar o resultado do último job e um respiro entre restarts
RESTART_ESTAVEL_S = 3
RESTART_COLETA_S = 8
RESTART_INTERVALO_MIN_S = 20


def _rotulo_atualizado(mtime, agora=None):
    quando = datetime.fromtimestamp(mtime)
    hoje = (agora or datetime.now()).date()
    dias = (hoje - quando.date()).days
    hora = quando.strftime("%H:%M")
    if dias == 0:
        return f"atualizado hoje {hora}"
    if dias == 1:
        return f"atualizado ontem {hora}"
    return f"atualizado {quando.strftime('%d/%m')} {hora}"


def versao_app(base=None, agora=None):
    """Versão barata do app: hash de nome+mtime+tamanho dos arquivos
    principais. Sem ler conteúdo. Muda se qualquer arquivo mudar."""
    base = Path(base) if base else Path(__file__).resolve().parent
    h = hashlib.sha256()
    arquivos, ultima = {}, 0.0
    for nome in ARQUIVOS_APP:
        try:
            st = (base / nome).stat()
            arquivos[nome] = datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds")
            ultima = max(ultima, st.st_mtime)
            h.update(f"{nome}:{st.st_mtime_ns}:{st.st_size}\n".encode())
        except OSError:
            arquivos[nome] = None
            h.update(f"{nome}:ausente\n".encode())
    return {"ok": True, "versao": h.hexdigest()[:12],
            "rotulo": _rotulo_atualizado(ultima, agora) if ultima else "sem arquivos do app",
            "atualizado_em": datetime.fromtimestamp(ultima).isoformat(timespec="seconds") if ultima else None,
            "arquivos": arquivos}


def _assinatura_codigo(base):
    base = Path(base)
    itens = []
    for nome in ARQUIVOS_CODIGO:
        try:
            st = (base / nome).stat()
            itens.append((nome, st.st_mtime_ns, st.st_size))
        except OSError:
            itens.append((nome, None, None))
    return tuple(itens)


def _codigo_valido(base):
    """Compila o código novo antes de reiniciar: arquivo quebrado não
    derruba o helper que está no ar."""
    base = Path(base)
    for nome in ARQUIVOS_CODIGO:
        caminho = base / nome
        if not caminho.is_file():
            continue
        try:
            compile(caminho.read_text(encoding="utf-8"), str(caminho), "exec")
        except Exception as e:
            return False, f"{nome}: {e}"
    return True, ""


def _decidir_restart(inicial, atual, *, agora, estavel_desde, jobs_rodando=0,
                     agente_rodando=False, ultimo_job_ts=0.0,
                     ultimo_restart_ts=0.0, assinatura_rejeitada=None):
    """Decisão pura do vigia: nada / esperar / reiniciar, com o motivo."""
    if atual == inicial:
        return "nada", "código igual ao que está rodando"
    if assinatura_rejeitada is not None and atual == assinatura_rejeitada:
        return "nada", "código novo quebrado já rejeitado; espero outra mudança"
    if agora - estavel_desde < RESTART_ESTAVEL_S:
        return "esperar", "arquivo ainda mudando"
    # Produção local pode levar muitos minutos (vídeo, carrossel). Trocar o
    # processo no meio perde o job inteiro; o código novo entra assim que a
    # fila terminar, sem prazo que force um restart destrutivo.
    if jobs_rodando or agente_rodando:
        return "esperar", "job em andamento"
    if ultimo_job_ts and agora - ultimo_job_ts < RESTART_COLETA_S:
        return "esperar", "cliente ainda coletando o resultado do job"
    if ultimo_restart_ts and agora - ultimo_restart_ts < RESTART_INTERVALO_MIN_S:
        return "esperar", "restart recente demais (anti-loop)"
    return "reiniciar", "código mudou no disco"


def _estado_jobs():
    with _jobs_lock:
        rodando = sum(1 for j in _jobs.values() if j.get("status") == "rodando")
        ultimo = max([j.get("terminado_em_ts") or 0.0 for j in _jobs.values()] or [0.0])
    return rodando, ultimo


def _vigia_codigo(base, servidor=None, intervalo=2.0, exec_fn=None,
                  agora_fn=time.time, dormir=time.sleep, max_ciclos=None):
    """Vigia agente-local.py/midia_local.py e reinicia o processo com o
    código novo (os.execv, mesmo PID e mesmos argumentos). A assinatura
    inicial é a do código em execução: depois do restart ela bate com o
    disco e não há loop. Código quebrado é rejeitado e o helper segue."""
    base = Path(base)
    inicial = _assinatura_codigo(base)
    vista, estavel_desde, rejeitada = inicial, agora_fn(), None
    try:
        ultimo_restart = float(os.environ.get("EME_ULTIMO_RESTART") or 0)
    except ValueError:
        ultimo_restart = 0.0
    ciclos = 0
    while max_ciclos is None or ciclos < max_ciclos:
        dormir(intervalo)
        ciclos += 1
        try:
            atual = _assinatura_codigo(base)
            agora = agora_fn()
            if atual != vista:
                vista, estavel_desde = atual, agora
            rodando, ultimo_job = _estado_jobs()
            acao, motivo = _decidir_restart(
                inicial, atual, agora=agora, estavel_desde=estavel_desde,
                jobs_rodando=rodando,
                agente_rodando=bool(_agent_state.get("rodando")),
                ultimo_job_ts=ultimo_job, ultimo_restart_ts=ultimo_restart,
                assinatura_rejeitada=rejeitada)
            if acao != "reiniciar":
                continue
            valido, erro = _codigo_valido(base)
            if not valido:
                rejeitada = atual
                sys.stderr.write(f"[agente-local] código novo quebrado, sigo com o atual: {erro}\n")
                continue
            sys.stderr.write(f"[agente-local] {motivo}: reiniciando com o código novo\n")
            os.environ["EME_ULTIMO_RESTART"] = str(agora)
            ultimo_restart = agora  # se o exec falhar, a próxima tentativa respeita o intervalo
            # Sem shutdown antes: serve_forever voltando faria a thread
            # principal encerrar o processo antes do execv. O socket de
            # escuta do Python não é herdável (PEP 446), então ele fecha
            # no execv e a porta libera para o processo novo.
            script = str(base / "agente-local.py")
            (exec_fn or os.execv)(sys.executable,
                                  [sys.executable, script, *sys.argv[1:]])
            return True  # exec_fn de teste volta; o os.execv real não volta
        except Exception as e:
            sys.stderr.write(f"[agente-local] vigia de código falhou: {e}\n")
    return False


# ---------------------------------------------------------------- proxy Instagram
def _chave_salva():
    try:
        k = (Path.home() / ".config" / "paineis-ig" / "mcp.key").read_text(
            encoding="utf-8").strip()
    except OSError:
        return ""
    return k if re.match(r"^[A-Za-z0-9_-]{16,128}$", k) else ""

def proxy_instagram(method, path, headers, body, opener=None, timeout=None):
    """Repassa uma rota fixa do Instagram pro Worker e devolve
    (status, content_type, corpo). Corpo vai byte a byte (publish é
    multipart), cabeçalho da chave e content-type intactos. Erro do
    Worker volta como veio; falha de rede vira 502 em português."""
    rota = INSTAGRAM_ROTAS.get(path)
    if not rota or rota[0] != method:
        erro = "Essa rota do Instagram não existe aqui."
        return 404, "application/json; charset=utf-8", json.dumps(
            {"ok": False, "erro": erro, "error": erro},
            ensure_ascii=False).encode("utf-8")
    destino = rota[1]
    # conta de destino (VivioMed ou Rabisco): só os dois valores conhecidos
    # atravessam; qualquer outra coisa cai no padrão do Worker.
    conta = (headers or {}).get("X-TNT-Conta") or ""
    if conta in ("viviomed", "vicmartellacci"):
        destino += "?conta=" + conta
    cab = {"User-Agent": UA, "Accept": "application/json"}
    # Chave já salva no Mac (painéis/OpenBot): as duas contas conectam
    # sozinhas, sem o Victor colar nada em navegador nenhum. A chave nunca
    # sai daqui senão pro Worker, que é o destino dela.
    salva = _chave_salva()
    if salva:
        cab["Authorization"] = "Bearer " + salva
    for nome in ("Authorization", "Content-Type"):
        valor = (headers or {}).get(nome)
        if valor and nome not in cab:
            cab[nome] = valor
    req = urllib.request.Request(
        INSTAGRAM_WORKER_ORIGIN + destino,
        data=body if method == "POST" else None,
        headers=cab, method=method)
    abrir = opener or urllib.request.urlopen
    if timeout is None:
        timeout = PROXY_TIMEOUTS.get(destino.split("?")[0], PROXY_TIMEOUT)
    try:
        with abrir(req, timeout=timeout) as resp:
            return (resp.status,
                    resp.headers.get("Content-Type") or "application/json",
                    resp.read())
    except urllib.error.HTTPError as e:  # o Worker respondeu: repassa igual
        return (e.code,
                e.headers.get("Content-Type") or "application/json",
                e.read())
    except Exception:  # rede fora, timeout, DNS: mensagem clara, sem detalhe cru
        erro = ("Não consegui falar com o servidor do Instagram. "
                "Confira a rede e toque em Verificar de novo.")
        return 502, "application/json; charset=utf-8", json.dumps(
            {"ok": False, "erro": erro, "error": erro},
            ensure_ascii=False).encode("utf-8")


# ---------------------------------------------------------------- servidor
class Handler(SimpleHTTPRequestHandler):
    server_version = "VivioMedLocal/2.0"

    def log_message(self, fmt, *args):
        sys.stderr.write("[agente-local] " + (fmt % args) + "\n")

    # App da mesa do Victor: navegador nunca segura versão velha.
    # Vale para html/js/css servidos da pasta e para as respostas JSON.
    def send_response(self, code, message=None):
        self._sem_cache_enviado = False
        super().send_response(code, message)

    def end_headers(self):
        if not getattr(self, "_sem_cache_enviado", False):
            self.send_header("Cache-Control", "no-store")
            self.send_header("Pragma", "no-cache")
            self.send_header("Expires", "0")
            self._sem_cache_enviado = True
        super().end_headers()

    def _local_only(self):
        return self.client_address and self.client_address[0] in ("127.0.0.1", "::1")

    def _portao(self, path):
        """App só local (v1.16, sem acesso pelo celular): quem não é
        127.0.0.1/::1 recebe 403. O servidor nem escuta fora daqui."""
        if self._local_only():
            return True
        self._json(403, {"ok": False,
                         "erro": "Este app só abre no Mac do Victor."})
        return False

    def _html(self, code, texto):
        body = texto.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code, payload, cookie=None):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        # CORS só da própria origem local, nunca *
        origem = self.headers.get("Origin") or ""
        host = self.headers.get("Host") or ""
        if origem in (f"http://{host}", f"https://{host}"):
            self.send_header("Access-Control-Allow-Origin", origem)
        else:
            self.send_header("Access-Control-Allow-Origin", "http://127.0.0.1:8765")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(body)

    def _servir_midia(self, nome):
        nome = urllib.parse.unquote(nome)
        if midia is None or not re.match(r"^[A-Za-z0-9._-]+$", nome):
            return self._json(404, {"ok": False, "erro": "Arquivo de mídia não encontrado."})
        arquivo = (midia.SAIDAS / nome).resolve()
        if midia.SAIDAS.resolve() not in arquivo.parents or not arquivo.is_file():
            return self._json(404, {"ok": False, "erro": "Arquivo de mídia não encontrado."})
        tipos = {".mp4": "video/mp4", ".png": "image/png", ".jpg": "image/jpeg",
                 ".jpeg": "image/jpeg", ".webp": "image/webp"}
        st = arquivo.stat()
        tamanho = st.st_size
        etag = f'"{st.st_mtime_ns:x}-{st.st_size:x}"'
        # Revalidação barata para o painel (a mesma peça é aberta no card e
        # de novo na mesa de aprovação). O arquivo só muda quando outro
        # nome é gerado, então o ETag/mtime é seguro.
        if (not self.headers.get("Range")
                and self.headers.get("If-None-Match") == etag):
            self.send_response(304)
            self.send_header("ETag", etag)
            self.send_header("Cache-Control", "private, max-age=300")
            self.end_headers()
            return
        inicio, fim, codigo = 0, tamanho - 1, 200
        faixa = self.headers.get("Range") or ""
        m = re.match(r"bytes=(\d*)-(\d*)$", faixa)
        if m and (m.group(1) or m.group(2)):
            inicio = int(m.group(1)) if m.group(1) else 0
            fim = int(m.group(2)) if m.group(2) else tamanho - 1
            fim = min(fim, tamanho - 1)
            codigo = 206
        with arquivo.open("rb") as f:
            f.seek(inicio)
            dados = f.read(fim - inicio + 1)
        self.send_response(codigo)
        self.send_header("Content-Type", tipos.get(arquivo.suffix.lower(), "application/octet-stream"))
        self.send_header("Content-Length", str(len(dados)))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("ETag", etag)
        self.send_header("Cache-Control", "private, max-age=300")
        if codigo == 206:
            self.send_header("Content-Range", f"bytes {inicio}-{fim}/{tamanho}")
        self.end_headers()
        try:
            self.wfile.write(dados)
        except (BrokenPipeError, ConnectionResetError):
            # O WKWebView cancela range requests de vídeo o tempo todo; isso
            # é navegação normal, não erro do servidor. Sem traceback no log.
            pass

    def _proxy_instagram(self, method, path):
        body = b""
        if method == "POST":
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = -1
            if length < 0 or length > MAX_PROXY_BODY:
                erro = "Pedido grande demais para publicar. Tente com menos telas."
                return self._json(413, {"ok": False, "erro": erro, "error": erro})
            body = self.rfile.read(length) if length else b""
        headers = {nome: self.headers.get(nome)
                   for nome in ("Authorization", "Content-Type")}
        qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        headers["X-TNT-Conta"] = (qs.get("conta") or [""])[0]
        status, tipo, dados = proxy_instagram(method, path, headers, body)
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)
        # A leitura que o painel acabou de fazer também atualiza a memória
        # do servidor; uma publicação feita por fora dispara nova leitura.
        _ig_absorver_resposta(method, path, headers.get("X-TNT-Conta"), status, dados)

    def _proxy_ollama(self):
        """Chat do Ême: o helper repassa só esta rota fixa pro Ollama
        em 127.0.0.1:11434, com streaming."""
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length <= 0 or length > MAX_BODY:
            return self._json(400, {"ok": False, "erro": "Pedido vazio ou grande demais."})
        corpo = self.rfile.read(length)
        req = urllib.request.Request(
            "http://127.0.0.1:11434/api/chat", data=corpo,
            headers={"Content-Type": "application/json"}, method="POST")
        try:
            resp = urllib.request.urlopen(req, timeout=600)
        except Exception:
            return self._json(502, {"ok": False, "erro": "O modelo local não respondeu. Confira se o Ollama está aberto no Mac."})
        with resp:
            self.send_response(resp.status)
            self.send_header("Content-Type", resp.headers.get("Content-Type") or "application/x-ndjson")
            self.send_header("Connection", "close")
            self.end_headers()
            while True:
                pedaco = resp.read(8192)
                if not pedaco:
                    break
                self.wfile.write(pedaco)
                self.wfile.flush()
        self.close_connection = True

    def _proxy_splash(self):
        """Chat do Ême usando O MESMO modelo já ligado no Splash.

        O navegador não chama o Splash direto: quem ligou o Splash (app
        ou bots) define as origens liberadas, e a chamada direta quebra
        por CORS. O helper repassa servidor a servidor, com streaming,
        forçando o id do modelo que o Splash anuncia agora. Desligado
        de verdade continua erro honesto, sem religar nada."""
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length <= 0 or length > MAX_BODY:
            return self._json(400, {"ok": False, "erro": "Pedido vazio ou grande demais."})
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except Exception:
            return self._json(400, {"ok": False, "erro": "Pedido inválido."})
        estado = splash_status()
        if not estado.get("modelo_pronto"):
            return self._json(502, {"ok": False,
                                    "erro": "O modelo local está desligado no Splash."})
        payload["model"] = estado["modelo"]
        _SPLASH_ULTIMO_USO["em"] = time.time()
        # Texto espera a fila: se imagem/vídeo produz, aguarda aqui.
        _MOTOR_LOCK.acquire()
        _MOTOR_ESTADO.update({"ativo": "texto",
                              "desde": datetime.now().isoformat(timespec="seconds")})
        _motor_estado_gravar()
        req = urllib.request.Request(
            SPLASH_URL + "/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "User-Agent": UA},
            method="POST")
        try:
            resp = urllib.request.urlopen(req, timeout=600)
        except Exception:
            _MOTOR_ESTADO["ativo"] = None
            _motor_estado_gravar()
            _MOTOR_LOCK.release()
            return self._json(502, {"ok": False, "erro": "O modelo local não respondeu. Confira o Splash no Mac."})
        with resp:
            self.send_response(resp.status)
            self.send_header("Content-Type", resp.headers.get("Content-Type") or "text/event-stream")
            self.send_header("Connection", "close")
            self.end_headers()
            while True:
                pedaco = resp.read(8192)
                if not pedaco:
                    break
                self.wfile.write(pedaco)
                self.wfile.flush()
        _MOTOR_ESTADO["ativo"] = None
        _motor_estado_gravar()
        _MOTOR_LOCK.release()
        self.close_connection = True


    def _erro_openai(self, code, mensagem):
        return self._json(code, {"error": {"message": mensagem,
                                           "type": "splash_local",
                                           "code": "splash_indisponivel"}})

    def _ponte_openbot_modelos(self):
        # Listar não liga nada: o OpenBot pode conferir o provedor sem
        # carregar 24 GB. Quem liga é o primeiro pedido de texto.
        info = splash_status()
        return self._json(200, {
            "object": "list",
            "data": [{"id": SPLASH_MODEL, "object": "model",
                      "owned_by": "splash-local",
                      "context_window": SPLASH_CONTEXTO,
                      "max_output": SPLASH_SAIDA_MAX,
                      "pronto_agora": bool(info.get("modelo_pronto"))}]})

    def _auditar_pedido_ponte(self, payload, total_bytes):
        """Auditoria de tamanho do prompt-base (Victor, 15/12/2026):
        registra só tamanhos, nunca conteúdo, em ponte-pedidos.jsonl.
        Separa sistema, ferramentas e histórico pra saber onde o
        contexto de 64K está indo em cada pedido real de agente."""
        try:
            msgs = payload.get("messages") or []
            def kb(x):
                return round(len(json.dumps(x, ensure_ascii=False).encode("utf-8")) / 1024, 1)
            sistema = [m for m in msgs if m.get("role") == "system"]
            resto = [m for m in msgs if m.get("role") != "system"]
            ferramentas = payload.get("tools") or []
            registro = {
                "em": datetime.now().isoformat(timespec="seconds"),
                "total_kb": round(total_bytes / 1024, 1),
                "sistema_kb": kb(sistema), "sistema_msgs": len(sistema),
                "ferramentas_qtd": len(ferramentas),
                "ferramentas_kb": kb(ferramentas),
                "historico_kb": kb(resto), "historico_msgs": len(resto),
                "maior_msg_kb": max([kb(m) for m in msgs] or [0]),
            }
            # Amostra do sistema pra dissecar os 64 KB (15/12/2026):
            # grava uma vez por tamanho distinto, só no Mac do Victor.
            if sistema and registro["sistema_kb"] > 10:
                amostra = Path.home() / "IA-Local" / "logs" / f"sistema-amostra-{int(registro['sistema_kb'])}kb.md"
                if not amostra.exists():
                    texto = "\n\n".join(str(m.get("content") or "") for m in sistema)
                    amostra.write_text(texto, encoding="utf-8")
            log = Path.home() / "IA-Local" / "logs" / "ponte-pedidos.jsonl"
            log.parent.mkdir(parents=True, exist_ok=True)
            with log.open("a", encoding="utf-8") as f:
                f.write(json.dumps(registro, ensure_ascii=False) + "\n")
        except Exception:
            pass

    def _ponte_openbot_chat(self):
        """OpenAI-compatível pro OpenBot: garante o Splash, repassa com
        streaming, mede o tempo e marca uso pro desligar ocioso."""
        inicio = time.time()
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length <= 0 or length > 16 * 1024 * 1024:
            return self._erro_openai(400, "Pedido vazio ou grande demais pro modelo local.")
        bruto = self.rfile.read(length)
        try:
            payload = json.loads(bruto.decode("utf-8"))
        except Exception:
            return self._erro_openai(400, "Pedido inválido pro modelo local.")
        stream = bool(payload.get("stream"))
        self._auditar_pedido_ponte(payload, length)
        try:
            info = garantir_splash_pronto()
        except RuntimeError as e:
            _splash_stats_registrar(time.time() - inicio, length, stream, False, e)
            return self._erro_openai(503, str(e))
        payload["model"] = info["modelo"]
        for campo in ("max_tokens", "max_completion_tokens"):
            try:
                if payload.get(campo) and int(payload[campo]) > SPLASH_SAIDA_MAX:
                    payload[campo] = SPLASH_SAIDA_MAX
            except Exception:
                payload.pop(campo, None)
        req = urllib.request.Request(
            SPLASH_URL + "/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "User-Agent": UA,
                     "Accept": self.headers.get("Accept") or "application/json"},
            method="POST")
        with _SPLASH_ATIVOS_LOCK:
            _SPLASH_ATIVOS["geracoes"] += 1
        _SPLASH_ULTIMO_USO["em"] = time.time()
        try:
            try:
                resp = urllib.request.urlopen(req, timeout=900)
            except urllib.error.HTTPError as e:
                corpo = e.read()
                _splash_stats_registrar(time.time() - inicio, length, stream,
                                        False, "Splash HTTP " + str(e.code))
                self.send_response(e.code)
                self.send_header("Content-Type",
                                 e.headers.get("Content-Type") or "application/json")
                self.send_header("Content-Length", str(len(corpo)))
                self.end_headers()
                self.wfile.write(corpo)
                return
            except Exception as e:
                _splash_stats_registrar(time.time() - inicio, length, stream, False, e)
                return self._erro_openai(
                    502, "O modelo local não respondeu. Ele religa sozinho no "
                         "próximo pedido; se repetir, confira o Splash no app.")
            with resp:
                self.send_response(resp.status)
                self.send_header("Content-Type",
                                 resp.headers.get("Content-Type") or "application/json")
                self.send_header("Connection", "close")
                self.end_headers()
                while True:
                    pedaco = resp.read(8192)
                    if not pedaco:
                        break
                    self.wfile.write(pedaco)
                    self.wfile.flush()
            _splash_stats_registrar(time.time() - inicio, length, stream, True)
        finally:
            with _SPLASH_ATIVOS_LOCK:
                _SPLASH_ATIVOS["geracoes"] = max(0, _SPLASH_ATIVOS["geracoes"] - 1)
            _SPLASH_ULTIMO_USO["em"] = time.time()
            self.close_connection = True

    def do_HEAD(self):
        path = urllib.parse.urlparse(self.path).path
        if not self._portao(path):
            return
        return super().do_HEAD()

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if not self._portao(path):
            return
        if path.startswith("/api/instagram/"):
            return self._proxy_instagram("GET", path)
        if path == "/api/versao":
            base = getattr(self, "directory", None) or str(Path(__file__).resolve().parent)
            return self._json(200, versao_app(base))
        if path == "/api/workflow/catalogo":
            if workflows is None:
                return self._json(502, {"ok": False, "erro": "Workflows das marcas indisponíveis neste Mac."})
            return self._json(200, {"ok": True, **workflows.catalogo()})
        if path == "/api/workflow/rabisco/aprendizado":
            import poesia_papel
            a = poesia_papel.carregar_aprendizado()
            return self._json(200, {"ok": True, "arquivo": str(poesia_papel.APRENDIZADO),
                                    "aprovadas": len(a["aprovadas"]), "cenas": a["cenas"],
                                    "estilos": a["estilos"], "ultimas": a["historico"][-5:],
                                    "receitas": {e: poesia_papel.estilo_efetivo(e, a) for e in poesia_papel.ESTILOS}})
        if path in ("/api/conhecimento/buscar", "/api/resumo-semana"):
            if conhecimento is None:
                return self._json(502, {"ok": False, "erro": "Base de conhecimento indisponível neste Mac."})
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if path.endswith("resumo-semana"):
                return self._json(200, conhecimento.resumo_semana())
            return self._json(200, conhecimento.buscar((qs.get("q") or [""])[0], (qs.get("marca") or [None])[0]))
        if path == "/api/conversa":
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            marca = (qs.get("marca") or [None])[0]
            return self._json(200, carregar_conversa(marca))
        if path == "/api/splash/status":
            info = splash_status()
            info["ocioso_desliga_min"] = SPLASH_OCIOSO_S // 60
            with _SPLASH_ATIVOS_LOCK:
                info["geracoes_ativas"] = _SPLASH_ATIVOS["geracoes"]
            return self._json(200, info)
        if path == "/api/splash/stats":
            with _SPLASH_ATIVOS_LOCK:
                return self._json(200, {"ok": True, "geracoes": list(_SPLASH_STATS),
                                        "ativas": _SPLASH_ATIVOS["geracoes"]})
        if path in ("/v1/models", "/api/openbot/v1/models"):
            return self._ponte_openbot_modelos()
        if path == "/api/consumo":
            return self._json(200, consumo_processos())
        if path == "/api/consumo-barra/instalar":
            # Compila e reinstala o indicador da barra de menus a partir do
            # fonte em ~/Projetos/consumo-barra. Rota fixa, sem comando livre.
            script = Path.home() / "Projetos/consumo-barra/instalar.sh"
            try:
                r = subprocess.run(["/bin/zsh", str(script)], capture_output=True,
                                   text=True, timeout=180)
                return self._json(200, {"ok": r.returncode == 0,
                                        "codigo": r.returncode,
                                        "saida": (r.stdout or "")[-2000:],
                                        "erro": (r.stderr or "")[-2000:]})
            except Exception as e:
                return self._json(502, {"ok": False, "erro": str(e)})
        if path == "/api/metrics":
            try:
                return self._json(200, metricas_sistema())
            except Exception as e:
                return self._json(502, {"ok": False, "erro": str(e) or "Não consegui ler as métricas."})
        if path in ("/api/agente/status", "/api/agente/memoria"):
            if path.endswith("/status"):
                return self._json(200, status_agente())
            mem = carregar_memoria()
            return self._json(200, {"ok": True, "memoria": {
                "ultimo_tipo": mem.get("ultimo_tipo"),
                "proximo_tipo": proximo_tipo(mem),
                "preferencias": mem.get("preferencias") or [],
                "aprovados": len(mem.get("aprovados") or []),
                "rejeitados": (mem.get("rejeitados") or [])[-5:],
            }})
        if path == "/api/motores/status":
            return self._json(200, motores_status())
        if path == "/api/midia/video/status":
            _exigir_midia()
            motor = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).get("motor", ["ltx"])[0]
            return self._json(200, midia.status_video_animado(motor=motor))
        if path == "/api/midia/status" or path.startswith("/api/midia/job/"):
            if path == "/api/midia/status":
                return self._json(200, midia_status())
            job = _jobs.get(path.rsplit("/", 1)[-1])
            if not job:
                return self._json(404, {"ok": False, "erro": "Esse trabalho de mídia não existe mais."})
            return self._json(200, {"ok": True, **job})
        if path == "/api/painel/estado":
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            return self._json(200, painel_estado((q.get("marca") or ["rabisco"])[0]))
        if path == "/api/painel/publicadas":
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            try:
                return self._json(200, painel_publicadas((q.get("marca") or ["rabisco"])[0]))
            except ValueError as e:
                return self._json(400, {"ok": False, "erro": str(e)})
        if path.startswith("/midia/"):
            return self._servir_midia(path[len("/midia/"):])
        if path == "/api/status":
            return self._json(200, {"ok": True, "agente": "vivio-med-local",
                                    "versao": VERSAO_AJUDANTE, "endpoints": ENDPOINTS,
                                    "chave_instagram": bool(_chave_salva()),
                                    "iniciado_em": datetime.fromtimestamp(INICIADO_EM).isoformat(timespec="seconds"),
                                    "uptime_s": int(time.time() - INICIADO_EM),
                                    "ferramentas": ["buscar_web", "abrir_pagina", "buscar_fotos", "gerar_imagem_local", "gerar_reels"]})
        return super().do_GET()

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        if not self._portao(path):
            return
        if path == "/api/ollama/chat":
            return self._proxy_ollama()
        if path == "/api/splash/chat":
            return self._proxy_splash()
        if path in ("/v1/chat/completions", "/api/openbot/v1/chat/completions"):
            return self._ponte_openbot_chat()
        if path.startswith("/api/instagram/"):
            return self._proxy_instagram("POST", path)
        fila_match = re.match(r"^/api/agente/fila/([A-Za-z0-9_-]+)/(aprovar|rejeitar)$", path)
        cancelar_match = re.match(r"^/api/midia/job/([A-Za-z0-9_-]+)/cancelar$", path)
        if path not in ("/api/buscar", "/api/abrir", "/api/fotos",
                        "/api/midia/foto", "/api/midia/gerar-imagem", "/api/midia/editorial", "/api/midia/recorte", "/api/midia/magica",
                        "/api/midia/reels", "/api/midia/videos-recentes", "/api/midia/montagem-rabisco",
                        "/api/midia/video", "/api/midia/abrir-pasta",
                        "/api/midia/video/instalar-modelo", "/api/agente/rodar", "/api/agente/memoria", "/api/agente/config",
                        "/api/splash/start", "/api/splash/stop", "/api/motores/liberar-texto",
                        "/api/motores/ciclo-teste",
                        "/api/painel/escolha", "/api/painel/estado", "/api/painel/criacao", "/api/painel/pedido",
             "/api/painel/criacao/decisao", "/api/painel/design", "/api/painel/editor",
                        "/api/painel/sugerir",
                        "/api/workflow/rabisco", "/api/workflow/rabisco-reels",
                        "/api/workflow/rabisco/aprovar", "/api/workflow/viviomed",
                        "/api/conversa", "/api/conversa/limpar", "/api/conhecimento/registrar",
                        "/api/workflow/webdiet") and not fila_match and not cancelar_match:
            return self._json(404, {"ok": False, "codigo": "endpoint_desconhecido",
                                    "versao": VERSAO_AJUDANTE, "erro": "Endpoint desconhecido."})
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if length <= 0 or length > MAX_BODY:
                raise ValueError("Pedido vazio ou grande demais.")
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if cancelar_match:
                resultado = _cancelar_job(cancelar_match.group(1))
                if resultado is None:
                    return self._json(404, {"ok": False,
                                            "erro": "Esse trabalho de mídia não existe mais."})
                return self._json(200, resultado)
            if path == "/api/motores/liberar-texto":
                return self._json(200, {"ok": True, **descarregar_qwen()})
            elif path == "/api/motores/ciclo-teste":
                return self._json(200, ciclo_teste_motores())
            elif path == "/api/splash/start":
                result = iniciar_splash()
                return self._json(200 if result.get("ok") else 502, result)
            elif path == "/api/splash/stop":
                result = parar_splash()
                return self._json(200 if result.get("ok") else 409, result)
            elif path == "/api/conhecimento/registrar":
                if conhecimento is None:
                    return self._json(502, {"ok": False, "erro": "Base de conhecimento indisponível neste Mac."})
                result = conhecimento.registrar(payload.get("tipo"), payload.get("texto"),
                                                payload.get("motivo", ""), payload.get("marca", "viviomed"))
            elif path == "/api/buscar":
                result = buscar_web(payload.get("consulta"))
            elif path == "/api/abrir":
                result = abrir_pagina(payload.get("url"))
            elif path == "/api/fotos":
                result = buscar_fotos(payload.get("consulta"))
            elif path == "/api/midia/foto":
                _exigir_midia()
                if str(payload.get("marca") or "").lower() == "rabisco":
                    raise ValueError("Rabisco não busca foto de banco. O desenho nasce no papel, no Draw Things local.")
                cena = midia.cena_editorial(payload.get("texto") or "", payload.get("cena") or "",
                                            marca=payload.get("marca"))
                r = midia.buscar_fotos_pontuadas(cena, quantas=8)
                return self._json(200, {"ok": True, "cena": cena, **r})
            elif path == "/api/midia/gerar-imagem":
                _exigir_midia()
                prompt_pronto = bool(payload.get("prompt_pronto"))
                marca_req = str(payload.get("marca") or "").lower() or None
                cena = (str(payload.get("cena") or "").strip() if prompt_pronto or marca_req == "rabisco"
                        else midia.cena_editorial(payload.get("texto") or "", payload.get("cena") or "",
                                                  marca=marca_req))
                if marca_req == "rabisco" and not cena:
                    raise ValueError("Rabisco precisa da descrição do desenho (campo cena).")
                if prompt_pronto and not cena:
                    raise ValueError("Faltou o prompt da imagem.")
                formato = payload.get("formato") or "post"
                marca = str(payload.get("marca") or "").lower() or None
                preset_modelo = str(payload.get("preset_modelo") or "").lower() or None
                if preset_modelo and preset_modelo not in midia.PRESETS_MODELO:
                    raise ValueError("Preset de modelo inválido. Use: " + ", ".join(midia.PRESETS_MODELO) + ".")
                seed = payload.get("seed")
                sem_fallback = bool(payload.get("sem_fallback"))
                return self._json(200, _novo_job(lambda progresso=None: _job_imagem(
                    cena, formato, marca, preset_modelo, prompt_pronto, seed, sem_fallback, progresso)))
            elif path == "/api/midia/editorial":
                _exigir_midia()
                cena = str(payload.get("cena") or "").strip()
                if not cena:
                    raise ValueError("Faltou a cena da foto.")
                preset = str(payload.get("preset") or "retrato").lower()
                if preset not in midia.PRESETS_FOTO:
                    raise ValueError("Preset inválido. Use: " + ", ".join(midia.PRESETS_FOTO) + ".")
                formato = payload.get("formato") or "post"
                seed = payload.get("seed")
                return self._json(200, _novo_job(lambda progresso=None: _job_editorial(cena, preset, formato, seed, progresso)))
            elif path == "/api/midia/recorte":
                _exigir_midia()
                try:
                    r = midia.recortar_de_imagem(payload.get("foto_url"), payload.get("imagem"))
                except RuntimeError as e:  # sem sujeito claro: a tela segue normal, sem erro feio
                    return self._json(200, {"ok": False, "sem_sujeito": True, "erro": str(e)})
                return self._json(200, {"ok": True, **r})
            elif path == "/api/midia/magica":
                _exigir_midia()
                spec = payload.get("spec") or {}
                if not isinstance(spec, dict) or not spec.get("capa"):
                    raise ValueError("A mágica precisa do spec com capa.")
                cena = payload.get("cena") or spec.get("cena_foto") or ""
                formato = payload.get("formato") or ("story" if spec.get("formato") == "story" else "post")
                return self._json(200, _novo_job(lambda progresso=None: _job_magica(spec, cena, formato, progresso)))
            elif path == "/api/midia/reels":
                _exigir_midia()
                spec = payload.get("spec") or {}
                fotos = payload.get("fotos") or ([payload["foto"]] if payload.get("foto") else [])
                return self._json(200, _novo_job(lambda progresso=None: _job_reels(spec, fotos, payload, progresso)))
            elif path == "/api/midia/videos-recentes":
                return self._json(200, {"ok": True, "videos": midia.videos_recentes()})
            elif path == "/api/midia/montagem-rabisco":
                if not str(payload.get("frase") or payload.get("text") or "").strip():
                    raise ValueError("Falta a frase do Rabisco para montar o reel.")
                if not str(payload.get("video") or "").strip():
                    raise ValueError("Escolha o vídeo local (o clipe do LTX) para montar.")
                return self._json(200, _novo_job(lambda progresso=None: _job_montagem_rabisco(payload)))
            elif path == "/api/midia/video":
                _exigir_midia()
                # valida já na porta: roteiro vazio volta erro claro, sem job
                midia.validar_config_video(payload)
                return self._json(200, _novo_job(
                    lambda progresso=None, cancel_event=None:
                        _job_video(payload, progresso, cancel_event),
                    cancelavel=True, tipo="video"))
            elif path == "/api/midia/video/instalar-modelo":
                _exigir_midia()
                return self._json(200, _novo_job(
                    lambda progresso=None, cancel_event=None:
                        _job_instalar_modelo_video(payload, progresso, cancel_event),
                    cancelavel=True, tipo="instalar-modelo"))
            elif path == "/api/midia/abrir-pasta":
                _exigir_midia()
                midia.SAIDAS.mkdir(parents=True, exist_ok=True)
                subprocess.run(["/usr/bin/open", str(midia.SAIDAS)],
                               capture_output=True, timeout=20)
                return self._json(200, {"ok": True, "pasta": str(midia.SAIDAS)})
            elif path == "/api/conversa":
                return self._json(200, salvar_conversa(payload))
            elif path == "/api/conversa/limpar":
                return self._json(200, limpar_conversa(payload.get("marca")))
            elif path == "/api/workflow/rabisco/aprovar":
                import poesia_papel
                arquivo = str(payload.get("arquivo") or payload.get("nome") or "").strip()
                if not arquivo:
                    raise ValueError("Faltou o arquivo da peça aprovada.")
                r = poesia_papel.aprovar_peca(arquivo, payload.get("frase"), payload.get("nota") or "",
                                              payload.get("estilo") or None, payload.get("parametros") or None)
                ajuste = payload.get("ajuste")
                if isinstance(ajuste, dict) and r["aprovada"].get("estilo"):
                    poesia_papel.aprender_estilo(r["aprovada"]["estilo"], **ajuste)
                    r["receita"] = poesia_papel.estilo_efetivo(r["aprovada"]["estilo"])
                return self._json(200, r)
            elif path == "/api/painel/criacao":
                return self._json(200, {"ok": True, "criacao": registrar_criacao(payload)})
            elif path == "/api/painel/pedido":
                return self._json(200, {"ok": True, "criacao": novo_pedido(payload)})
            elif path == "/api/painel/criacao/decisao":
                return self._json(200, {"ok": True, "criacao": decisao_criacao(payload)})
            elif path == "/api/painel/design":
                return self._json(200, {"ok": True, "criacao": aplicar_design(payload)})
            elif path == "/api/painel/editor":
                return self._json(200, {"ok": True, "criacao": aplicar_editor(payload)})
            elif path == "/api/painel/sugerir":
                return self._json(200, {"ok": True, **sugerir_texto(payload)})
            elif path == "/api/painel/escolha":
                return self._json(200, {"ok": True, **salvar_escolha(
                    payload.get("marca"), payload.get("formato"), payload.get("destino"),
                    payload.get("quando"), payload.get("peca"),
                    payload.get("estilo"), payload.get("legenda"), payload.get("aprovado"))})
            elif path == "/api/workflow/rabisco-reels":
                _exigir_midia()
                if not str(payload.get("frase") or payload.get("text") or "").strip():
                    raise ValueError("Faltou a frase do Victor, exata.")
                if not str(payload.get("cena") or "").strip():
                    raise ValueError("Faltou a descrição do desenho do Rabisco.")
                return self._json(200, _novo_job(
                    lambda progresso=None: _job_rabisco_reels(payload, progresso),
                    tipo="workflow-rabisco-reels"))
            elif path.startswith("/api/workflow/"):
                if workflows is None:
                    raise ValueError("Workflows das marcas indisponíveis neste Mac.")
                marca = path.rsplit("/", 1)[-1]
                if marca == "rabisco":
                    frase = str(payload.get("frase") or "").strip()
                    if not frase:
                        raise ValueError("Faltou a frase do Victor, exata.")
                    conceito = payload.get("conceito") or None
                    estilo = str(payload.get("estilo") or "").strip() or None
                    cena = str(payload.get("cena") or "").strip() or None
                    seed = payload.get("seed")
                    return self._json(200, _novo_job(
                        lambda progresso=None: _job_workflow_rabisco(
                            frase, conceito, estilo=estilo, cena=cena,
                            seed=seed, progresso=progresso),
                        tipo="workflow-rabisco"))
                cena = str(payload.get("cena") or "").strip()
                manchete = str(payload.get("manchete") or "").strip()
                if not cena or not manchete:
                    raise ValueError("Faltou cena ou manchete do cartão.")
                apoio = str(payload.get("apoio") or "")
                return self._json(200, _novo_job(
                    lambda progresso=None: _job_workflow_editorial(
                        marca, cena, manchete, apoio, progresso=progresso),
                    tipo="workflow-" + marca))
            elif path == "/api/agente/rodar":
                if _agent_state["rodando"]:
                    return self._json(200, {"ok": True, "rodando": True,
                                            "aviso": "O Ême já está preparando uma pauta."})
                threading.Thread(target=rodar_pauta_agora, daemon=True).start()
                return self._json(200, {"ok": True, "rodando": True,
                                        "aviso": "Ême buscando pauta agora, com foto e mídia. A proposta entra na fila de aprovação."})
            elif fila_match:
                decisao = "aprovar" if fila_match.group(2) == "aprovar" else "rejeitar"
                result = decidir_fila(fila_match.group(1), decisao, payload.get("motivo") or "")
                return self._json(200 if result.get("ok") else 404, result)
            elif path == "/api/agente/memoria":
                with _mem_lock:
                    mem = carregar_memoria()
                    if payload.get("preferencia"):
                        mem["preferencias"] = (mem["preferencias"] + [str(payload["preferencia"])[:300]])[-30:]
                    if payload.get("ultimo_tipo") in TIPOS:
                        mem["ultimo_tipo"] = payload["ultimo_tipo"]
                    salvar_memoria(mem)
                return self._json(200, {"ok": True, "preferencias": mem["preferencias"],
                                        "ultimo_tipo": mem.get("ultimo_tipo")})
            elif path == "/api/agente/config":
                with _mem_lock:
                    mem = carregar_memoria()
                    if "ligado" in payload:
                        mem["config"]["ligado"] = bool(payload["ligado"])
                    horarios = payload.get("horarios")
                    if isinstance(horarios, list):
                        mem["config"]["horarios"] = [
                            h for h in horarios
                            if isinstance(h, str) and re.match(r"^([01]\d|2[0-3]):[0-5]\d$", h)][:6]
                    salvar_memoria(mem)
                return self._json(200, status_agente())
            return self._json(200, {"ok": True, **result})
        except CriacaoRepetida as e:
            return self._json(409, {
                "ok": False, "duplicada": True, "erro": str(e),
                "motivo": getattr(e, "motivo", "") or "",
                "ja_publicado": getattr(e, "publicacao", {}) or {},
            })
        except ValueError as e:
            return self._json(400, {"ok": False, "erro": str(e)})
        except Exception as e:
            return self._json(502, {"ok": False, "erro": str(e) or "A ferramenta falhou agora. Tente de novo."})


def _vigia_jobs_rabisco():
    """Sobe o vigia de jobs Rabisco (~/IA-Local/jobs/watcher.py) junto do
    ajudante, com o Python do ComfyUI (tem Pillow). Se cair, religa."""
    watcher = Path.home() / "IA-Local" / "jobs" / "watcher.py"
    py = Path.home() / "IA-Local" / "comfyui" / ".venv" / "bin" / "python"
    while True:
        try:
            ja_tem = subprocess.run(["/usr/bin/pgrep", "-f", "IA-Local/jobs/watcher.py"],
                                    capture_output=True, text=True, timeout=5).stdout.strip()
            if watcher.is_file() and not ja_tem:
                subprocess.run([str(py if py.is_file() else sys.executable), str(watcher)],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass
        time.sleep(15)


# --- rotação do log: o launchd mantém ~/IA-Local/logs/eme-local.log aberto em
# O_APPEND, então renomear não adianta (o processo continuaria escrevendo no
# inode velho). Girar é copiar para .1 e zerar o original: as próximas linhas
# voltam a escrever do começo, sem buraco no arquivo.
LOG_ARQ = Path.home() / "IA-Local" / "logs" / "eme-local.log"
LOG_GIRO_BYTES = 8 * 1024 * 1024

def _girar_log(caminho=None, limite=None):
    """Copia o log para <nome>.1 e o zera quando passa do limite. Puro o
    suficiente para testar: caminho e limite são injetáveis."""
    caminho = Path(caminho or LOG_ARQ)
    limite = int(limite or LOG_GIRO_BYTES)
    try:
        if not caminho.is_file() or caminho.stat().st_size < limite:
            return False
        backup = caminho.with_name(caminho.name + ".1")
        tmp = str(backup) + ".tmp"
        with open(caminho, "rb") as fonte, open(tmp, "wb") as destino:
            shutil.copyfileobj(fonte, destino, 256 * 1024)
        os.replace(tmp, str(backup))
        with open(caminho, "r+b") as f:
            f.truncate(0)
        return True
    except OSError:
        return False

def _vigia_log():
    while True:
        time.sleep(300)
        if _girar_log():
            print("[agente-local] log girado: eme-local.log.1 guarda a geração anterior",
                  flush=True)


def main():
    ap = argparse.ArgumentParser(description="Ajudante local do chat VivioMed")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--directory", default=str(Path(__file__).resolve().parent))
    args = ap.parse_args()

    class BoundHandler(Handler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=args.directory, **kw)

    # Escuta só em 127.0.0.1 (v1.16: acesso pelo celular removido,
    # sem listener de rede, nunca 0.0.0.0).
    server = ThreadingHTTPServer(("127.0.0.1", args.port), BoundHandler)
    server.socket.set_inheritable(False)  # fecha no execv do restart automático
    codigo_base = Path(args.directory)
    if not (codigo_base / "agente-local.py").is_file():
        codigo_base = Path(__file__).resolve().parent
    threading.Thread(target=_vigia_codigo, args=(codigo_base, server),
                     daemon=True).start()
    threading.Thread(target=_agendador, daemon=True).start()
    threading.Thread(target=_vigia_agendados, daemon=True).start()
    threading.Thread(target=_vigia_jobs_rabisco, daemon=True).start()  # montagem/arte Rabisco local
    threading.Thread(target=_vigia_ociosidade_splash, daemon=True).start()
    threading.Thread(target=_vigia_comando_motores, daemon=True).start()
    threading.Thread(target=_ig_vigia, daemon=True).start()
    threading.Thread(target=_vigia_log, daemon=True).start()
    threading.Thread(target=_foto_consumo_inicial, daemon=True).start()
    print(f"Ême (VivioMed local) em http://127.0.0.1:{args.port}/ (app + ferramentas de busca)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
