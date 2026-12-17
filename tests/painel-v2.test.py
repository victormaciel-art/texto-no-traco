#!/usr/bin/env python3
"""Regressões da jornada v2.1 e do caminho rápido local: cancelar/restaurar
pedido, contadores, restart seguro, rota de sugestão e filho zumbi."""
import importlib.util
import json
import os
import subprocess
import tempfile
import threading
import time
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "agente", Path(__file__).resolve().parent.parent / "agente-local.py")
ag = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ag)

# Esta suíte isola a jornada num arquivo temporário e não deve falar com o
# Instagram real. A inteligência de publicados tem suíte própria.
ag.IG_CONTAS = {}
ag.IG_MARCA_POR_CONTA = {}

n = 0
def ok(cond, msg):
    global n
    assert cond, msg
    n += 1

with tempfile.TemporaryDirectory() as tmp:
    ag.CRIACOES_ARQ = Path(tmp) / "criacoes.json"

    # pedido em produção pode ser cancelado e devolvido à fila de onde saiu
    pedido = ag.registrar_criacao({
        "marca": "viviomed", "estado": "produzindo", "titulo": "Pedido teste",
        "ia": "muse", "dono": "Muse", "formato": "Post",
    })
    cancelado = ag.decisao_criacao({
        "marca": "viviomed", "id": pedido["id"], "acao": "descartar",
    })
    ok(cancelado["estado"] == "descartada", "cancelar tira da fila")
    ok(cancelado["estado_anterior"] == "produzindo", "guarda de onde o pedido saiu")
    estado = ag.painel_estado("viviomed")
    ok(estado["resumo"]["produzindo"] == 0, "contador de produção zera")
    ok(estado["resumo"]["descartada"] == 1, "contador de descartadas aparece")
    ok([c["id"] for c in estado["descartadas"]] == [pedido["id"]], "histórico lista o cancelado")
    ok(estado["criacoes"] == [], "criações ativas não mostram cancelada")

    restaurado = ag.decisao_criacao({
        "marca": "viviomed", "id": pedido["id"], "acao": "restaurar",
    })
    ok(restaurado["estado"] == "produzindo", "restaurar devolve para produção")
    ok("estado_anterior" not in restaurado, "restaurar limpa a origem")

    # peça pronta que veio de exemplos antigos (sem estado_anterior) volta pronta
    pronta = ag.registrar_criacao({
        "marca": "rabisco", "estado": "pronta", "titulo": "Pronta teste",
        "legenda": "legenda", "frases": ["um", "dois", "três"],
    })
    ag.decisao_criacao({"marca": "rabisco", "id": pronta["id"], "acao": "descartar"})
    volta = ag.decisao_criacao({"marca": "rabisco", "id": pronta["id"], "acao": "restaurar"})
    ok(volta["estado"] == "pronta", "peça pronta restaurada volta pronta")

# restart nunca mata job em andamento, mesmo depois de minutos
acao, motivo = ag._decidir_restart(
    ("a", 1), ("b", 2), agora=10000, estavel_desde=0,
    jobs_rodando=1, ultimo_job_ts=0, ultimo_restart_ts=0)
ok(acao == "esperar" and motivo == "job em andamento",
   "código novo espera o job local terminar")
acao, _ = ag._decidir_restart(
    ("a", 1), ("b", 2), agora=10000, estavel_desde=0,
    jobs_rodando=0, ultimo_job_ts=0, ultimo_restart_ts=0)
ok(acao == "reiniciar", "sem job, código novo reinicia")

# filho morto vira zumbi; o servidor precisa recolher para conseguir reler
# o PID do Splash e subir de novo depois (bug real de 16/12)
filho = subprocess.Popen(["/bin/sleep", "0.05"])
time.sleep(0.2)
ok(ag._recolher_splash_zumbi(filho.pid), "recolhe filho zumbi do Splash")
filho.returncode = 0  # já foi recolhido; evita aviso do Popen no GC

# cache da pasta de saídas: a listagem lateral de peças éCached por alguns
# segundos e continua trazendo só mídia da marca, em ordem de data
_saida_origem = ag.SAIDAS_PAINEL
with tempfile.TemporaryDirectory() as tmp:
    ag.SAIDAS_PAINEL = Path(tmp)
    ag._PECAS_CACHE["lista"] = None
    agora_ts = time.time()
    for nome, idade in [("rabisco-a.png", 300), ("rabisco-b.jpg", 100),
                        ("viviomed-c.mp4", 50), ("rabisco-nota.txt", 10)]:
        arq = Path(tmp) / nome
        arq.write_bytes(b"x")
        os.utime(arq, (agora_ts - idade, agora_ts - idade))
    pecas = ag._pecas_recentes("rabisco")
    ok([p["nome"] for p in pecas] == ["rabisco-b.jpg", "rabisco-a.png"],
       "listagem traz mídia da marca em ordem de data")
    ok(not any(p["nome"].endswith(".txt") for p in pecas), "só mídia entra na listagem")
    ok([p["nome"] for p in ag._pecas_recentes("viviomed")] == ["viviomed-c.mp4"],
       "cada marca vê só as suas peças")
    novo = Path(tmp) / "rabisco-novo.png"
    novo.write_bytes(b"x")
    os.utime(novo, (agora_ts + 10, agora_ts + 10))
    ok("rabisco-novo.png" not in [p["nome"] for p in ag._pecas_recentes("rabisco")],
       "dentro do TTL a listagem vem do cache")
ag.SAIDAS_PAINEL = _saida_origem
ag._PECAS_CACHE["lista"] = None

# rotação do log: acima do limite o conteúdo vai para .1 e o original zera
# (o launchd mantém O_APPEND); abaixo do limite nada acontece
with tempfile.TemporaryDirectory() as tmp:
    log = Path(tmp) / "eme-local.log"
    log.write_text("linha\n" * 100)
    ok(not ag._girar_log(log, limite=10**6), "log pequeno não gira")
    ok(ag._girar_log(log, limite=10), "log grande gira")
    ok((Path(tmp) / "eme-local.log.1").read_text() == "linha\n" * 100,
       "geração anterior fica no .1")
    ok(log.stat().st_size == 0, "log atual zera para o launchd continuar escrevendo")
    ok(not ag._girar_log(log, limite=10), "log zerado não gira de novo")

# a rota de sugestão está na lista de POST (o handler existia mas dava 404)
class BoundHandler(ag.Handler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=tempfile.gettempdir(), **kw)
    def log_message(self, *a):
        pass

origem = ag.sugerir_texto
ag.sugerir_texto = lambda payload: {"sugestoes": ["uma", "duas", "três"]}
server = ThreadingHTTPServer(("127.0.0.1", 0), BoundHandler)
threading.Thread(target=server.serve_forever, daemon=True).start()
try:
    porta = server.server_address[1]
    req = urllib.request.Request(
        f"http://127.0.0.1:{porta}/api/painel/sugerir",
        data=json.dumps({"marca": "rabisco", "tipo": "frases",
                         "contexto": "teste"}).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=5) as r:
        corpo = json.loads(r.read())
    ok(r.status == 200 and corpo["sugestoes"] == ["uma", "duas", "três"],
       "POST /api/painel/sugerir responde e não cai em 404")
finally:
    ag.sugerir_texto = origem
    server.shutdown()
    server.server_close()

print(f"painel-v2: {n} checagens OK")
