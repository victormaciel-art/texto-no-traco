# Testes legados da interface v1

Estes arquivos testavam o editor/chat/PWA anteriores ao acompanhador v2.0
(`chat-local.js`, `gerador.js`, `gerador-ui.js`, `spec.js`, `dash.js`,
`producao.html` etc.). Esses arquivos saíram do app em 15/12/2026, e o
acompanhador local (v2.0+) passou a ser a única interface.

Os testes ficam aqui só como histórico. Os que dependiam de Playwright
também precisam de `playwright` instalado. Não use esta pasta como gate da
versão atual.

Gate atual: `bash tests/rodar.sh`.
