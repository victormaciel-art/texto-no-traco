#!/usr/bin/env python3
"""Testes da mídia do Ême: gosto na foto, Draw Things com fallback,
Reels com ffmpeg e proposta completa com mídia.
python3 tests/midia-local.test.py"""
import base64
import importlib.util
import json
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def carregar(nome, arquivo):
    spec = importlib.util.spec_from_file_location(nome, ROOT / arquivo)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


midia = carregar("midia_local", "midia_local.py")
ag = carregar("agente", "agente-local.py")

n = 0
def ok(cond, msg):
    global n
    assert cond, msg
    n += 1

# ---- gosto: editorial grande CC0 ganha de genérica sorrindo NC pequena
boa = {"titulo": "injection pen close up editorial dark background", "url": "https://img.exemplo/boa.jpg",
       "largura": 2400, "altura": 3000, "licenca": "CC0", "banco": "openverse", "autor": "Ana"}
ruim = {"titulo": "smiling happy people street selfie", "url": "https://img.exemplo/ruim.jpg",
        "largura": 640, "altura": 420, "licenca": "BY-NC", "banco": "openverse"}
nota_boa, motivos = midia.pontuar_foto(boa, "injection pen close up editorial")
nota_ruim, _ = midia.pontuar_foto(ruim, "injection pen close up editorial")
ok(nota_boa > 75 and nota_ruim < 25, f"gosto pontua editorial ({nota_boa}) acima da genérica NC ({nota_ruim})")
ok(any("licença" in m for m in motivos), "motivos explicam a escolha")

escolhidas = midia.escolher_fotos([ruim, boa, dict(boa), {**boa, "url": "https://img.exemplo/outra.jpg",
                                   "titulo": "injection pen macro studio"}], "injection pen", quantas=3)
ok(escolhidas[0]["url"] == "https://img.exemplo/boa.jpg" and len({f["url"] for f in escolhidas}) == len(escolhidas) == 3,
   "escolhe a melhor e não repete foto nem título")

# bancos só com chave configurada, sem inventar
ok(midia.bancos_disponiveis({}) == ["openverse"], "sem chave, só Openverse")
ok(midia.bancos_disponiveis({"PEXELS_API_KEY": "x"}) == ["openverse", "pexels"],
   "Pexels entra só com chave no ambiente")

busca = midia.buscar_fotos_pontuadas(
    "injection pen close up editorial",
    fontes_fn=[("openverse", lambda q: [ruim, boa])],
    baixar_fn=lambda f: {**f, "url_local": "/midia/teste-" + f["url"].rsplit("/", 1)[-1]})
ok(busca["escolhida"]["url"] == boa["url"] and busca["escolhida"]["url_local"].startswith("/midia/") and busca["alternativas"], "busca devolve escolhida baixada local e alternativas")

# cena editorial e injeção no spec
ok("injection pen" in midia.cena_editorial("GLP-1 e massa magra"), "cena do tema GLP-1")
ok(midia.cena_editorial("qualquer", "creatine scoop macro") == "creatine scoop macro",
   "cena do modelo manda")
spec = midia.injetar_foto_no_spec({"capa": {"headline": "Teste"}}, boa)
ok(spec["foto"] == boa["url"] and "Ana" in spec["credito"], "foto injetada no spec com crédito")

# ---- Draw Things: sucesso simulado salva; falha vira fallback de banco
png_fake = base64.b64encode(b"\x89PNG-fake").decode()
with tempfile.TemporaryDirectory() as tmp:
    img = midia.gerar_imagem_local(
        "injection pen close up editorial", "reels",
        post_fn=lambda payload: {"images": [png_fake]}, saida_dir=tmp)
    ok(Path(img["arquivo"]).exists() and img["largura"] == 1088 and img["altura"] == 1920,
       "imagem gerada salva em 9:16 para Reels")
    ok("no text" in img["prompt"] and "#121418" in img["prompt"] and "#C6F432" in img["prompt"],
       "prompt no gosto VivioMed, sem texto na imagem")

    def drawthings_fechado(payload):
        raise ConnectionError("connection refused")
    r = midia.gerar_ou_fallback(
        "injection pen close up editorial", "post", post_fn=drawthings_fechado,
        saida_dir=tmp, fotos_fn=lambda q: busca)
    ok(r["fallback"] and r["escolhida"]["url"] == boa["url"], "sem Draw Things, fallback para foto de banco")
    ok("API Server" in r["aviso"] and "7860" in r["aviso"], "aviso honesto com o passo para ligar a API")

# ---- Reels real com ffmpeg a partir de arte de exemplo
from PIL import Image, ImageDraw
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    fotos = []
    for i, cor in enumerate([(24, 40, 34), (30, 26, 44), (36, 30, 24)]):
        img = Image.new("RGB", (1200, 1600), cor)
        d = ImageDraw.Draw(img)
        d.ellipse([300, 250, 900, 850], fill=(198, 244, 50) if i == 0 else (120, 180, 200))
        caminho = tmp / f"f{i}.jpg"
        img.save(caminho)
        fotos.append(str(caminho))
    spec_reels = {"capa": {"tag": "Estudo · Obesity 2026",
                           "headline": "Treino protege a massa magra no GLP-1",
                           "sub": "120 adultos, 24 semanas"},
                  "slides": [{"tipo": "dado", "numero": "-1,2 kg",
                              "rotulo": "de massa magra a menos com treino", "barras": []},
                             {"tipo": "fonte", "titulo": "De onde vem isso",
                              "citacao": "Silva et al. Obesity 2026. doi:10.1000/teste"}]}
    telas = midia.telas_do_spec(spec_reels)
    ok(len(telas) == 3 and telas[1]["titulo"] == "-1,2 kg", "telas do Reels saem da peça")
    video = midia.render_reels(spec_reels, fotos, saida_dir=tmp, duracao_tela=1.6)
    ok(Path(video["arquivo"]).exists() and video["resolucao"] == "1080x1920"
       and video["sem_musica"] and video["fotos_distintas"] == 3,
       "Reels renderiza 1080x1920, foto distinta por tela, sem música")
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=width,height",
         "-show_entries", "format=duration", "-of", "json", video["arquivo"]],
        capture_output=True, text=True)
    dados = json.loads(probe.stdout)
    ok(dados["streams"][0]["width"] == 1080 and dados["streams"][0]["height"] == 1920
       and abs(float(dados["format"]["duration"]) - video["duracao"]) < 0.3,
       "ffprobe confirma resolução e duração do Reels")

# ---- agente entrega proposta completa com mídia e intercala Reels/Story
ok(ag.TIPOS == ["carrossel", "cartao", "reels", "texto", "story"], "Reels e Story na intercalação")
with tempfile.TemporaryDirectory() as tmp:
    mem_path = Path(tmp) / "memoria.json"
    mem = ag.carregar_memoria(mem_path)
    mem["ultimo_tipo"] = "cartao"
    ag.salvar_memoria(mem, mem_path)
    estudos = [{"titulo": "Tirzepatide and lean mass trial", "autores": "Silva A",
                "revista": "Obesity", "ano": "2026", "doi": "10.1000/teste",
                "resumo": "120 adults, lean mass preserved."}]

    def modelo(mensagens):
        return json.dumps({
            "manchete": "Treino protege a massa magra no GLP-1", "numero": "120 adultos",
            "fonte": "Obesity 2026 doi:10.1000/teste", "legenda": "Legenda.",
            "cena_foto": "injection pen close up editorial, dark background",
            "spec": {"tipo": "reels", "tema": "viviomed", "handle": "@vivio.med",
                     "layout": "cartao", "swatch": "lima", "formato": "story",
                     "capa": {"tag": "Estudo · Obesity 2026",
                              "headline": "Treino protege a *massa magra*", "sub": "120 adultos"},
                     "slides": [{"tipo": "fonte", "citacao": "Silva et al. Obesity 2026",
                                 "limites": ["amostra pequena"]}],
                     "legenda": "Legenda."}})

    r = ag.rodar_pauta_agora(
        memoria_path=mem_path, estudos_fn=lambda: estudos,
        web_fn=lambda q: {"resultados": []}, modelo_fn=modelo, notificar=False,
        fotos_fn=lambda q: busca,
        reels_fn=lambda: {"arquivo": "/tmp/reels.mp4", "nome": "reels.mp4",
                          "duracao": 20.4, "telas": 3, "resolucao": "1080x1920",
                          "sem_musica": True, "fotos_distintas": 2, "aviso": ""})
    p = r["proposta"]
    ok(r["ok"] and p["tipo"] == "reels", "rodada intercala para Reels")
    ok(p["spec"].get("foto") == busca["escolhida"]["url_local"], "proposta abre já com a foto escolhida injetada")
    ok(p["midia"]["foto"]["nota"] == nota_boa and p["midia"]["alternativas"],
       "fila leva foto pontuada e alternativas")
    ok(p["midia"]["video"]["url"] == "/midia/reels.mp4", "fila leva o Reels pronto para assistir")
    ok(p["link"].startswith("./#cartao?spec="), "link do Reels abre a peça no app")

# foto baixada para mesma origem + layout nunca tipográfico com foto
import io as _io, tempfile as _tf
from PIL import Image as _Image
_buf = _io.BytesIO(); _Image.new("RGB", (900, 1200), (20, 24, 30)).save(_buf, "JPEG")
with _tf.TemporaryDirectory() as _td:
    _f = midia.baixar_foto_local({"url": "https://img.exemplo/sono.jpg", "banco": "openverse"},
                                 saida_dir=_td, fetch_fn=lambda u: _buf.getvalue())
    ok(_f["url_local"].startswith("/midia/viviomed-foto-"), "foto baixada servida na mesma origem")
    _spec = midia.injetar_foto_no_spec({"layout": "tipografico", "capa": {"headline": "Sono"}}, _f)
    ok(_spec["foto"] == _f["url_local"] and _spec["layout"] == "sobre",
       "spec com foto local abre sobre a foto, nunca preto tipográfico")

# ---- Rabisco: frase exata, quebra sem mudar palavra, montagem real
ok(midia.quebrar_frase("O que eu planto em silêncio, floresce em voz alta.") ==
   ["O que eu planto em silêncio,", "floresce em voz alta."],
   "quebra da frase não muda nenhuma palavra")
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    bruto = td / "clipe.mp4"
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i",
                    "color=c=0xF6F1E7:s=360x640:d=1:r=24",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(bruto)],
                   check=True, capture_output=True)
    r = midia.montar_reels_rabisco(str(bruto),
                                   "O que eu planto em silêncio, floresce em voz alta.",
                                   saida_dir=td, respiro_seg=1)
    ok(Path(r["arquivo"]).is_file() and r["resolucao"] == "1080x1920" and r["sem_musica"],
       "montagem Rabisco gera o reel local com frase e assinatura")
    sonda = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                            "stream=width,height", "-of", "csv=p=0", r["arquivo"]],
                           capture_output=True, text=True)
    ok("1080,1920" in sonda.stdout, "reel Rabisco sai 1080x1920 de verdade")
    recentes = midia.videos_recentes(pastas=[td])
    ok(recentes and recentes[0]["nome"] == r["nome"],
       "vídeos recentes lista o clipe local mais novo primeiro")

print(f"midia-local tests OK ({n} checagens)")
