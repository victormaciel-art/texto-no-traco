#!/usr/bin/env python3
"""Caminho rápido dos modelos/imagens: esforço de raciocínio, fallback de
sugestão, preset de modelo no payload e resposta JSON do Splash."""
import base64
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

# ---- Corpo do pedido ao Splash: esforço opcional e limite de saída
class _Resp:
    def __init__(self, data):
        self._data = data
    def read(self):
        return self._data
    def __enter__(self):
        return self
    def __exit__(self, *a):
        return False

capturado = {}
def _urlopen(req, timeout=None):
    capturado["payload"] = json.loads(req.data)
    return _Resp(json.dumps({"choices": [{"message": {"content": "ok"}}]}).encode())

origem_status = ag.splash_status
origem_urlopen = ag.urllib.request.urlopen
ag.splash_status = lambda *a, **k: {"modelo_pronto": True, "modelo": "teste"}
ag.urllib.request.urlopen = _urlopen
try:
    ag._chamar_splash([{"role": "user", "content": "oi"}], 5,
                      reasoning="none", max_tokens=256)
    p = capturado["payload"]
    ok(p["reasoning_effort"] == "none" and p["max_tokens"] == 256,
       "Splash recebe esforço e teto de saída curtos")
    ag._chamar_splash([{"role": "user", "content": "oi"}], 5)
    p = capturado["payload"]
    ok("reasoning_effort" not in p and p["max_tokens"] == 4096,
       "chamada padrão mantém o comportamento anterior")
finally:
    ag.splash_status = origem_status
    ag.urllib.request.urlopen = origem_urlopen

# ---- Sugestão: tenta sem raciocínio e só cai para "low" se vier torta
origem_pronto = ag.garantir_splash_pronto
origem_chamar = ag.chamar_modelo
ag.garantir_splash_pronto = lambda *a, **k: {"ok": True, "modelo_pronto": True}
try:
    chamadas = []
    def rapido(msgs, timeout=240, reasoning=None, max_tokens=4096, thinking_budget=None):
        chamadas.append((reasoning, max_tokens))
        return '{"sugestoes": ["rápida"]}'
    ag.chamar_modelo = rapido
    r = ag.sugerir_texto({"marca": "rabisco", "tipo": "frases", "contexto": "teste"})
    ok(r["sugestoes"] == ["rápida"] and chamadas == [("none", 512)],
       "sugestão usa o caminho sem raciocínio")

    chamadas = []
    def torta(msgs, timeout=240, reasoning=None, max_tokens=4096, thinking_budget=None):
        chamadas.append((reasoning, max_tokens))
        if len(chamadas) == 1:
            return '{"sugestoes": []}'
        return '{"sugestoes": ["segunda chance"]}'
    ag.chamar_modelo = torta
    r = ag.sugerir_texto({"marca": "rabisco", "tipo": "legenda", "contexto": "teste"})
    ok(r["sugestoes"] == ["segunda chance"]
       and [c[0] for c in chamadas] == ["none", "low"],
       "sugestão torta tenta de novo com esforço baixo")
finally:
    ag.garantir_splash_pronto = origem_pronto
    ag.chamar_modelo = origem_chamar

# ---- Preset de imagem: o modelo escolhido viaja no payload do Draw Things
import midia_local as midia
with tempfile.TemporaryDirectory() as tmp:
    png = base64.b64encode(b"\x89PNG-fake").decode()
    visto = {}
    def post(payload):
        visto.update(payload)
        return {"images": [png]}
    r = midia.gerar_imagem_local(
        "teste de payload", "post", seed=7, post_fn=post, saida_dir=tmp,
        preset_modelo="flux3-rapido", prompt_pronto=True)
    ok(visto.get("model") == "flux_3_klein_q8p.ckpt",
       "preset flux3-rapido seleciona o modelo FLUX.3")
    ok(visto.get("steps") == 8 and visto.get("shift") == 12,
       "preset mantém os passos/shift rápidos")
    ok(visto.get("negative_prompt") == "",
       "guidance 1 não paga a codificação de um negativo sem efeito")
    ok(Path(r["arquivo"]).exists(), "imagem do preset é gravada")

print(f"local-fast: {n} checagens OK")
