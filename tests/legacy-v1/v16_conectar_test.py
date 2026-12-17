# v1.6: tela "Conectar com minha IA" + convite. Usa uma chave FALSA (a real nunca entra em teste nem no código).
# python3 tests/v16_conectar_test.py [URL_BASE]   (padrão: servidor local numa porta livre)
import os, sys, json, subprocess, time
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); OUT = os.path.join(ROOT, 'samples')
FAKE = 'testeFALSO_0123456789abcdefABCDEF'
BASE = sys.argv[1] if len(sys.argv) > 1 else None
srv = None
if not BASE:
    import socket; so = socket.socket(); so.bind(('127.0.0.1', 0)); PORT = so.getsockname()[1]; so.close()
    srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8)
    BASE = 'http://127.0.0.1:%d/index.html' % PORT
fails, errs, res = [], [], {}
def check(n, ok, extra=''):
    res[n] = bool(ok)
    if not ok: fails.append(f'{n} {extra}')
try:
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox'])
        c = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True, is_mobile=True)
        p = c.new_page(); p.on('pageerror', lambda e: errs.append(str(e)))
        p.goto(BASE); p.wait_for_selector('#picker:not([hidden])'); p.wait_for_timeout(800)
        check('card_no_seletor', p.is_visible('#connCard'))
        (p.evaluate("document.getElementById('toast').style.setProperty('display','none','important')"), p.screenshot(path=os.path.join(OUT, 'v16-01-seletor.png'), full_page=True), p.evaluate("document.getElementById('toast').style.removeProperty('display')"))
        p.tap('#connCard'); p.wait_for_timeout(500)
        check('rota_conectar', p.evaluate('location.hash') == '#conectar' and p.is_visible('#view-conectar'))
        check('sem_convite_explica', p.is_visible('#cNeed') and not p.is_visible('#cHave'))
        check('typebar_escondida', not p.is_visible('#typeBar'))
        (p.evaluate("document.getElementById('toast').style.setProperty('display','none','important')"), p.screenshot(path=os.path.join(OUT, 'v16-02-sem-convite.png'), full_page=True), p.evaluate("document.getElementById('toast').style.removeProperty('display')"))
        # convite
        p.goto(BASE + '#convite=' + FAKE); p.wait_for_timeout(900)
        check('convite_guarda_chave', p.evaluate("localStorage.getItem('wd.mcp.convite')") == FAKE)
        check('convite_sai_da_url', FAKE not in p.evaluate('location.href') and p.evaluate('location.hash') == '#conectar')
        check('mostra_endereco', p.is_visible('#cHave') and not p.is_visible('#cNeed'))
        txt = p.inner_text('#cUrl'); check('endereco_mascarado', FAKE not in txt and txt.endswith(FAKE[-4:]), txt)
        href = p.get_attribute('#cClaude', 'href'); check('claude_link_preenchido', href.startswith('https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=WebDiet&connectorUrl=https%3A%2F%2Fwebdiet-mcp.vmartellacci.workers.dev%2Fmcp%2F' + FAKE), href[:80])
        (p.evaluate("document.getElementById('toast').style.setProperty('display','none','important')"), p.screenshot(path=os.path.join(OUT, 'v16-03-claude.png'), full_page=True), p.evaluate("document.getElementById('toast').style.removeProperty('display')"))
        # copiar (espiona a área de transferência)
        p.evaluate("window.__cp=[]; navigator.clipboard.writeText = (t) => { window.__cp.push(t); return Promise.resolve(); }")
        p.tap('#cCopy'); p.wait_for_timeout(200)
        cp0 = p.evaluate('window.__cp[window.__cp.length-1]'); check('copia_endereco_completo', cp0 == 'https://webdiet-mcp.vmartellacci.workers.dev/mcp/' + FAKE, str(cp0)[:60])
        for t in ['chatgpt', 'grok', 'muse', 'outros']:
            p.tap(f'.ctabs button[data-c={t}]'); p.wait_for_timeout(200)
            check(f'aba_{t}', p.is_visible(f'.cpanel[data-p={t}]') and sum(1 for x in p.query_selector_all('.cpanel') if x.is_visible()) == 1)
            (p.evaluate("document.getElementById('toast').style.setProperty('display','none','important')"), p.screenshot(path=os.path.join(OUT, f'v16-04-{t}.png'), full_page=True), p.evaluate("document.getElementById('toast').style.removeProperty('display')"))
        cur = p.get_attribute('#cCursor', 'href'); check('cursor_deeplink', cur.startswith('cursor://anysphere.cursor-deeplink/mcp/install?name=webdiet&config='))
        p.tap('#cTest'); p.wait_for_timeout(200)
        check('teste_agora_copia_prompt', 'O tema é VivioMed, sempre' in (p.evaluate('window.__cp[window.__cp.length-1]') or ''))
        # voltar ao início e abrir carrossel continua funcionando
        p.tap('#homeBtn'); p.wait_for_timeout(400)
        check('volta_ao_seletor', p.is_visible('#picker') and not p.is_visible('#view-conectar'))
        p.tap('.tcard[data-go=carrossel]'); p.wait_for_timeout(900)
        check('carrossel_abre', p.is_visible('#view-gen') and p.is_visible('#typeBar'))
        # convite inválido
        p.goto(BASE + '#convite=curta'); p.wait_for_timeout(700)
        check('convite_invalido_nao_troca', p.evaluate("localStorage.getItem('wd.mcp.convite')") == FAKE and p.evaluate('location.hash') == '#conectar')
        # esquecer
        p.on('dialog', lambda d: d.accept()); p.tap('#cForget'); p.wait_for_timeout(300)
        check('remover_convite', p.evaluate("localStorage.getItem('wd.mcp.convite')") is None and p.is_visible('#cNeed'))
        check('sem_erros_js', not errs, '; '.join(errs[:3]))
        br.close()
finally:
    if srv: srv.terminate()
print(json.dumps(res, indent=1, ensure_ascii=False))
print('FALHAS:', fails) if fails else print('v1.6 conectar: tudo certo')
sys.exit(1 if fails else 0)
