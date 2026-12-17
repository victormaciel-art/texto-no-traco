#!/usr/bin/env python3
"""Benchmark de prompt longo no Splash, sem tocar no app.

Requer o Splash ligado (http://127.0.0.1:8000). Envia um prompt repetível,
mostra tempo, tokens de entrada/saída e o que veio do cache. Rode duas
vezes; pare/reinicie o Splash e rode de novo para ver o cache em disco.
"""
import json
import sys
import time
import urllib.request

URL = "http://127.0.0.1:8000"
modelo = "unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_M"
try:
    with urllib.request.urlopen(URL + "/v1/models", timeout=5) as r:
        dados = json.loads(r.read())
    modelos = [x.get("id") for x in (dados.get("data") or []) if x.get("id")]
    if modelos:
        modelo = next((m for m in modelos if "qwen4" in m.lower()), modelos[0])
except Exception:
    sys.exit("Splash não respondeu em 127.0.0.1:8000. Ligue pelo app antes.")

linha = ("Você organiza uma base de conhecimento local sobre nutrição baseada em "
         "evidências, com cuidado, precisão e sem inventar dados. ")
msgs = [{"role": "system", "content": linha * 180},
        {"role": "user", "content": "Responda só: ok"}]
body = {"model": modelo, "messages": msgs, "stream": False, "temperature": 0,
        "max_tokens": 8, "reasoning_effort": "none"}
req = urllib.request.Request(
    URL + "/v1/chat/completions", data=json.dumps(body).encode(),
    headers={"Content-Type": "application/json"})
t = time.time()
with urllib.request.urlopen(req, timeout=180) as r:
    resposta = json.loads(r.read())
dt = time.time() - t
u = resposta.get("usage") or {}
detalhe = u.get("prompt_tokens_details") or {}
rotulo = sys.argv[1] if len(sys.argv) > 1 else "bench"
print(f"{rotulo}: t={dt:.2f}s prompt={u.get('prompt_tokens')} "
      f"cache={detalhe.get('cached_tokens')} via={detalhe.get('state_source')} "
      f"reuso={detalhe.get('reuse_end')} output={u.get('completion_tokens')}")
