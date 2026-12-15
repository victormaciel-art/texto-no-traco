#!/usr/bin/env python3
"""Base de conhecimento local do Ême (RAG lexical BM25, sem nuvem).

Indexa documentos e aprendizados que já moram no Mac do Victor e devolve
os trechos certos antes de o modelo responder. Só biblioteca padrão.
"""
import json, math, re, unicodedata, urllib.parse, urllib.request
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

BASE = Path(__file__).resolve().parent
APRENDIZADOS = BASE / "aprendizados.jsonl"
SEED = BASE / "conhecimento-seed.md"

# Fonte unica de aprendizado (Victor, 2026-12-11): o contexto compartilhado
# dos bots do OpenBot entra aqui, entao o que os bots aprendem vale pro
# app e pro chat local sem copia manual.
FONTES = [
    (Path.home() / "OpenBot" / "Shared" / "CONTEXTO-ATUAL.md", "bots"),
    (Path.home() / "OpenBot" / "Shared" / "CONTEXTO-REFERENCIA.md", "bots-referencia"),
    (BASE / "WORKFLOWS-MARCAS.md", "workflows"),
    (BASE / "conhecimento-seed.md", "regras"),
    (BASE / "DESIGN-SYSTEM-VIVIOMED.md", "design"),
    (BASE / "memoria-conversa.md", "memoria"),
    (Path.home() / "IA-Local" / "projetos" / "PADRAO-AAA-LOCAL.md", "padrao"),
]

STOP = set("a o e de da do das dos em no na nos nas por pelo pela para pra com sem que um uma uns umas se ao aos as os é ser foi como mais muito ja nao sim ele ela isso esse essa este esta seu sua seus suas meu minha".split())

def _norm(s):
    s = unicodedata.normalize("NFKD", str(s or ""))
    return "".join(c for c in s if not unicodedata.combining(c)).lower()

def _tokens(s):
    return [t for t in re.findall(r"[a-z0-9][a-z0-9\-]{1,}", _norm(s)) if t not in STOP]

def _trechos(texto, fonte):
    out, atual, titulo = [], [], fonte
    for linha in str(texto or "").splitlines():
        if linha.startswith("#"):
            if atual:
                out.append({"fonte": fonte, "titulo": titulo, "texto": "\n".join(atual).strip()})
            titulo, atual = linha.strip("# ").strip() or fonte, [linha]
        else:
            atual.append(linha)
        if sum(len(x) for x in atual) > 1400:
            out.append({"fonte": fonte, "titulo": titulo, "texto": "\n".join(atual).strip()})
            atual = []
    if atual and "\n".join(atual).strip():
        out.append({"fonte": fonte, "titulo": titulo, "texto": "\n".join(atual).strip()})
    return [t for t in out if len(t["texto"]) > 40]

def _documentos():
    docs = []
    for caminho, fonte in FONTES:
        try:
            docs += _trechos(caminho.read_text(encoding="utf-8", errors="ignore"), fonte)
        except Exception:
            pass
    # memória do agente: propostas, aprovados, rejeitados, preferências
    for nome in ("agente-memoria.json", "memoria-agente.json"):
        p = BASE / nome
        if p.exists():
            try:
                mem = json.loads(p.read_text(encoding="utf-8"))
                for chave in ("pautas_propostas", "aprovados", "rejeitados", "preferencias"):
                    for item in mem.get(chave) or []:
                        texto = item if isinstance(item, str) else json.dumps(item, ensure_ascii=False)
                        docs.append({"fonte": "memoria-agente", "titulo": chave, "texto": chave + ": " + texto})
            except Exception:
                pass
    if APRENDIZADOS.exists():
        for linha in APRENDIZADOS.read_text(encoding="utf-8", errors="ignore").splitlines():
            try:
                r = json.loads(linha)
                docs.append({"fonte": "aprendizado", "titulo": r.get("tipo", "registro"),
                             "texto": " ".join(str(r.get(k, "")) for k in ("tipo", "marca", "texto", "motivo")).strip()})
            except Exception:
                pass
    return docs

def buscar(consulta, marca=None, limite=6):
    docs = _documentos()
    if not docs:
        return {"ok": True, "trechos": [], "total_documentos": 0}
    toks = [_tokens(d["titulo"] + " " + d["texto"]) for d in docs]
    df = Counter()
    for t in toks:
        df.update(set(t))
    media = sum(len(t) for t in toks) / max(1, len(toks))
    q = _tokens(consulta + " " + (marca or ""))
    pontuados = []
    for d, t in zip(docs, toks):
        freq = Counter(t)
        score = 0.0
        for termo in q:
            if termo not in freq:
                continue
            idf = math.log(1 + (len(docs) - df[termo] + 0.5) / (df[termo] + 0.5))
            tf = freq[termo]
            score += idf * tf * 2.2 / (tf + 1.2 * (0.25 + 0.75 * len(t) / max(1, media)))
        if marca and marca in _norm(d["texto"]):
            score *= 1.15
        if score > 0:
            pontuados.append((score, d))
    pontuados.sort(key=lambda x: -x[0])
    trechos = [{"fonte": d["fonte"], "titulo": d["titulo"], "texto": d["texto"][:900],
                "score": round(s, 2)} for s, d in pontuados[:limite]]
    return {"ok": True, "trechos": trechos, "total_documentos": len(docs)}

def contexto(consulta, marca=None):
    r = buscar(consulta, marca)
    if not r["trechos"]:
        return ""
    linhas = ["CONHECIMENTO LOCAL RECUPERADO (regras e aprendizados do Victor; obedeça antes de responder):"]
    for t in r["trechos"]:
        linhas.append("- [" + t["fonte"] + " · " + t["titulo"] + "] " + t["texto"].replace("\n", " ")[:700])
    return "\n".join(linhas)

def registrar(tipo, texto, motivo="", marca="viviomed"):
    registro = {"tipo": str(tipo or "registro")[:40], "marca": str(marca or "")[:20],
                "texto": str(texto or "")[:600], "motivo": str(motivo or "")[:400]}
    if not registro["texto"]:
        return {"ok": False, "erro": "Registro vazio."}
    with APRENDIZADOS.open("a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")
    return {"ok": True, "registro": registro}

TEMAS_SEMANA = [
    '"GLP-1" OR tirzepatide OR semaglutide OR retatrutide',
    'obesity AND (treatment OR weight loss)',
    'creatine OR protein AND (muscle OR sarcopenia)',
    'sleep AND (metabolic OR weight OR insulin)',
    'diabetes AND (remission OR cardiovascular)',
]

def resumo_semana(fetch_fn=None, dias=7):
    """Estudos fortes dos últimos N dias, Europe PMC direto, query limpa."""
    fim = date.today()
    inicio = fim - timedelta(days=dias)
    vistos, estudos = set(), []
    for tema in TEMAS_SEMANA:
        q = "TITLE_ABS:(%s) AND (FIRST_PDATE:[%s TO %s])" % (tema, inicio.isoformat(), fim.isoformat())
        url = ("https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=" +
               urllib.parse.quote(q) + "&format=json&pageSize=6&resultType=core&sort=FIRST_PDATE_D%20desc")
        try:
            if fetch_fn:
                payload = fetch_fn(url)
            else:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
                with urllib.request.urlopen(req, timeout=15) as resp:
                    payload = json.loads(resp.read().decode("utf-8", "ignore"))
        except Exception:
            continue
        for r in (payload.get("resultList") or {}).get("result") or []:
            titulo = (r.get("title") or "").strip()
            chave = _norm(titulo)[:80]
            if not titulo or chave in vistos:
                continue
            vistos.add(chave)
            estudos.append({
                "titulo": titulo,
                "revista": ((r.get("journalInfo") or {}).get("journal") or {}).get("title") or "",
                "ano": r.get("pubYear") or "",
                "doi": r.get("doi") or "",
                "data": r.get("firstPublicationDate") or "",
                "resumo": re.sub(r"<[^>]+>", "", r.get("abstractText") or "")[:700],
            })
    # fortes primeiro: com resumo e DOI, mais recentes
    estudos.sort(key=lambda e: (bool(e["resumo"]), bool(e["doi"]), e["data"]), reverse=True)
    if not estudos and dias < 30:
        return resumo_semana(fetch_fn=fetch_fn, dias=30)
    return {"ok": True, "dias": dias, "estudos": estudos[:8],
            "instrucao": "Resumo da semana: monte story com as manchetes mais fortes destes estudos, uma tela por manchete ou capa-resumo, foto local distinta, texto dentro dos limites. Não invente estudo fora desta lista."}
