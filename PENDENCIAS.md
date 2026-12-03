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
- [x] Revisar as 104 famílias olhando o cartão de cada uma e escrever `titulo`/`comum`/`linhas` à mão em `dados/familias_nomes.json` (medida, eixo/furo, material/dureza, lado/versão/posição, pacote, outros). Feito: as 104 famílias revisadas à mão (todas as linhas têm atributos escritos por mim em `dados/familias_nomes.json`).

## Achados na revisão peça por peça (não são de nome)
**Dados que não consegui confirmar (deixei de fora de propósito)**
- [ ] Fusíveis CTR (25-656610…40): o código→amperagem não foi confirmado; o cartão diz só "10/20/30/40 A" sem ligar a cada código.
- [ ] GripForce 3625-0001 / 0100: esquerda/direita não confirmado.
- [ ] REV-41-1604: nome não achado.
- [ ] ATO Breakers: a stemOS dá 10 A e 40 A com a mesma cor (laranja); provável erro da loja, cor não usada.
- [ ] ION Grip Wheels em MAXSpline (2–6 in): o STEP não diz a dureza (loja vende 30/45/60A); o cartão não informa dureza nelas.

**Arquivos / duplicatas**
- [ ] Nomes de arquivo "Stretched over…" ficam cortados em 120 caracteres.
- [ ] Famílias que são kit/pacote (M4 assortment, goRAIL assortment, U-channel bundle, UltraPlanetary kit, MAXPlanetary kit) trazem peças que também existem soltas → duplicadas; decidir se saem ou se marcam como "conteúdo de kit".
- [ ] goBILDA Mecanum 100 mm: as linhas soltas repetem o conteúdo dos conjuntos.
- [ ] goBILDA odometry pods: 3 poses da mesma montagem, 42,5 MB cada.
- [ ] Vortex: a linha "NEO Vortex Solo Adapter" é o motor NEO Vortex + SPARK Flex inteiro (21,5 MB), agrupado com o eixo Vortex (produtos diferentes).
- [ ] U-channel bundle: o 18º item (456 mm) não está na descrição de 17 peças da loja.
- [ ] Hitec 100 mm: a foto/produto só tem o STEP do pacote de acessórios.
- [ ] Sport Shaft Motor Block: a foto mostra o kit, não só o bloco.
- [ ] REV-21-6534 (escova do conveyor): tamanho do arquivo aparece em branco na lista.

**Fotos / PDFs**
- [ ] Fotos que não carregaram no meu teste (conferir os links reais): ELP mount, NeveRest, fusíveis CTR, Ball Joint Rod End M3, 5mm Metal Hex Bore Gear.
- [ ] am-3654: os PDFs mostram também curvas de outros motores.
- [ ] Sem PDF: 20DP spline 4012/4013/4014…, REV-21-4012/4013, vigas/canais 45 mm (U e C), 45mm Flat Plates, ION Compliant Wheels.
- [ ] REV-21-2896 (ION Servo Face Mount Bracket): 21,8 MB para um suporte simples; conferir se o STEP está certo.
- [ ] Sem PDF também: MAXTube 2x2, 45mm C Channel, várias peças WCP-1810/2072/2113 (PDFs existem, conferir se aparecem em cada variação).
- [ ] WCP Swerve X2c: 8 linhas com o mesmo código WCP-2091 (variações de canto/tubo, esquerda/direita, inferior/superior); 4 PDFs ligados a todas, sem separar por variação.
- [ ] Dureza só em palavras (dura/média/macia) nas rodas ION Flap e Cone; os números (A) só foram confirmados em alguns modelos (ex.: Cone 3–4 in: média 50A, macia 35A; Flap 4 in hex dura 60A).
- [ ] Famílias dos "Pacotes" em que o nome REV não traz "4 Pack" (conferido na stemOS: REV-21-2047 é kit com 4).

### Achados nas famílias montadas à mão (peças fora de família) — Claude
- Standoff com ombro M4 (1503-xxxx): nomes trazem dois números para OD e para comprimento ("6-8mm OD, 10-8mm Length"); o significado de cada número não foi confirmado, então o cartão mostra os números como estão no nome.
- Espaçadores (séries 1502/1506/1512/1514/1521/1522): significado de cada série não confirmado; fica como campo "Série".
- Yellow Jacket 5202-0002-00xx (7,2 MB) e 5202-2402-00xx (11,9 MB) podem ser o mesmo produto em duas páginas; conferir.
- Standoff inox 1523-0008-0430 entrou na família dos standoffs M4; o nome não diz o tamanho do pacote (os outros são 4 un.).
- goBILDA: muitos arquivos mostram 0,0 MB (tamanho zero no manifesto).
- Famílias grandes foram quebradas em cartões de 5 a 12 variações (espaçadores por furo×Ø ext. e faixa de comprimento; eixos REX E-clip por Ø e comprimento; Yellow Jacket por série; standoffs por faixa de comprimento; corrente em anéis e elos; tubos por diâmetro; canais por nº de furos). Ficaram avulsos: standoff inox 1523-0008-0430, corrente de 1 m 3308-0008-1000, espaçador 1502-0005-0100, tubo p/ porca quadrada 4101-1014-0300 e os dois eixos REX inox 12 mm sem E-clip (2109-4012-0880 e -1200).
- Famílias automáticas divididas por tipo (aparência diferente): ION #35 (com hub x usinada), ION #25 (com hub x usinada x placa MAXSpline), Stealth Wheel x Sushi Roller, NeveRest Hex por comprimento de eixo. Os cartões novos ainda usam a foto única da página original, que mostra os tipos juntos; foto própria por tipo fica pendente. Ficaram grandes de propósito (só mudam o número): 20DP 1/2" Hex (28), 20DP MAXSpline (21), parafuso #10-32 (17), U-Channel Bundle (18, itens do kit).

### Achados nas famílias de peças avulsas WCP e AndyMark — Claude
- AndyMark "375 FW" (engrenagens 20 DP): o cartão mostra "FW 375" como está no nome da loja; a busca sugere largura de face de 0,375 in, mas não confirmei para cada código.
- am-4393 e am-4711 têm o mesmo nome ("43T 20DP 500hex 375 FW"); conferir se são a mesma peça.
- Cubos AndyMark: "bearing" e "blank" ficaram como estão no nome (significado não confirmado). am-4124 tem 2 PDFs; não conferi se são dele.
- Engrenagens com chaveta de 8 mm: "500FW", "14.5PA" e "CIM Gear" aparecem como "Nome da loja", sem interpretar.
- WCP: pinhões 1006–1016 trazem "distância entre centros N dentes"; mostrei como está. WCP-1016 tem furo redondo de 8 mm (os outros, SplineXS 8 mm).
