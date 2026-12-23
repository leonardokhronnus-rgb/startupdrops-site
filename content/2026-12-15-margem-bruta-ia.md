---
titulo: "Margem bruta: produtos de IA ficam em 45% a 53%; SaaS passa de 75%"
slug: a-margem-ia-nao-e-a-saas
hrefs_antigos: /artigos/a-margem-da-ia-nao-e-a-do-saas/
titulo_seo: "Margem bruta de IA e de SaaS: diferença e como calcular"
linha_fina: "Produtos de IA rodam com margem bruta média de 45% a 53%, contra 75% a 80% do software tradicional. Entenda por que, como calcular e o que fazer para recuperar margem."
editoria: artigos
formato: leitura
data: 2026-12-15 08:00
setor: Inteligência artificial
pais: Mundo
simbolo: "53%"
fonte: ICONIQ (State of AI 2026), OpenRouter (State of AI 2026), Bessemer Venture Partners, Forbes e Tomasz Tunguz
link_fonte: https://www.forbes.com/sites/neha-mehra/2026/12/07/how-to-keep-ai-inference-costs-from-eating-your-startups-margins/
empresas: [ICONIQ, OpenRouter, Bessemer Venture Partners, Theory Ventures, Lovable, Replit]
na_pratica: "Coloque o custo de inferência no custo do produto vendido, não em despesa de tecnologia, e calcule a margem bruta por cliente e por funcionalidade. Descubra quais clientes e quais usos consomem mais modelo do que pagam. Depois ataque pela engenharia: mande as tarefas simples para modelos menores, use cache e processe em lote o que não precisa de resposta imediata. Só então mexa no preço, cobrando por uso nas partes que mais custam."
imagem: /static/img/drops/2026-12-15-margem-bruta-ia.jpg
credito_imagem: "Imagem: Reprodução"
resumo:
  - "Produtos de IA têm margem bruta de 45% a 53%, contra 75% a 80% do software tradicional."
  - "A diferença vem do custo de processar cada pergunta e cada tarefa."
  - "Mandar cada tarefa para o modelo mais barato que dá conta dela é uma das formas de recuperar margem."
---
Durante duas décadas, quem investia em software se acostumou a uma regra simples: cada real de receita deixava de 75 a 80 centavos de lucro bruto. Era o que justificava múltiplos altos. A inteligência artificial quebrou essa regra, e muito fundador ainda não fez a conta.

## O número

Uma pesquisa da gestora ICONIQ com cerca de 300 executivos de empresas de software que constroem produtos de IA, publicada em julho de 2026, encontrou margem bruta média de 45% em 2025 nos produtos de IA, com projeção de 53% em 2026 e 59% em 2027. O software tradicional fica entre 75% e 80%.

Nas empresas que crescem mais rápido, a margem é ainda menor. A Bessemer Venture Partners chama de "supernovas" as startups de IA que chegam a US$ 40 milhões de receita recorrente no primeiro ano e US$ 125 milhões no segundo. A margem bruta média delas fica perto de 25%, e em alguns casos chega a ser negativa. Já as "estrelas cadentes", que crescem de forma mais estável, ficam perto de 60%. Estimativas da Sacra para 2025 colocam a Lovable em cerca de 35% e a Replit em cerca de 23%.

## Por que acontece

No software tradicional, atender um cliente a mais custa quase nada. Na IA, cada pergunta, cada documento resumido e cada tarefa de um agente consome inferência, o processamento do modelo, e isso custa dinheiro. Quanto mais o cliente usa, maior o custo. Se o preço é fixo por assinatura, o cliente que mais gosta do produto pode ser justamente o que dá prejuízo.

Há ainda custos que não aparecem na conta do modelo: busca de informação em bases do cliente, orquestração de várias chamadas, revisão humana das exceções e operação em produção. É comum a empresa olhar só a fatura da API e achar que a margem é melhor do que de fato é.

## Como calcular direito

A fórmula é a mesma de sempre: margem bruta é a receita menos o custo do produto vendido, dividida pela receita. A diferença está no que entra no custo. Inferência de produção, hospedagem do modelo, dados de terceiros usados para responder ao cliente e o time que revisa as respostas fazem parte do custo do produto, e não das despesas de pesquisa e desenvolvimento. Treinar um modelo novo, por outro lado, é investimento, e não custo do produto.

O passo seguinte é abrir a margem por cliente e por funcionalidade. É aí que aparecem os clientes que usam dez vezes mais que a média pelo mesmo preço e as funções que custam mais do que geram.

## Como recuperar margem

A boa notícia é que margem de IA virou resultado de engenharia, e não só de modelo de negócio. As principais alavancas, segundo análise publicada pela Forbes em 7 de dezembro, são:

- **Roteamento:** mandar cada tarefa para o modelo mais barato que dá conta dela. O investidor Tomasz Tunguz, da Theory Ventures, descreveu em 8 de dezembro uma arquitetura com três modelos (um de ponta, um intermediário e um que decide para onde mandar cada tarefa) que leva de 70% a 80% do trabalho dos agentes para modelos mais baratos.
- **Cache de prompts:** reaproveitar partes que se repetem em muitas chamadas, como instruções e documentos de referência.
- **Processamento em lote:** juntar tarefas que não precisam de resposta imediata e rodá-las de uma vez, com desconto.
- **Modelos abertos menores:** para tarefas específicas e repetitivas, um modelo pequeno ajustado costuma sair muito mais barato.
- **Cobrança por uso:** medir o consumo e cobrar a mais de quem usa muito, em vez de absorver o custo.

O preço da inferência também cai rápido. Segundo o relatório anual da OpenRouter, plataforma que distribui chamadas para centenas de modelos, publicado em 8 de dezembro, o preço médio por milhão de tokens pagos caiu 84% de janeiro a novembro de 2026, de US$ 0,88 para US$ 0,14. Mas o corte de preço dos laboratórios explica só uma pequena parte da queda: o principal veio do uso de cache, dos modelos abertos e de chamadas com muito mais texto de entrada do que de saída. Entre as chamadas feitas por agentes, a fatia de texto lida do cache subiu de 55% para 91% no ano.

E aqui está a armadilha. No mesmo período, o número de tokens pagos cresceu 52 vezes, e o gasto total, 8,4 vezes. O custo unitário despencou, mas a conta subiu, porque o uso explodiu, sobretudo com agentes, que passaram a consumir mais tokens que pessoas em fevereiro. Para quem precifica um produto de IA, a lição é clara: calcule a margem pelo uso que vai crescer, e não pelo custo por token de hoje.

## Por que importa?

Margem bruta é um dos números que mais pesam no valuation, porque define quanto de cada real de receita sobra para pagar o crescimento e virar lucro. Uma empresa de IA com 25% de margem não vale o mesmo múltiplo de receita que um software com 80%, por mais que cresça. Investidores e compradores já sabem disso e vão pedir a margem aberta, com a inferência dentro do custo. O fundador que chega com esse número calculado, entendido e com um plano para melhorá-lo negocia de outra posição. Crescer com margem de 25% não é um problema de produto. É um problema de financiamento, porque cada real de crescimento exige mais capital.
