#!/usr/bin/env python3
"""Inteligência de publicados: feed atualizado, peça pronta que já está no
Instagram sai da fila, e proposta repetida não entra no acompanhador."""
import copy
import importlib.util
import json
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("agente", ROOT / "agente-local.py")
ag = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ag)

n = 0
def ok(cond, msg):
    global n
    assert cond, msg
    n += 1

# ---------- retrato das publicações reais do dia 17 (fixtures compactas)
PESO = ("Às vezes o caminho é apertar um pouco para seguir leve. 🤍\n\n"
        "37 pessoas, 8 semanas: tamanho parecido, força um pouco maior com peso pesado.")
FORCA = "Ganho pequeno, em 2 de 14 testes. O resto não mudou. 🤍"
CORACAO = "Um passo de hoje vale mais que dez planos de amanhã."
FEED = {"connected": True, "profile": {"username": "vivio.med", "media_count": 2},
        "media": [
            {"id": "p1", "caption": PESO,
             "timestamp": "2026-12-17T00:25:39+0000",
             "permalink": "https://www.instagram.com/p/DhB4uMJD3wI/",
             "media_type": "CAROUSEL_ALBUM"},
            {"id": "p2", "caption": FORCA + "\n\nFonte: teste.",
             "timestamp": "2026-12-15T15:07:32+0000",
             "permalink": "https://www.instagram.com/p/Dg-UDepDpTx/",
             "media_type": "CAROUSEL_ALBUM"},
        ]}
INSIGHTS = {"connected": True,
            "posts_insights": {"p1": {"reach": 100, "saved": 4, "shares": 1,
                                      "total_interactions": 10},
                               "p2": {"reach": 60, "saved": 2, "shares": 0,
                                      "total_interactions": 6}}}

CRIACOES = {
    "rabisco": [],
    "webdiet": [],
    "viviomed": [
        {"id": "peso", "estado": "pronta", "titulo": "Peso leve com manguito",
         "legenda": PESO, "frases": ["Leve na mão.", "O manguito aperta.", "Nem todo avanço pede mais peso."],
         "formato": "Carrossel", "em": "2026-12-16T21:20:34", "etapa_em": "2026-12-16T21:25:19",
         "agendado_para": "2026-12-17T08:00"},
        {"id": "forca-publicada", "estado": "publicada", "titulo": "Força e cognição depois dos 65",
         "legenda": FORCA, "link": "https://www.instagram.com/p/Dg-UDepDpTx/",
         "formato": "Carrossel", "em": "2026-12-15T14:05:55"},
        {"id": "coracao-sumiu", "estado": "publicada", "titulo": "Coração e exercício · Reel corrigido",
         "legenda": CORACAO, "link": "https://www.instagram.com/reel/Dg_Sm92PKaU/",
         "formato": "Reel", "em": "2026-12-15T21:14:00"},
        {"id": "nova-unica", "estado": "pronta", "titulo": "Agachar devagar em casa",
         "legenda": "Agachar devagar, com apoio da cadeira, já muda o dia de quem tem mais de 60. Estudo com 92 pessoas, 12 semanas.",
         "frases": ["Devagar também é treino.", "O apoio não diminui o músculo.", "Foi pouco, mas foi medido."],
         "formato": "Post", "em": "2026-12-16T20:00:00"},
        {"id": "velha", "estado": "descartada", "titulo": "Outra coisa",
         "legenda": "Texto antigo.", "frases": ["a", "b", "c"], "em": "2026-12-15T10:00:00"},
    ],
}

chave_original = ag._chave_salva
proxy_original = ag.proxy_instagram
ag._chave_salva = lambda: ""  # nada de rede nesta suíte

with tempfile.TemporaryDirectory() as tmp:
    ag.IG_CACHE_ARQ = Path(tmp) / "instagram-cache.json"
    ag.CRIACOES_ARQ = Path(tmp) / "criacoes.json"
    ag._gravar_criacoes(copy.deepcopy(CRIACOES))
    ag._ig_gravar_feed("viviomed", FEED)

    ii = ag.instagram_intel
    pubs = ii.listar_publicados(FEED, CRIACOES["viviomed"])
    ok(any(p.get("titulo") == "Força e cognição depois dos 65"
           and not p.get("fora_do_feed") for p in pubs),
       "título local é juntado ao post igual do feed")
    ok(any(p.get("fora_do_feed") and "Coração e exercício" in (p.get("titulo") or "")
           for p in pubs),
       "peça local fora do feed continua sabida como já divulgada")
    achado = ii.procurar_repetida(CRIACOES["viviomed"][0], pubs)
    ok(achado and achado["tipo"] == "legenda" and achado["score"] == 1.0,
       "legenda idêntica à publicada é repetida")
    ok(ii.procurar_repetida(CRIACOES["viviomed"][3], pubs) is None,
       "assunto novo não é barrado por semelhança fraca")

    # Feed atual publicado por fora tira a "Peso leve" das prontas.
    mudancas = ag._ig_reconciliar("viviomed")
    dados = json.loads(ag.CRIACOES_ARQ.read_text())
    peso = next(c for c in dados["viviomed"] if c["id"] == "peso")
    ok([m["id"] for m in mudancas] == ["peso"], "reconciliação marca só a pronta já publicada")
    ok(peso["estado"] == "publicada" and peso["link"].endswith("DhB4uMJD3wI/"),
       "pronta publicada por fora vira publicada com o link do post")
    ok(peso.get("publicada_detectada_em") and "agendado_para" not in peso,
       "reconciliar registra a detecção e evita agendamento duplicado")
    ok(next(c for c in dados["viviomed"] if c["id"] == "nova-unica")["estado"] == "pronta",
       "criação inédita continua pronta")

    # O título local "Peso leve..." foi incorporado ao post: nova peça igual
    # por legenda ou título não entra.
    try:
        ag.registrar_criacao({"marca": "viviomed", "estado": "pronta",
                              "titulo": "Peso leve com manguito", "legenda": PESO,
                              "frases": ["a", "b", "c"]})
        repetiu = False
    except ag.CriacaoRepetida as e:
        repetiu = True
        ok("Peça repetida" in str(e) and "DhB4uMJD3wI" in str(e),
           "erro de peça repetida aponta o post que já está no ar")
    ok(repetiu, "registrar legenda já publicada é recusado")

    nova = ag.registrar_criacao({
        "marca": "viviomed", "estado": "pronta", "titulo": "Caminhar depois do jantar",
        "legenda": "Caminhar 15 minutos depois do jantar foi associado a menos picos de glicose em um estudo pequeno, com adultos acima dos 60.",
        "frases": ["A caminhada começa depois da louça.", "Pouco tempo, efeito medido.",
                   "O estudo é pequeno; a ideia é simples."]})
    ok(nova["estado"] == "pronta" and nova["id"] != "peso",
       "peça inédita passa pelo registro")
    ok(ag.painel_estado("viviomed")["resumo"]["pronta"] >= 2,
       "estado do painel não conta duas vezes a peça repetida")

    # Pedido em produção ainda sem legenda não é "publicado" só pelo título;
    # a mesma peneira vale quando a peça chegar pronta.
    refacao = ag.registrar_criacao({
        "marca": "viviomed", "estado": "produzindo",
        "titulo": "Refazer: Peso leve com manguito", "ia": "muse", "dono": "Muse"})
    ok(refacao["estado"] == "produzindo",
       "pedido em produção sem legenda não é confundido com peça publicada")
    ag._ig_reconciliar("viviomed")
    ok(next(c for c in ag._ler_criacoes()["viviomed"]
            if c["id"] == refacao["id"])["estado"] == "produzindo",
       "reconciliação não converte pedido sem legenda em publicada")

    # Prompt de todo pedido (Muse e manuais) leva o que já foi publicado.
    texto = ag._texto_variacao("viviomed", ag._ler_criacoes())
    ok("Já publicados no Instagram" in texto and "Às vezes o caminho" in texto,
       "pedido novo carrega os publicados atuais para a IA")
    ok("Peso leve com manguito" in texto, "prompt leva o título da peça publicada")
    pedido = ag.novo_pedido({"marca": "viviomed", "ia": "grok", "tema": "Sono",
                             "tipo": "Post"})
    ok("Já publicados no Instagram" in pedido["detalhe"],
       "pedido registrado guarda a lista do que não repetir")

    # A sugestão de temas usa o mesmo feed e não é mais só a lista local.
    orig_pronto, orig_modelo = ag.garantir_splash_pronto, ag.chamar_modelo
    capturadas = []
    ag.garantir_splash_pronto = lambda *a, **k: {"ok": True, "modelo_pronto": True}
    def modelo_falso(msgs, timeout=240, reasoning=None, max_tokens=4096, thinking_budget=None):
        capturadas.append({"msgs": msgs, "reasoning": reasoning, "max_tokens": max_tokens})
        return '{"sugestoes": ["Sono e recuperação muscular", "Força sem academia", "Hidratação no calor"]}'
    ag.chamar_modelo = modelo_falso
    try:
        r = ag.sugerir_texto({"marca": "viviomed", "tipo": "tema", "contexto": ""})
        ok(len(r["sugestoes"]) == 3, "Sugerir temas aceita o tipo tema e devolve três")
        prompt_tema = capturadas[-1]["msgs"][1]["content"]
        ok("Já publicados no Instagram" in prompt_tema and "Às vezes o caminho" in prompt_tema,
           "Sugerir temas recebe os publicados do feed")
        ok(capturadas[-1]["reasoning"] == "none" and capturadas[-1]["max_tokens"] == 512,
           "Sugerir temas usa o caminho rápido")
    finally:
        ag.garantir_splash_pronto = orig_pronto
        ag.chamar_modelo = orig_modelo

    # Sincronização de fundo: busca feed+insights, guarda e reconcilia.
    ag._chave_salva = lambda: "teste"
    chamadas = []
    def proxy_falso(method, path, headers, body, opener=None, timeout=None):
        chamadas.append((method, path, headers.get("X-TNT-Conta"), timeout))
        if path == "/api/instagram/feed":
            return 200, "application/json", json.dumps(FEED).encode()
        if path == "/api/instagram/insights":
            return 200, "application/json", json.dumps(INSIGHTS).encode()
        return 404, "application/json", b'{"ok":false}'
    ag.proxy_instagram = proxy_falso
    try:
        sync = ag._ig_sincronizar("viviomed", incluir_insights=True, timeout=4.5)
    finally:
        ag.proxy_instagram = proxy_original
        ag._chave_salva = chave_original
    ok(sync.get("ok") and sync.get("insights"), "sincronização busca feed e insights")
    ok([x[3] for x in chamadas] == [4.5, 4.5]
       and [x[2] for x in chamadas] == ["viviomed", "viviomed"],
       "sincronização usa timeout curto e a conta certa")
    cache = ag._ig_cache_ler()["marcas"]["viviomed"]
    ok(cache.get("feed_ts", 0) > time.time() - 30 and cache.get("insights_ts", 0) > 0,
       "feed e insights ficam no cache com marca de tempo")
    api = ag.painel_publicadas("viviomed")
    ok(api["total"] >= 3 and any(p["fora_do_feed"] for p in api["publicados"]),
       "API de publicadas devolve atualizados e sinaliza os fora do feed")
    ok(api["melhores"] and api["melhores"][0]["alcance"] == 100,
       "API incluI os melhores alcances aprendidos dos insights")
    ok("Já publicados" in ag._texto_variacao("viviomed", ag._ler_criacoes()),
       "prompt usa feed recém-sincronizado")

    # Mesmo que o Graph devolva uma janela menor amanhã, o que já foi visto
    # continua sendo memória da conta (e não volta a ser proposto).
    sem_p1 = copy.deepcopy(FEED)
    sem_p1["media"] = [p for p in sem_p1["media"] if p["id"] != "p1"]
    ag._ig_gravar_feed("viviomed", sem_p1)
    ok(any(p.get("id") == "p1" for p in ag._ig_marca_publicados("viviomed")),
       "post antigo continua na memória quando sai da janela do feed")
    api_menor = ag.painel_publicadas("viviomed")
    antigo = next(p for p in api_menor["publicados"] if p.get("id") == "p1")
    ok(antigo["fora_do_feed"] is True and antigo["link"].endswith("DhB4uMJD3wI/"),
       "memória fora do feed atual aparece sinalizada na API")
    ag._ig_gravar_feed("viviomed", FEED)
    ok("Às vezes o caminho" in ag._texto_variacao("viviomed", ag._ler_criacoes()),
       "prompt continua evitando um post que saiu da janela")

    # A rota HTTP existe e o 409 explica o que já está publicado.
    class BoundHandler(ag.Handler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=tmp, **kw)
        def log_message(self, *a):
            pass
    servidor = ThreadingHTTPServer(("127.0.0.1", 0), BoundHandler)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    try:
        porta = servidor.server_address[1]
        with urllib.request.urlopen(
                f"http://127.0.0.1:{porta}/api/painel/publicadas?marca=viviomed",
                timeout=5) as r:
            api_http = json.loads(r.read())
        ok(api_http.get("ok") and api_http.get("total", 0) >= 3,
           "GET /api/painel/publicadas existe e responde")
        req = urllib.request.Request(
            f"http://127.0.0.1:{porta}/api/painel/criacao",
            data=json.dumps({"marca": "viviomed", "estado": "pronta",
                             "titulo": "Peso leve com manguito", "legenda": PESO,
                             "frases": ["a", "b", "c"]}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        try:
            urllib.request.urlopen(req, timeout=5)
            codigo, corpo = 0, {}
        except urllib.error.HTTPError as e:
            codigo = e.code
            corpo = json.loads(e.read())
        ok(codigo == 409 and corpo.get("duplicada") is True
           and corpo.get("ja_publicado", {}).get("link", "").endswith("DhB4uMJD3wI/"),
           "POST /api/painel/criacao devolve 409 com o post repetido")
    finally:
        servidor.shutdown()
        servidor.server_close()

print(f"instagram-intel: {n} checagens OK")
