#!/usr/bin/env python3
"""Inteligência de publicações do Instagram por marca.

Puro (sem rede, sem arquivo): recebe o feed/insights e as criações locais e
responde três perguntas:
1. o que já está publicado nesta conta?
2. esta criação nova repete uma publicação?
3. qual criação "pronta" na verdade já foi ao ar?

Usado pelo agente-local para alimentar os prompts das IAs, validar o que
elas propõem e reconciliar o estado da jornada.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import datetime
from difflib import SequenceMatcher

_PALAVRAS_VAZIAS = frozenset("""
a o as os um uma uns umas de do da dos das em no na nos nas por para pela
pelo pelas pelos com sem e ou que se nao mais menos muito muita muitos
muitas sua seu suas seus isso essa esse estas estes como quando onde ja foi
ser estar sao era foram ao aos aquele aquela aqueles aquelas ele ela eles
elas meu minha meus minhas seu sua nosso nossa nossos nossas teu tua te
voce voces nos the and for with of to in on at from by is are this that it
about as or an be been being how what why which who whose will can could
should would may might not no yes also just very so than then them they we
you your our its""".split())


def normalizar(texto):
    """Minúsculas, sem acento, sem links/hashtags/emoji/pontuação."""
    t = unicodedata.normalize("NFKD", str(texto or ""))
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    t = re.sub(r"https?://\S+|www\.\S+", " ", t)
    t = re.sub(r"[#@][\w_]+", " ", t)
    t = re.sub(r"[^a-z0-9]+", " ", t)
    return " ".join(t.split())


def primeira_linha(texto):
    for linha in str(texto or "").replace("\r", "\n").split("\n"):
        limpa = linha.strip()
        if limpa:
            return limpa
    return ""


def tokens(texto):
    return [w for w in normalizar(texto).split()
            if len(w) >= 4 and w not in _PALAVRAS_VAZIAS]


def similaridade(a, b):
    na, nb = normalizar(a), normalizar(b)
    if not na or not nb:
        return 0.0
    return SequenceMatcher(None, na, nb).ratio()


def _ts(valor):
    try:
        dt = datetime.fromisoformat(str(valor).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return 0.0
    return dt.timestamp()


def quando_local(valor):
    """Data/hora local do feed (UTC no Instagram) em ISO sem tz."""
    try:
        dt = datetime.fromisoformat(str(valor).replace("Z", "+00:00"))
        if dt.tzinfo is not None:
            dt = dt.astimezone()
        return dt.replace(tzinfo=None).isoformat(timespec="seconds")
    except (TypeError, ValueError):
        return str(valor or "")


def data_curta(valor):
    iso = quando_local(valor)
    try:
        return datetime.fromisoformat(iso).strftime("%d/%m")
    except ValueError:
        return ""


def publicados_do_feed(feed):
    """Normaliza feed do Worker -> lista de publicados (mais novo primeiro)."""
    out = []
    for p in ((feed or {}).get("media") or []):
        if not isinstance(p, dict):
            continue
        legenda = str(p.get("caption") or "")
        primeira = primeira_linha(legenda)
        if not primeira:
            continue
        out.append({
            "id": str(p.get("id") or ""),
            "primeira": primeira,
            "legenda": legenda,
            "titulo": "",
            "quando": str(p.get("timestamp") or ""),
            "ts": _ts(p.get("timestamp")),
            "link": str(p.get("permalink") or ""),
            "media_type": str(p.get("media_type") or ""),
            "origem": "instagram",
        })
    out.sort(key=lambda x: x.get("ts") or 0, reverse=True)
    return out


def publicados_locais(criacoes):
    """Peças que o painel já marca como publicadas (inclui as que saíram do feed)."""
    out = []
    for c in (criacoes or []):
        if not isinstance(c, dict) or c.get("estado") != "publicada":
            continue
        legenda = str(c.get("legenda") or "")
        primeira = primeira_linha(legenda)
        titulo = str(c.get("titulo") or "")
        if not (legenda or titulo):
            continue
        out.append({
            "id": "local:" + str(c.get("id") or ""),
            "local_id": str(c.get("id") or ""),
            "primeira": primeira,
            "legenda": legenda,
            "titulo": titulo,
            "quando": str(c.get("publicada_em") or c.get("em") or ""),
            "ts": _ts(c.get("em")),
            "link": str(c.get("link") or ""),
            "media_type": str(c.get("formato") or ""),
            "origem": "local",
        })
    return out


def _id_link(link):
    m = re.search(r"/(?:p|reel|reels|tv)/([A-Za-z0-9_-]+)", str(link or ""))
    return m.group(1) if m else ""


def _mesma_publicacao(local, feed_item):
    if _id_link(local.get("link")) and _id_link(local.get("link")) == _id_link(feed_item.get("link")):
        return True
    a, b = normalizar(primeira_linha(local.get("legenda"))), normalizar(primeira_linha(feed_item.get("legenda")))
    if a and b and (a == b or (len(min(a, b, key=len)) >= 24 and (a in b or b in a))):
        return True
    return False


def listar_publicados(feed, criacoes, limite=None):
    """Feed + peças publicadas locais, sem duplicar a mesma publicação.
    Devolve também as locais que não estão no feed atual (fora_do_feed)."""
    pubs = publicados_do_feed(feed)
    locais = publicados_locais(criacoes)
    for local in locais:
        alvo = next((p for p in pubs if _mesma_publicacao(local, p)), None)
        if alvo is not None:
            if local.get("titulo") and not alvo.get("titulo"):
                alvo["titulo"] = local["titulo"]
            if local.get("link") and not alvo.get("link"):
                alvo["link"] = local["link"]
            alvo["local_id"] = local.get("local_id") or alvo.get("local_id", "")
            alvo["origem"] = "instagram+local"
        else:
            local = dict(local)
            local["fora_do_feed"] = True
            pubs.append(local)
    pubs.sort(key=lambda x: x.get("ts") or 0, reverse=True)
    return pubs[:limite] if limite else pubs


def _contem_ou_igual(a, b, minimo=12):
    na, nb = normalizar(a), normalizar(b)
    if not na or not nb:
        return False
    if na == nb:
        return len(na) >= minimo
    menor, maior = (na, nb) if len(na) <= len(nb) else (nb, na)
    return len(menor) >= minimo and menor in maior


def procurar_repetida(criacao, publicados, usar_tema=False, usar_titulo=True):
    """Acha a publicação parecida com a criação (legenda/título/tema).
    Devolve {publicacao, tipo, score} ou None. Conservador: exige igualdade,
    contenção ou semelhança alta; mesmo assunto com ângulo novo não é bloqueado
    só por ser do mesmo assunto."""
    if not isinstance(criacao, dict):
        return None
    legenda = str(criacao.get("legenda") or "")
    prim = normalizar(primeira_linha(legenda))
    cheio = normalizar(legenda)
    titulo = str(criacao.get("titulo") or "")
    tema = str(criacao.get("tema") or "")
    melhor = None

    for pub in (publicados or []):
        pontos = []
        p_prim = normalizar(pub.get("primeira") or "")
        p_leg = normalizar(pub.get("legenda") or "")
        p_tit = normalizar(pub.get("titulo") or "")
        p_alvos = [x for x in (p_tit, p_prim) if x]

        if prim and p_prim:
            if len(prim) >= 16 and prim == p_prim:
                pontos.append((1.0, "legenda", "legenda idêntica"))
            elif len(prim) >= 24 and len(p_prim) >= 24 and (prim in p_prim or p_prim in prim):
                pontos.append((0.97, "legenda", "legenda contida na publicada"))
            else:
                r = SequenceMatcher(None, prim, p_prim).ratio()
                if len(prim) >= 30 and len(p_prim) >= 30 and r >= 0.92:
                    pontos.append((r, "legenda", "legenda quase idêntica"))
        if cheio and p_leg and len(cheio) >= 60:
            r = SequenceMatcher(None, cheio, p_leg).ratio()
            if r >= 0.96:
                pontos.append((r, "legenda", "legenda quase idêntica"))

        if usar_titulo and titulo:
            nt = normalizar(titulo)
            if len(nt) >= 8:
                for alvo in p_alvos:
                    if nt == alvo:
                        pontos.append((1.0, "titulo", "título já publicado"))
                    elif _contem_ou_igual(nt, alvo, 12):
                        pontos.append((0.96, "titulo", "título contido no publicado"))
                    else:
                        r = SequenceMatcher(None, nt, alvo).ratio()
                        if len(nt) >= 18 and len(alvo) >= 18 and r >= 0.92:
                            pontos.append((r, "titulo", "título quase idêntico"))
        if usar_tema and tema:
            ntema = normalizar(tema)
            if len(ntema) >= 12:
                for alvo in p_alvos:
                    if ntema == alvo:
                        pontos.append((0.99, "tema", "tema igual ao já publicado"))
                        break
        if pontos:
            score, tipo, motivo = max(pontos, key=lambda x: x[0])
            if melhor is None or score > melhor[0]:
                melhor = (score, tipo, motivo, pub)
    if melhor is None:
        return None
    score, tipo, motivo, pub = melhor
    return {"publicacao": pub, "tipo": tipo, "score": round(score, 3),
            "motivo": motivo}


def reconciliar(criacoes, publicados, agora=None):
    """Marca como publicada a criação ativa que já está no Instagram.
    Devolve a lista de mudanças. Muta as criações recebidas."""
    agora = agora or datetime.now().isoformat(timespec="seconds")
    mudancas = []
    for c in (criacoes or []):
        if not isinstance(c, dict) or c.get("estado") not in ("pronta", "produzindo"):
            continue
        # Sem legenda é só um pedido em produção; não dá para dizer que o
        # texto já foi publicado (o título pode ser só o tema da tarefa).
        if not str(c.get("legenda") or "").strip():
            continue
        achado = procurar_repetida(c, publicados)
        if not achado:
            continue
        pub = achado["publicacao"]
        antes = c.get("estado")
        c["estado"] = "publicada"
        if pub.get("link"):
            c["link"] = pub["link"]
        if pub.get("quando"):
            c["publicada_em"] = quando_local(pub["quando"])
        c["publicada_detectada_em"] = agora
        c["publicada_detectada_motivo"] = achado["motivo"]
        c["etapa"] = ""
        c["etapa_em"] = agora
        c["quando"] = ""
        c.pop("agendado_para", None)
        mudancas.append({"id": c.get("id"), "de": antes, "para": "publicada",
                         "titulo": c.get("titulo") or "",
                         "publicacao": pub.get("link") or "",
                         "motivo": achado["motivo"]})
    return mudancas


def melhores_posts(feed, insights, limite=3):
    """Posts com maior alcance segundo os insights, com legenda para o prompt."""
    media = {str(p.get("id") or ""): p for p in ((feed or {}).get("media") or [])
             if isinstance(p, dict)}
    metricas = (insights or {}).get("posts_insights") or {}
    itens = []
    for pid, m in metricas.items():
        if not isinstance(m, dict) or str(pid) not in media:
            continue
        p = media[str(pid)]
        legenda = str(p.get("caption") or "")
        if not legenda.strip():
            continue
        itens.append({
            "id": str(pid),
            "primeira": primeira_linha(legenda),
            "alcance": int(m.get("reach") or 0),
            "views": int(m.get("views") or 0),
            "salvos": int(m.get("saved") or 0),
            "compart": int(m.get("shares") or 0),
            "interacoes": int(m.get("total_interactions") or 0),
            "link": str(p.get("permalink") or ""),
        })
    itens.sort(key=lambda x: (x["alcance"], x["interacoes"], x["salvos"]), reverse=True)
    return itens[:limite]


def texto_publicados(publicados, limite=25, tam=150):
    """Linhas curtas para o prompt/agente, mais recentes primeiro."""
    linhas, vistos = [], set()
    for pub in (publicados or [])[:limite]:
        titulo = str(pub.get("titulo") or "").strip()
        primeira = str(pub.get("primeira") or "").strip()
        if titulo and primeira and normalizar(titulo) != normalizar(primeira):
            rotulo = titulo + " — " + primeira
        else:
            rotulo = titulo or primeira
        if not rotulo:
            continue
        chave = normalizar(rotulo)
        if chave in vistos:
            continue
        vistos.add(chave)
        data = data_curta(pub.get("quando"))
        linhas.append((data + ": " if data else "") + rotulo[:tam])
    return " | ".join(linhas)
