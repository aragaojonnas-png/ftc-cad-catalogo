# Pendências do catálogo — Claude

Problemas que **não são de nome** e que apareceram enquanto eu olhava as peças. Para corrigir depois, na ordem que você quiser.

## PDFs (feito agora, com limites)
- [x] PDFs de desenho disponíveis no catálogo: 783 peças com botão PDF (REV 399/525, WCP 141/141, AndyMark 157/161). Os 533 links foram testados e abrem PDF de verdade.
- [ ] **goBILDA: 73 de 1650 peças com PDF.** As páginas da goBILDA não publicam desenho em PDF; só existem os `spec_sheet` que a stemOS linka. Ver se há outra fonte.
- [ ] REV: 2 páginas do manifesto dão 404 (`rev-41-1327-pk10`, `rev-41-1629`); as peças delas ficam sem PDF.
- [x] AndyMark: PDFs de uma página de produto com várias peças parecidas aparecem em todas (ex.: curva do motor am-3654 mostra também as curvas do am-3655 e am-3656). Dá para filtrar pelo código. → Filtrado: quando há PDF do próprio código, os de outro código saem; desenho de série ("am-3654-to-56") fica para os códigos da faixa. Mudou em 7 peças (motores PG 3654/55/56, DuraOmni 4 e 6 in, anel do Lamprey, engrenagem Kraken 12T) e nas caixas sem motor am-3654g/3655g.
- [ ] Os PDFs abrem no navegador (`target=_blank`). **Não testado no app do Windows** (Edge `--app`): pode abrir janela do app ou o navegador padrão.
- [ ] Os links dos PDFs podem mudar no site do fabricante; rodar `buscar_pdfs.py` de tempos em tempos.

## Peças e links
- [ ] 5 peças da AndyMark sem link atual (o `cdn.andymark.com` saiu do ar e não achei o arquivo na página nova).
- [ ] Links que dão 403/404 na stemOS (ver saída de `adicionar_stemos.py`).
- [x] FTC Field Link (am-2580a): são 3 **revisões** da mesma peça, geometria igual exceto o furo (conferido renderizando os 3 STEP). O cartão agora mostra "rev. 3 · 2018 / rev. 4 · 2021 / rev. 6/7 · 2023" e o furo de cada uma.
- [ ] Engrenagens da AndyMark que ainda não entram em nenhuma família.
- [ ] Fusíveis CTR só com código no nome; ION Traction REV-21-3280 sem nome.
- [x] Pacotes da goBILDA são conteúdo de kit; conferir se devem aparecer como peça. → As cópias de kit iguais às peças soltas saíram (`dados/kits_repetidos.json`, 45 arquivos).
- [ ] HLS12 Hardware Accessory Pack aparece como variação do servo linear; é um acessório, não um servo.

## Revisão das famílias
- [x] Revisar as 104 famílias olhando o cartão de cada uma e escrever `titulo`/`comum`/`linhas` à mão em `dados/familias_nomes.json` (medida, eixo/furo, material/dureza, lado/versão/posição, pacote, outros). Feito: as 104 famílias revisadas à mão (todas as linhas têm atributos escritos por mim em `dados/familias_nomes.json`).

## Achados na revisão peça por peça (não são de nome)
**Dados que não consegui confirmar (deixei de fora de propósito)**
- [ ] Fusíveis CTR (25-656610…40): o código→amperagem não foi confirmado; o cartão diz só "10/20/30/40 A" sem ligar a cada código.
- [x] GripForce 3625-0001 / 0100: confirmado medindo o STEP (sentido de inclinação dos roletes, comparado com a Mecanum 100 mm cuja página diz esquerda/direita): **3625-0100 = inclinação à esquerda, 3625-0001 = à direita** (ao contrário do que o código sugere).
- [x] REV-41-1604: nome não achado. → É o cartucho de saída antigo (V1, 2019) do kit UltraPlanetary (ver abaixo).
- [ ] ATO Breakers: a stemOS dá 10 A e 40 A com a mesma cor (laranja); provável erro da loja, cor não usada.
- [ ] ION Grip Wheels em MAXSpline (2–6 in): o STEP não diz a dureza (loja vende 30/45/60A); o cartão não informa dureza nelas.

**Arquivos / duplicatas**
- [ ] Nomes de arquivo "Stretched over…" ficam cortados em 120 caracteres.
- [x] Famílias que são kit/pacote (M4 assortment, goRAIL assortment, U-channel bundle, UltraPlanetary kit, MAXPlanetary kit) trazem peças que também existem soltas → duplicadas. → Saem as cópias com o mesmo tamanho da peça solta (sortimento M4, sortimento goRAIL, U-channel bundle, cartuchos 3:1/4:1/5:1 dos kits UltraPlanetary e MAXPlanetary). Ficam só as peças que não existem soltas (parafusos M3, saída V1, placa e pinhão do kit UltraPlanetary; montagens de 1/2/3 estágios do MAXPlanetary).
- [x] goBILDA Mecanum 100 mm: as linhas soltas repetem o conteúdo dos conjuntos. → O conjunto 3213-3606-0001 saiu (mesmos arquivos das rodas soltas).
- [ ] goBILDA odometry pods: 3 poses da mesma montagem, 42,5 MB cada.
- [x] Vortex: o motor NEO Vortex + SPARK Flex saiu da família do eixo; o eixo REV-21-6801 entrou na família dos eixos Vortex (2849, 2827).
- [x] Famílias que misturavam peças de aparência diferente foram desfeitas (`"desfazer": true` em `familias_nomes.json`) e reagrupadas por tipo: MAXPlanetary kit (sistemas montados / cartuchos / acopladores / estágio de entrada V1-V2 / saída), Through Bore Encoder (encoder × insertos), MAXPlanetary Input (acoplador × estágio de entrada).
- [x] Cartuchos MAXPlanetary REV-21-2101/2102/2103 avulsos estão com tamanho 0 no manifesto; os mesmos cartuchos dentro do kit têm 9–12 MB. O cartão mostra os dois ("arquivo avulso" / "arquivo do kit"). → Corrigido: o tamanho real foi lido; é igual ao do kit, então as cópias do kit saíram.
- [x] Sortimentos goBILDA 3201-0003-0001 (suportes goRAIL) e 3201-0004-0001 (parafusos M4): **todas** as peças deles já existem soltas no catálogo. → Saíram. O Surface Mount do sortimento tinha tamanho diferente, mas o modelo aberto é igual ao da peça solta.
- [ ] ION Motor Brackets: família com 5 suportes diferentes (ainda vou separar).
- [x] U-channel bundle: o 18º item (456 mm) não está na descrição de 17 peças da loja. → O bundle saiu (todas as peças existem soltas).
- [x] Hitec: o pacote de acessórios do HLS12 virou peça avulsa ("acessórios de montagem"); o servo de 50 mm voltou para a família dos HLS12 (12 servos).
- [x] Sport Shaft Motor Block: a foto mostra o kit, não só o bloco. → Imagem feita do próprio STEP (`fotos/`).
- [x] REV-21-6534 (escova do conveyor): tamanho do arquivo aparece em branco na lista. → O arquivo tem 27 KB e era arredondado para 0,0 MB. Agora arquivo com menos de 50 KB mostra 0,1 MB (como já era nas peças da stemOS); vale também para os rolos Sushi.

**Fotos / PDFs**
- [x] Fotos que não carregaram no meu teste (conferir os links reais): ELP mount, NeveRest, fusíveis CTR, Ball Joint Rod End M3, 5mm Metal Hex Bore Gear. → Conferido: todos os links respondem 200.
- [x] am-3654: os PDFs mostram também curvas de outros motores. → Corrigido (ver PDFs, no início).
- [ ] Sem PDF: 20DP spline 4012/4013/4014…, REV-21-4012/4013, vigas/canais 45 mm (U e C), 45mm Flat Plates, ION Compliant Wheels.
- [ ] REV-21-2896 (ION Servo Face Mount Bracket): 21,8 MB para um suporte simples; conferir se o STEP está certo.
- [ ] Sem PDF também: MAXTube 2x2, 45mm C Channel, várias peças WCP-1810/2072/2113 (PDFs existem, conferir se aparecem em cada variação).
- [ ] WCP Swerve X2c: 8 linhas com o mesmo código WCP-2091 (variações de canto/tubo, esquerda/direita, inferior/superior); 4 PDFs ligados a todas, sem separar por variação.
- [ ] Dureza só em palavras (dura/média/macia) nas rodas ION Flap e Cone; os números (A) só foram confirmados em alguns modelos (ex.: Cone 3–4 in: média 50A, macia 35A; Flap 4 in hex dura 60A).
- [ ] Famílias dos "Pacotes" em que o nome REV não traz "4 Pack" (conferido na stemOS: REV-21-2047 é kit com 4).

### Achados nas famílias montadas à mão (peças fora de família) — Claude
- Standoff com ombro M4 (1503-xxxx): nomes trazem dois números para OD e para comprimento ("6-8mm OD, 10-8mm Length"); o significado de cada número não foi confirmado, então o cartão mostra os números como estão no nome.
- Espaçadores: resolvido pelas páginas da goBILDA. 1512/1514 = alumínio anodizado (descontinuados); 1521/1522 = aço zincado (atuais). Séries 1502/1506 não conferidas uma a uma.
- Yellow Jacket 5202-0002-00xx x 5202-2402-00xx: conferido na goBILDA. A 5202-0002 é a caixa antiga (descontinuada); a 5202-2402 é a mesma redução com caixa nova, maior (Ø 36 mm). O cartão diz isso.
- Standoff inox 1523-0008-0430 entrou na família dos standoffs M4; o nome não diz o tamanho do pacote (os outros são 4 un.).
- goBILDA: muitos arquivos mostram 0,0 MB (tamanho zero no manifesto).
- Famílias grandes foram quebradas em cartões de 5 a 12 variações (espaçadores por furo×Ø ext. e faixa de comprimento; eixos REX E-clip por Ø e comprimento; Yellow Jacket por série; standoffs por faixa de comprimento; corrente em anéis e elos; tubos por diâmetro; canais por nº de furos). Ficaram avulsos: standoff inox 1523-0008-0430, corrente de 1 m 3308-0008-1000, espaçador 1502-0005-0100 e tubo p/ porca quadrada 4101-1014-0300. (2109-4012-0880 e -1200 entraram na família do eixo REX 12 mm com E-clip: a página confirma o E-clip, só o nome da loja não diz.)
- Famílias automáticas divididas por tipo (aparência diferente): ION #35 (com hub x usinada), ION #25 (com hub x usinada x placa MAXSpline), Stealth Wheel x Sushi Roller, NeveRest Hex por comprimento de eixo. Os cartões novos ainda usam a foto única da página original, que mostra os tipos juntos; foto própria por tipo fica pendente. Ficaram grandes de propósito (só mudam o número): 20DP 1/2" Hex (28), 20DP MAXSpline (21), parafuso #10-32 (17), U-Channel Bundle (18, itens do kit).

### Achados nas famílias de peças avulsas WCP e AndyMark — Claude
- AndyMark "375 FW" (engrenagens 20 DP): o cartão mostra "FW 375" como está no nome da loja; a busca sugere largura de face de 0,375 in, mas não confirmei para cada código.
- am-4393 e am-4711 (mesmo nome): são peças diferentes. Pelos PDFs/stemOS, am-4393 é com alívio de peso (95,2 g) e am-4711 é maciça (167,8 g); a família das engrenagens 375 FW foi separada em "com alívio de peso" e "maciça" (19 códigos). Erro da stemOS: am-3646 aparece como 24T, mas o PDF diz 21T (o catálogo usa 21T).
- Cubos AndyMark: "bearing" = furo para rolamento; "blank" = sem furo (rótulos corrigidos). am-4124 tem 2 PDFs; não conferi se são dele. Inserto "Kraken Spline" = SplineXS Kraken (rótulo corrigido).
- Engrenagens com chaveta de 8 mm: "500FW", "14.5PA" e "CIM Gear" aparecem como "Nome da loja", sem interpretar.
- WCP: pinhões 1006–1016 trazem "distância entre centros N dentes"; mostrei como está. WCP-1016 tem furo redondo de 8 mm (os outros, SplineXS 8 mm).

### Peças que só diferiam pelo código — conferidas nas páginas da goBILDA — Claude
- Muitas dessas são a mesma peça em versão antiga (descontinuada) e nova; a página da goBILDA diz "DISCONTINUED / replaced by". Os cartões agora mostram "série XXXX (descontinuada)" ou "(atual)" e a diferença real:
  - Polia dentada 5 mm HTD (3414 → 3417): a nova (3417) tem 4 furos no padrão 16 mm, contrafuros e ressalto para rolamento; a antiga (3414) não. Entraram também as de furo D 6 mm. Polia 3 mm HTD 18T: 3404 → 3419, ambas descontinuadas (a 3419 agora é vendida na ServoCity), mesmo peso (8,1 g); a 3419 tem ressalto para rolamento.
  - Rolamento com flange 14 mm: 1601-0014-0006 (inox, 3,3 g, descontinuado) → 1611-0514-0006 (aço de alto carbono, 3 g); 1601-0014-0008 (4 mm de espessura, descontinuado) → 1611-0514-0008 (5 mm).
  - Hyper Coupler D 6 mm → hex 5 mm: 4006 (26 g, descontinuado) → 4007 (16 g). Os demais 4006/4007 foram juntos num cartão só.
  - Hyper Hub: 1310 (25 g) x 1313 (31 g, mais longo, braços com ombro e 4 furos extras no padrão 32 mm). São duas famílias, com o título dizendo isso.
  - Eixo REX 12 mm inox: 2102-0012-0120 e -0080 descontinuados; a série 2109 (com E-clip) é a atual.
  - Espaçador de padrão Ø 32 mm: 1505 (atual) e 1511 (descontinuado; substituído pelo adaptador Tetrix 1206-0016-0011) agora estão no mesmo cartão.
- goBILDA V1 (Servo Commander 3109-0004-0001, Mecanum Mixer 3109-0001-0001, XT30 PDB 3108-2833-0801, Servo Monitor 3109-0005-0001): descontinuados, substituídos pelos -0002; o nome já traz "[V1]".
- REV: REV-41-2080 x 2082 e REV-21-2110 x 2124 já aparecem com o nome da variante da REV (2082 é, na página da REV, o UltraPlanetary Face Mount Spacer, apesar do nome do catálogo); REV-41-1452 são duas peças diferentes com o mesmo código (suporte de rolamento 12 mm e Punch Tube 1 m), os nomes já diferem.
- Ainda por conferir: 2800-0004-0016 ("250 Pack", provável erro de digitação no nome) e Swerve X2c (8 linhas com o mesmo código).

### Famílias de peças avulsas goBILDA/REV/WCP/AndyMark/Axon (segunda rodada) — Claude
- Criei ~150 famílias novas a partir das peças que estavam sozinhas (servos, ServoBlocks, suportes, cubos, mancais, espaçadores, calços, rolamentos, colares, acopladores, rodas dentadas, polias, engrenagens, rodas, fusos, barras roscadas, parafusos, BECs, placas de energia etc.). Chaves `gbz-NNN` e `oth-NNN` em `familias_nomes.json`.
- Hitec servo linear HLS12: o nome da loja diz "16.1mm sec"; interpretei como mm/s (a velocidade cai quando o empuxo sobe), mas não confirmei na página.
- Os nomes do manifesto dos reguladores BEC e de alguns itens terminam cortados ("[V1", "Connecto"). A versão (V1/V2) dos 3119-2829-0206/-0030/-4444-0206 não aparece; ficaram sem versão.
- Pares V1/atual (Mecanum Mixer, Servo Commander, Servo Monitor, PDB XT30, Pinpoint V1/V2) agora estão no mesmo cartão com o rótulo; não conferi uma a uma a diferença física.
- Ficaram avulsas de propósito (sem par parecido): câmeras, baterias, sensores, pneus (Leopard, Cougar, Paddle, Truggy: aparências diferentes), porcas de fuso (5 tipos diferentes), dobradiças, correntes, kits e motores 5000-x, além da maioria de REV/AndyMark/CTR/SDS (produtos únicos). REV-41-2080 x 2082 e REV-41-1452 seguem com o nome da variante.

### Achados na revisão dos títulos das famílias (lotes 13–24) — Claude
- [x] Fotos que não carregam: REV-41-1608, Studica 70018, Axon MK2, fusíveis CTR, eixo MAXSpline 47 in (REV-21-2520/6520). → Conferido: todos carregam (Axon MAX MK2 e eixos 47 in com foto nova em `dados/fotos_pecas.json`).
- [x] Tamanho 0 no manifesto (o cartão mostra 0,1 MB; o arquivo real é maior, ex.: REV-41-1600 tem 37 MB): goBILDA 1309-0016-0004, 1314-0016-0004/0006/0125, 2303-1006-0024, 2320-4008-0024; REV-11-1850, 1852, 1856, 1956; REV-21-2101/2102/2103; REV-31-1153, 1230, 1425, 1462, 1505, 1595, 1596; REV-41-1600, REV-41-2080; roda de tração ION 4 in MAXSpline. (Antes listados: REV-41-1846, 1907, 1368, REV-21-3640, 3535 — não aparecem mais com 0.) → Corrigido: o site da REV manda o tamanho só no cabeçalho `x-bc-content-length` (o `adicionar_stemos.py` agora lê); os zips da goBILDA foram abertos. Nenhuma entrada sem tamanho.
- [ ] Colares para fuso 3504: os dois arquivos têm 23,1 MB iguais e estão na categoria "Screws".
- [x] Open goRAIL usa as mesmas fotos do goRAIL. → Não procede: as fotos são da série 1118 (perfil aberto de um lado), nenhuma em comum com o goRAIL.
- [ ] Roda dentada 3306-1006-0008: material não informado na página.
- [ ] Servo gearbox Stingray/Shark: o torque estava no campo "Material" e a rotação em "Eixo"; agora tudo fica em "Medida" (torque · RPM · s/60° · curso).
- [ ] Controlador 2×40 A (3105-0201-0040): a goBILDA diz que **não é permitido na FTC**; o cartão avisa.
- [ ] Peças descontinuadas encontradas nesta etapa (cartão avisa): controlador 1×15 A, colar de alumínio 2906, grampos de correia 3409-0001/0003, polia tensora GT2 3427-0001, Pinpoint V1 (o V2 tem porta USB), Mecanum 100 mm.
- [x] Fotos herdadas da página do kit depois da separação: motor NEO Vortex (foto mostra o eixo), insertos do Through Bore Encoder (foto mostra o encoder), saída MAXPlanetary REV-21-2104, estágio de entrada e acopladores MAXPlanetary (foto do redutor inteiro), acessórios do HLS12 (foto do servo), chaveta × anel de retenção 8 mm, acessórios de servo ION, adaptador de para-choque AM14U5, parafusos M3, cartucho de saída V1 e placa do motor 550 do kit UltraPlanetary (foto do motor com redutor). Precisam de foto própria. → Feito: foto da variante na REV ou imagem feita do STEP (`dados/fotos_pecas.json`, `fotos/`).
- [ ] Kit UltraPlanetary (REV-41-1600-ALL-PARTS): o arquivo REV-41-1604 é o cartucho de saída antigo (2019). Hoje o kit vem com o REV-41-1615 (saída V2), que tem a mesma forma. Os dois ficaram numa família (V1/V2).
- [x] Roda Stealth e rolo Sushi (AndyMark) usam a mesma foto (todas as rodas e rolos juntos). Precisam de foto própria. → Imagem feita do STEP de cada uma (o site da AndyMark bloqueia acesso automático).
- [ ] Motores NeveRest com eixo hexagonal: eram 3 famílias (eixo de 1, 2 e 3 in); agora são uma só, porque só muda o comprimento do eixo e a redução.

### Revisão das peças avulsas (198 nomes escritos à mão, cartão olhado antes e depois) — Claude
- [x] Fotos herdadas: extrator de disjuntor do PDH (foto do PDH), espaçador frontal do UltraPlanetary REV-41-2082 (foto da caixa de 90° Ultra). → Imagem feita do STEP.
- [x] WCP-0585 (catraca): a foto parece a placa de retenção de rolamento; conferir. → Conferido renderizando o STEP: a foto bate com o arquivo.
- [ ] WCP-0733 e a família de engrenagens de aço com alívio (wcp-gb): a 0733 (18T) ficou avulsa; ver se é do mesmo tipo.
- [ ] Placas roscadas goBILDA 2814-0016-0008 (M8 × 1,25) e 2814-0016-0250 (1/4-20) agora são uma família.

### Famílias juntadas (mesma peça dividida em páginas por faixa de tamanho) — Claude
- [x] 43 grupos de famílias com o mesmo nome viraram um cartão só (400 → 330 famílias): canais e vigas goBILDA, goRAIL e Open goRAIL, goTUBE, parafusos, standoffs, espaçadores, eixos, tubos, correntes, engrenagens, rodas dentadas, motores Saturn e Yellow Jacket (24/80 mm), rodas Mecanum 96/140 mm, coroas AndyMark #25/#35. Opção `"juntar"` em `dados/familias_nomes.json`; o que era igual em todas as partes fica no cartão e o resto vai para cada variação.
- Ficaram separadas as de aparência diferente: mancais e suportes de aperto (1/2 lados, 1/2 postes), placas de grade de alumínio × aço, rodas Omni, polias HTD 3 × 5 mm, engrenagens REV 20DP (spline, hex, MAXSpline), suportes Motion plástico × metal, coroas WCP aço × alumínio, eixo REX aço × alumínio, coroas DUO, espaçadores de alumínio × aço × plástico.

