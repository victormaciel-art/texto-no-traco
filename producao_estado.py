#!/usr/bin/env python3
"""Estado ao vivo da produção local — jornada permanente (Victor, 2026-12-10).

Toda produção dos workflows (Rabisco, VivioMed, WebDiet) e da montagem de
reel escreve aqui a cada etapa REAL que o processo reporta. A tela
producao.html (127.0.0.1:8765/producao.html) lê producao-atual.json a cada
2 segundos e mostra peça, etapa em linguagem simples, motor em uso, quadros
intermediários e o vídeo final tocável. Nada fake: sem etapa inventada,
sem barra de progresso que o processo não reportou.
"""
import json, os, shutil, time
from pathlib import Path

APP = Path(__file__).resolve().parent
ESTADO = APP / "producao-atual.json"
_atual = {"iniciado_em": None, "imagens": [], "peca": "", "motor": ""}


def _gravar(dados):
    tmp = str(ESTADO) + ".tmp%d" % os.getpid()
    with open(tmp, "w") as f:
        json.dump(dados, f, ensure_ascii=False)
    os.replace(tmp, ESTADO)


def comecar(peca, motor=""):
    _atual.update({"iniciado_em": time.time(), "imagens": [],
                   "peca": peca, "motor": motor})
    etapa("Começando", "Preparando o motor local no seu Mac…", motor=motor)


def etapa(etapa, detalhe="", motor=None, imagem=None, video=None,
          progresso=None, concluido=False):
    if _atual["iniciado_em"] is None:
        _atual["iniciado_em"] = time.time()
    if motor:
        _atual["motor"] = motor
    if imagem:
        try:
            nome = "producao-" + os.path.basename(str(imagem))
            destino = APP / nome
            if os.path.abspath(str(imagem)) != str(destino):
                shutil.copyfile(str(imagem), destino)
            if nome not in _atual["imagens"]:
                _atual["imagens"].append(nome)
        except Exception:
            pass
    video_nome = None
    if video:
        try:
            video_nome = os.path.basename(str(video))
            destino = APP / video_nome
            if os.path.abspath(str(video)) != str(destino):
                shutil.copyfile(str(video), destino)
        except Exception:
            video_nome = os.path.basename(str(video))
    _gravar({
        "peca": _atual.get("peca", ""),
        "etapa": etapa,
        "detalhe": detalhe,
        "motor": _atual.get("motor", ""),
        "progresso": progresso,
        "imagens": list(_atual["imagens"]),
        "video": video_nome,
        "iniciado_em": _atual["iniciado_em"],
        "concluido": concluido,
        "atualizado_em": time.time(),
    })


def concluir(detalhe="Peça pronta, conferindo com você antes de publicar.",
             imagem=None, video=None):
    etapa("Pronto! ✅", detalhe, imagem=imagem, video=video, concluido=True)


def falhar(mensagem):
    etapa("Não saiu desta vez", str(mensagem)[:300], concluido=True)


def acompanhar(peca, motor, progresso_original=None):
    """Devolve um callback de progresso que escreve o estado ao vivo e
    repassa o evento para quem já escutava (cartão do Ême)."""
    comecar(peca, motor)

    def _cb(evento):
        try:
            if isinstance(evento, dict):
                etapa(evento.get("mensagem") or evento.get("etapa") or "Produzindo…",
                      evento.get("detalhe", ""), motor=motor,
                      imagem=evento.get("imagem") or evento.get("base"))
            else:
                etapa(str(evento), motor=motor)
        except Exception:
            pass
        if progresso_original:
            progresso_original(evento)

    return _cb
