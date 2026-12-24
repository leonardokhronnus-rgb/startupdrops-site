---
titulo: "Xendit vendeu o serviço antes de ter o produto e usou robôs de Lego"
titulo_seo: "Xendit: como vender antes de ter o produto pronto"
linha_fina: "A empresa de pagamentos da Indonésia atendeu os primeiros clientes apertando botões à mão, depois com máquinas de Lego. A história mostra quanto do produto precisa existir para começar a vender."
editoria: artigos
formato: leitura
data: 2026-12-24 11:00
setor: 5 min de leitura
pais: Indonésia
simbolo: "27 robôs"
fonte: "Entrevista de Moses Lo à Y Combinator"
link_fonte: https://www.youtube.com/watch?v=EgWnOHcr_XQ
empresas: [Xendit, Y Combinator]
resumo:
  - "A Xendit, empresa de pagamentos da Indonésia, vendeu o serviço antes de ter integração com os bancos."
  - "As primeiras operações foram feitas à mão e depois com 27 máquinas de Lego; a integração oficial levou cerca de 18 meses."
  - "A estratégia funciona quando o cliente recebe o que comprou, e tem limite em setores regulados."
na_pratica: "Escolha a parte do seu serviço que o cliente vê e faça só ela funcionar bem. O resto, execute à mão por algumas semanas e anote quanto tempo cada pedido consome. Automatize primeiro o que mais toma tempo. Se ninguém comprar nessa fase, você economizou meses de desenvolvimento."
imagem: /static/img/drops/2026-12-24-xendit-vender-antes-do-produto.jpg
alt_imagem: "Peças de Lego em máquina que aperta botões"
autor: Leonardo Brasil
rascunho: true
---
A Xendit processa pagamentos em sete países do Sudeste Asiático. No começo, porém, cada transferência dependia de alguém apertando os botões de um chaveiro de segurança do banco. O fundador, Moses Lo, contou essa história em uma [entrevista à Y Combinator](https://www.youtube.com/watch?v=EgWnOHcr_XQ), publicada no dia 22.

Convém lembrar que a aceleradora é investidora da empresa e que a versão é a do próprio fundador. Ainda assim, o caminho é útil para quem está decidindo quanto construir antes de vender.

## Dois erros antes do acerto

A primeira ideia era enviar dinheiro de Hong Kong para a Indonésia usando bitcoin. Ela venceu uma competição de universitários e levou a equipe para a turma de 2015 da Y Combinator. Não foi adiante.

A segunda foi uma carteira digital para pessoas transferirem dinheiro entre si. Chegou a 16 mil usuários em seis semanas, um número que muita startup comemoraria. Também não era o negócio.

O terceiro veio de um pedido. Em 2016, um amigo precisava de um jeito de fazer pagamentos automaticamente a partir do próprio sistema. A equipe disse sim e colocou a primeira versão no ar em um fim de semana. Havia um detalhe: não existia nenhuma integração com os bancos.

## O que havia por trás da tela

Para o cliente, o serviço parecia pronto. Ele enviava o pedido pelo sistema, e o pagamento era feito. Por trás, o trabalho mudou de forma várias vezes:

1. **À mão.** Os bancos exigiam um código gerado por um chaveiro eletrônico. Alguém da equipe apertava os botões e digitava o código a cada operação.
2. **Com Lego.** Quando os dedos não deram mais conta, eles montaram máquinas com peças de Lego para apertar os botões, e uma câmera para ler o código. Segundo Lo, chegaram a 27 máquinas em uma estante.
3. **Com improviso digital.** Depois vieram programas que operavam o site do banco e o envio de planilhas com lotes de pagamentos.
4. **Com integração de verdade.** O acesso oficial aos sistemas dos bancos só chegou cerca de 18 meses depois.

Se a Xendit tivesse esperado a quarta etapa para vender, teria passado um ano e meio sem cliente, sem receita e sem saber se alguém queria o produto.

## Por que funcionou

O improviso estava no lugar certo. O cliente não pagava pela tecnologia usada, e sim por um pagamento feito. A empresa entregou o resultado desde o primeiro dia e deixou a ineficiência do lado de dentro, onde só ela pagava a conta.

O trabalho manual também ensinou. Quem executa cada operação descobre onde o processo falha, o que o cliente reclama e qual etapa vale automatizar primeiro. É uma pesquisa de mercado paga pelo próprio cliente.

E a receita veio antes do investimento pesado. Com clientes usando, fica mais fácil convencer um banco a abrir seu sistema e um investidor a colocar dinheiro.

## Onde essa estratégia vira problema

Vender antes de ter o produto não é prometer o que não existe. A diferença está na entrega: se o cliente recebe o que comprou, no prazo combinado, o método interno é problema seu. Se ele não recebe, é propaganda enganosa.

Existem três limites:

- **Setor regulado.** Em pagamentos, crédito ou saúde, operar sem a autorização exigida é infração, e não improviso. No Brasil, as [regras do Banco Central para fintechs](/economia/bc-aperta-regras-fintechs/) ficaram mais duras neste mês.
- **Segurança.** Guardar senha de cliente ou acessar sistema de terceiros sem permissão cria um risco que nenhum contrato pequeno compensa.
- **Margem.** Trabalho manual custa caro. Se depois de um ano a operação ainda depende de gente para cada pedido, a empresa é uma prestadora de serviço, e [será avaliada como tal](/artigos/oaas-muitas-vezes-e-prestacao-de-servico-disfarcada-de-software/).

## O tamanho de hoje

Na entrevista, Lo fala em US$ 70 bilhões em pagamentos. Um comunicado da própria Xendit, de setembro, informa US$ 47,3 bilhões por ano. Mesmo no número menor, é uma empresa grande, com cerca de 600 funcionários.

Ele diz ainda que o código do começo poderia ser refeito hoje em uma semana, com ajuda de IA. É um palpite, mas reforça o ponto. Se construir ficou rápido e barato, a parte difícil passou a ser descobrir o que alguém quer comprar. E isso só se descobre vendendo.
