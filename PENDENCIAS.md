# Pendências do catálogo — Claude

Problemas que **não são de nome** e que apareceram enquanto eu olhava as peças. Para corrigir depois, na ordem que você quiser.

## PDFs (feito agora, com limites)
- [x] PDFs de desenho disponíveis no catálogo: 783 peças com botão PDF (REV 399/525, WCP 141/141, AndyMark 157/161). Os 533 links foram testados e abrem PDF de verdade.
- [ ] **goBILDA: 73 de 1650 peças com PDF.** As páginas da goBILDA não publicam desenho em PDF; só existem os `spec_sheet` que a stemOS linka. Ver se há outra fonte.
- [ ] REV: 2 páginas do manifesto dão 404 (`rev-41-1327-pk10`, `rev-41-1629`); as peças delas ficam sem PDF.
- [ ] AndyMark: PDFs de uma página de produto com várias peças parecidas aparecem em todas (ex.: curva do motor am-3654 mostra também as curvas do am-3655 e am-3656). Dá para filtrar pelo código.
- [ ] Os PDFs abrem no navegador (`target=_blank`). **Não testado no app do Windows** (Edge `--app`): pode abrir janela do app ou o navegador padrão.
- [ ] Os links dos PDFs podem mudar no site do fabricante; rodar `buscar_pdfs.py` de tempos em tempos.

## Peças e links
- [ ] 5 peças da AndyMark sem link atual (o `cdn.andymark.com` saiu do ar e não achei o arquivo na página nova).
- [ ] Links que dão 403/404 na stemOS (ver saída de `adicionar_stemos.py`).
- [ ] FTC Field Link (am-2580a): são 3 **revisões** da mesma peça (REV3 2018, Link 2021, Rail Link 2023), geometria igual exceto o furo (Ø 4,826 mm nas duas primeiras, 4,851 mm na última). Talvez devesse ser uma peça só com vários arquivos. Os rótulos atuais "Padrão / Rail / Rail REV3" são palpite meu e precisam ser trocados.
- [ ] Engrenagens da AndyMark que ainda não entram em nenhuma família.
- [ ] Fusíveis CTR só com código no nome; ION Traction REV-21-3280 sem nome.
- [ ] Pacotes da goBILDA são conteúdo de kit; conferir se devem aparecer como peça.
- [ ] HLS12 Hardware Accessory Pack aparece como variação do servo linear; é um acessório, não um servo.

## Revisão das famílias
- [ ] Revisar as 104 famílias olhando o cartão de cada uma e escrever `titulo`/`comum`/`linhas` à mão em `dados/familias_nomes.json` (medida, eixo/furo, material/dureza, lado/versão/posição, pacote, outros). Feitas até agora: cerca de 30 por regra, nenhuma ainda com todos os atributos revisados.
