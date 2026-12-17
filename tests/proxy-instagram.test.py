#!/usr/bin/env python3
"""Proxy local do Instagram: repassa rota fixa pro Worker sem CORS,
corpo byte a byte, chave só no cabeçalho, erro em português.
python3 tests/proxy-instagram.test.py"""
import importlib.util
import io
import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "agente", Path(__file__).resolve().parent.parent / "agente-local.py")
ag = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ag)
# A chave deste Mac não pode vazar para o teste: aqui isolamos o caminho
# em que o navegador manda a própria chave.
ag._chave_salva = lambda: ""

n = 0
def ok(cond, msg):
    global n
    assert cond, msg
    n += 1
    print("ok -", msg)


class Resp:
    def __init__(self, status=200, body=b'{"connected":true}',
                 tipo="application/json; charset=utf-8"):
        self.status, self._body = status, body
        self.headers = {"Content-Type": tipo}
    def read(self):
        return self._body
    def __enter__(self):
        return self
    def __exit__(self, *a):
        return False


CHAVE = "chave-de-teste-123456"
capturado = {}

def opener_ok(req, timeout=None):
    capturado.update(url=req.full_url, method=req.get_method(),
                     headers=dict(req.header_items()), data=req.data,
                     timeout=timeout)
    return Resp()

# ---- GET status: método, URL fixa, chave no cabeçalho, sem corpo
st, tipo, corpo = ag.proxy_instagram(
    "GET", "/api/instagram/status",
    {"Authorization": "Bearer " + CHAVE}, b"", opener=opener_ok)
ok(st == 200 and json.loads(corpo)["connected"], "status repassado do Worker")
ok(capturado["url"] == ag.INSTAGRAM_WORKER_ORIGIN + "/instagram/status",
   "destino é a rota fixa do Worker")
ok(capturado["method"] == "GET" and capturado["data"] is None,
   "GET sem corpo")
ok(capturado["headers"].get("Authorization") == "Bearer " + CHAVE,
   "chave vai no cabeçalho, intacta")

# ---- POST publish: multipart byte a byte, content-type intacto
multipart = (b"--fronteira\r\nContent-Disposition: form-data; "
             b"name=\"images\"; filename=\"slide-01.jpg\"\r\n"
             b"Content-Type: image/jpeg\r\n\r\n\xff\xd8\xff\xe0bytes\x00\x01"
             b"\r\n--fronteira--\r\n")
st, tipo, corpo = ag.proxy_instagram(
    "POST", "/api/instagram/publish",
    {"Authorization": "Bearer " + CHAVE,
     "Content-Type": "multipart/form-data; boundary=fronteira"},
    multipart, opener=opener_ok)
ok(capturado["data"] == multipart, "multipart repassado byte a byte")
ok(capturado["headers"].get("Content-type") ==
   "multipart/form-data; boundary=fronteira", "content-type intacto")
ok(capturado["timeout"] == 290, "publish espera o carrossel inteiro (290 s), não corta aos 58")

# ---- chave guardada no Mac: o servidor usa a dele e não deixa o navegador
# sobrescrever; a conta conhecida viaja na query do Worker.
original = ag._chave_salva
ag._chave_salva = lambda: "chave-servidor-1234567890"
try:
    st, _, _ = ag.proxy_instagram(
        "GET", "/api/instagram/status",
        {"Authorization": "Bearer chave-do-navegador-999"}, b"",
        opener=opener_ok)
    ok(capturado["headers"].get("Authorization") == "Bearer chave-servidor-1234567890",
       "chave do Mac vence a chave do navegador")
finally:
    ag._chave_salva = original

# ---- erro do Worker volta como veio (401 do convite, por exemplo)
def opener_401(req, timeout=None):
    raise urllib.error.HTTPError(
        req.full_url, 401, "unauthorized",
        {"Content-Type": "application/json"},
        io.BytesIO(b'{"error":"convite invalido"}'))

st, tipo, corpo = ag.proxy_instagram(
    "GET", "/api/instagram/status",
    {"Authorization": "Bearer " + CHAVE}, b"", opener=opener_401)
ok(st == 401 and b"convite invalido" in corpo,
   "erro do Worker devolvido com status e corpo")

# ---- falha de rede: 502 em português, nada de detalhe cru nem chave
def opener_fora(req, timeout=None):
    raise urllib.error.URLError("getaddrinfo failed")

st, tipo, corpo = ag.proxy_instagram(
    "GET", "/api/instagram/feed",
    {"Authorization": "Bearer " + CHAVE}, b"", opener=opener_fora)
j = json.loads(corpo)
ok(st == 502 and "Não consegui falar com o servidor do Instagram" in j["erro"],
   "rede fora vira mensagem clara em português")
ok(CHAVE not in corpo.decode(), "chave nunca aparece na resposta de erro")
ok("getaddrinfo" not in corpo.decode(), "detalhe cru da rede não vaza")

# ---- rota fora da lista e método trocado: recusados sem chamar o Worker
chamou = []
def opener_conta(req, timeout=None):
    chamou.append(req.full_url)
    return Resp()

for method, path in [("GET", "/api/instagram/publish"),
                     ("POST", "/api/instagram/status"),
                     ("GET", "/api/instagram/qualquer"),
                     ("POST", "/api/instagram/../mcp"),
                     ("GET", "/api/instagram/status/extra")]:
    st, _, _ = ag.proxy_instagram(method, path, {}, b"", opener=opener_conta)
    ok(st == 404, f"recusado: {method} {path}")
ok(not chamou, "rota recusada nunca chega ao Worker")
ok(all(p in ag.ENDPOINTS for p in ag.INSTAGRAM_ROTAS),
   "rotas do proxy anunciadas em /api/status")

# ---- servidor real: handler repassa e recusa fora da lista
class BoundHandler(ag.Handler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(Path(__file__).parent), **kw)
    def log_message(self, *a):
        pass

server = ThreadingHTTPServer(("127.0.0.1", 0), BoundHandler)
porta = server.server_address[1]
threading.Thread(target=server.serve_forever, daemon=True).start()
origem_real = ag.INSTAGRAM_WORKER_ORIGIN
try:
    # Worker falso = o próprio servidor não serve /instagram/*; aponta pra
    # um segundo servidor mínimo que ecoa método/cabeçalho/corpo.
    from http.server import BaseHTTPRequestHandler
    class WorkerFalso(BaseHTTPRequestHandler):
        def _eco(self):
            corpo = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            dados = json.dumps({
                "path": self.path, "method": self.command,
                "auth": self.headers.get("Authorization"),
                "tipo": self.headers.get("Content-Type"),
                "corpo": corpo.decode("utf-8", "replace"),
            }).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(dados)))
            self.end_headers()
            self.wfile.write(dados)
        do_GET = _eco
        do_POST = _eco
        def log_message(self, *a):
            pass
    worker = ThreadingHTTPServer(("127.0.0.1", 0), WorkerFalso)
    threading.Thread(target=worker.serve_forever, daemon=True).start()
    ag.INSTAGRAM_WORKER_ORIGIN = f"http://127.0.0.1:{worker.server_address[1]}"
    try:
        req = urllib.request.Request(
            f"http://127.0.0.1:{porta}/api/instagram/delete",
            data=b'{"media_id":"123"}', method="POST",
            headers={"Authorization": "Bearer " + CHAVE,
                     "Content-Type": "application/json"})
        with urllib.request.urlopen(req) as r:
            eco = json.loads(r.read())
        ok(eco["path"] == "/instagram/delete" and eco["method"] == "POST",
           "handler repassa POST pra rota certa do Worker")
        ok(eco["auth"] == "Bearer " + CHAVE and eco["corpo"] == '{"media_id":"123"}',
           "handler repassa chave e corpo intactos")
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/instagram/xyz")
            ok(False, "rota fora da lista devia recusar")
        except urllib.error.HTTPError as e:
            ok(e.code == 404 and "não existe" in e.read().decode(),
               "rota fora da lista recusada em português")
    finally:
        worker.shutdown()
        worker.server_close()
finally:
    ag.INSTAGRAM_WORKER_ORIGIN = origem_real
    server.shutdown()
    server.server_close()

print("proxy-instagram.test.py:", n, "verificações ok")
