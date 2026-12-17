#!/usr/bin/env python3
"""Testes do agente local: memória, fila, intercalação e loop com modelo simulado.
python3 tests/agente-local.test.py"""
import importlib.util
import json
import tempfile
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "agente", Path(__file__).resolve().parent.parent / "agente-local.py")
ag = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ag)

n = 0
def ok(cond, msg):
    global n
    assert cond, msg
    n += 1

ESTUDOS = [{
    "titulo": "Tirzepatide and lean mass preservation trial",
    "autores": "Silva A", "revista": "Obesity", "ano": "2026",
    "doi": "10.1000/teste", "resumo": "120 adults, lean mass preserved with training.",
}, {
    "titulo": "Sleep duration and weight study",
    "autores": "Costa B", "revista": "Sleep", "ano": "2026",
    "doi": "10.1000/sono", "resumo": "196 adults slept earlier.",
}]
WEB = {"resultados": [{"titulo": "Notícia GLP-1", "url": "https://exemplo.com/n", "trecho": "novidade"}]}

with tempfile.TemporaryDirectory() as tmp:
    mem_path = Path(tmp) / "memoria.json"

    # memória nasce, escreve e relê
    mem = ag.carregar_memoria(mem_path)
    ok(mem["config"]["horarios"] == ["09:10", "15:00"], "horários padrão manhã e tarde")
    mem["preferencias"].append("manchete direta")
    ag.salvar_memoria(mem, mem_path)
    ok(ag.carregar_memoria(mem_path)["preferencias"] == ["manchete direta"], "memória persiste em JSON")

    # intercalação
    ok(ag.proximo_tipo(mem) == "carrossel", "sem histórico começa no carrossel")
    mem["ultimo_tipo"] = "carrossel"
    ag.salvar_memoria(mem, mem_path)
    ok(ag.proximo_tipo(mem) == "cartao", "depois do carrossel vem cartão")

    # loop completo com modelo simulado (resposta gravada)
    def modelo_simulado(mensagens):
        assert "ESTUDOS" in mensagens[1]["content"] or "Tirzepatide" in mensagens[1]["content"]
        return json.dumps({
            "manchete": "Treino protege a massa magra no GLP-1",
            "numero": "120 adultos",
            "fonte": "Obesity 2026 doi:10.1000/teste",
            "legenda": "Legenda pronta. Fonte: Obesity 2026.",
            "spec": {"tipo": "cartao", "tema": "viviomed", "handle": "@vivio.med",
                     "layout": "cartao", "swatch": "lima", "formato": "post",
                     "capa": {"tag": "Estudo · Obesity 2026",
                              "headline": "Treino protege a *massa magra*",
                              "sub": "120 adultos"},
                     "legenda": "Legenda pronta."},
        })

    FOTO = {"escolhida": {"titulo": "injection pen close up editorial",
                          "url": "https://img.exemplo/caneta.jpg", "nota": 88,
                          "banco": "openverse", "licenca": "CC0", "autor": "Ana"},
            "alternativas": [], "fotos": [{"url": "https://img.exemplo/caneta.jpg"}],
            "bancos": ["openverse"]}
    r = ag.rodar_pauta_agora(memoria_path=mem_path,
                             estudos_fn=lambda: ESTUDOS,
                             web_fn=lambda q: WEB,
                             modelo_fn=modelo_simulado,
                             notificar=False, fotos_fn=lambda q: FOTO)
    ok(r["ok"], f"rodada completa enfileira proposta: {r}")
    proposta = r["proposta"]
    ok(proposta["tipo"] == "cartao", "respeita a intercalação (último carrossel)")
    ok(proposta["link"].startswith("./#cartao?spec="), "link abre no app no tipo certo")
    ok(proposta["spec"].get("foto") == "https://img.exemplo/caneta.jpg",
       "proposta do Ême já vem com a foto injetada")
    st = ag.status_agente(mem_path)
    ok(len(st["fila"]) == 1 and st["proximo_tipo"] == "cartao", "status mostra fila e próximo tipo")

    # aprovar grava memória e gira a intercalação
    d = ag.decidir_fila(proposta["id"], "aprovar", memoria_path=mem_path)
    ok(d["ok"] and d["link"] == proposta["link"], "aprovar devolve o link da peça")
    mem2 = ag.carregar_memoria(mem_path)
    ok(mem2["ultimo_tipo"] == "cartao" and len(mem2["aprovados"]) == 1 and not mem2["fila"],
       "aprovação grava memória e limpa a fila")

    # rejeitar com motivo ensina preferência
    r2 = ag.rodar_pauta_agora(memoria_path=mem_path,
                              estudos_fn=lambda: ESTUDOS,
                              web_fn=lambda q: WEB,
                              modelo_fn=modelo_simulado,
                              notificar=False, fotos_fn=lambda q: FOTO,
                              reels_fn=lambda: {"arquivo": "/tmp/r.mp4", "nome": "r.mp4",
                                                "duracao": 13.0, "telas": 2,
                                                "resolucao": "1080x1920", "sem_musica": True,
                                                "fotos_distintas": 1, "aviso": ""})
    ok(r2["ok"] and r2["proposta"]["tipo"] == "reels", "próxima rodada intercala para Reels")
    ok(r2["proposta"]["midia"]["video"]["url"] == "/midia/r.mp4", "Reels pronto na fila do Ême")
    d2 = ag.decidir_fila(r2["proposta"]["id"], "rejeitar",
                         motivo="tema repetido demais", memoria_path=mem_path)
    mem3 = ag.carregar_memoria(mem_path)
    ok(d2["ok"] and mem3["rejeitados"][0]["motivo"] == "tema repetido demais", "rejeição grava o motivo")
    ok(any("tema repetido" in p for p in mem3["preferencias"]), "motivo vira preferência aprendida")

    # sem modelo, proposta determinística marcada, fila nunca muda
    r3 = ag.rodar_pauta_agora(memoria_path=mem_path,
                              estudos_fn=lambda: ESTUDOS,
                              web_fn=lambda q: WEB,
                              modelo_fn=lambda msgs: "não sei json",
                              notificar=False, fotos_fn=lambda q: FOTO)
    ok(r3["ok"] and r3["proposta"]["sem_modelo"], "fallback sem modelo é marcado")

# parsers de busca e página
bing = ('<li class="b_algo"><h2><a href="https://exemplo.com/a">Título <strong>forte</strong></a></h2>'
        '<p>Trecho do resultado</p></li>')
res = ag.parse_bing(bing)
ok(res and res[0]["url"] == "https://exemplo.com/a" and "forte" in res[0]["titulo"], "parse do Bing")
ex = ag.TextExtractor()
ex.feed("<html><head><title>Minha página</title><script>lixo()</script></head>"
        "<body><nav>menu</nav><p>" + "Texto legível da página com conteúdo de verdade. " * 3 + "</p></body></html>")
ok(ex.title.strip() == "Minha página" and "Texto legível" in ex.text() and "lixo" not in ex.text(),
   "extração de texto sem script/nav")
try:
    ag.abrir_pagina("http://127.0.0.1:8765/")
    ok(False, "abrir_pagina recusa endereço local")
except ValueError:
    ok(True, "abrir_pagina recusa endereço local")

# handshake de versão: página nova reconhece ajudante novo
ok(ag.VERSAO_AJUDANTE >= 2, "ajudante expõe versão com mídia")
ok(all(e in ag.ENDPOINTS for e in
       ("/api/midia/foto", "/api/midia/gerar-imagem", "/api/midia/reels")),
   "status lista os endpoints de mídia")
with tempfile.TemporaryDirectory() as tmp:
    st = ag.status_agente(Path(tmp) / "memoria.json")
    ok(st["versao"] == ag.VERSAO_AJUDANTE and "/api/midia/foto" in st["endpoints"],
       "status do agente carrega versão e endpoints")


# ---- marcas no agente: link segue a marca, rotina segue VivioMed
import base64 as _b64, json as _json
def _spec_do_link(link):
    return _json.loads(_b64.urlsafe_b64decode(link.split("spec=")[1] + "=="))
ok(_spec_do_link(ag._link_do_post("cartao", {"capa": {"headline": "x"}}))["tema"] == "viviomed",
   "link sem marca continua VivioMed (padrão)")
_wd = _spec_do_link(ag._link_do_post("cartao", {"capa": {"headline": "x"}, "tema": "viviomed"}, marca="webdiet"))
ok("tema" not in _wd and _wd["handle"] == "@webdiet.com.br" and _wd["swatch"] == "grafite",
   "link WebDiet troca tema, @ e variante")
_rb = ag._link_do_post("reels", {"text": "...que inicie o fim."}, marca="rabisco")
ok(_rb.startswith("./#texto?") and "theme=nanquim" in _rb and "inicie" in _rb,
   "link Rabisco abre no nanquim com a frase dele")
ok(all(e in ag.ENDPOINTS for e in ("/api/midia/videos-recentes", "/api/midia/montagem-rabisco")),
   "status lista montagem Rabisco e vídeos recentes")

print(f"agente-local tests OK ({n} checagens)")
