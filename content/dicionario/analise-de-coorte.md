---
termo: "Análise de coorte"
curta: "Método que agrupa clientes pelo período em que entraram e acompanha o comportamento de cada grupo ao longo do tempo."
tambem: ["coorte", "cohort", "análise de cohort", "cohort analysis", "safra de clientes", "coortes"]
relacionados: ["churn", "nrr", "ltv", "cac", "unit-economics"]
categoria: "Vendas e clientes"
faq:
  - ["O que é uma coorte?", "É um grupo de clientes com algo em comum, quase sempre o mês em que começaram. A coorte de janeiro reúne todos que entraram em janeiro."]
  - ["Para que serve a análise de coorte?", "Para ver se os clientes ficam, por quanto tempo e quanto gastam. Mostra o que a média geral esconde, como a piora da retenção em clientes mais novos."]
  - ["Por que não basta olhar o churn mensal?", "Porque o número médio mistura clientes antigos e novos. A empresa pode estar crescendo e, ao mesmo tempo, perdendo os clientes novos mais rápido que antes."]
  - ["Que curva o investidor quer ver?", "Uma curva de retenção que cai nos primeiros meses e depois se estabiliza. Em receita, o melhor sinal é a coorte que volta a crescer com o tempo."]
aprofundar:
  - ["Guia de CAC, LTV e unit economics", "/artigos/cac-ltv-e-unit-economics-guia/"]
  - ["NRR, CAC e burn multiple: os números que o investidor vai pedir", "/artigos/numeros-o-investidor-vai-pedir/"]
  - ["Vai captar em 2027? Cinco números que o investidor vai pedir", "/artigos/cinco-numeros-olhar-antes-captar-2027/"]
atualizado: 2026-12-29
---
Análise de coorte é a forma de acompanhar grupos de clientes que entraram no mesmo período. Em vez de olhar a base inteira, a empresa segue cada turma mês a mês.

## Como montar

1. Separe os clientes pelo mês de entrada.
2. Para cada grupo, conte quantos continuam ativos em cada mês seguinte.
3. Monte a tabela em percentual do tamanho inicial.

## Exemplo

| Entrada | Mês 0 | Mês 1 | Mês 3 | Mês 6 |
|---|---|---|---|---|
| Janeiro | 100% | 85% | 70% | 62% |
| Fevereiro | 100% | 82% | 66% | 55% |
| Março | 100% | 78% | 60% | |

Aqui, cada turma nova retém menos que a anterior. O [churn](/dicionario/churn/) médio pode até parecer estável, mas a qualidade dos clientes novos está caindo. (Exemplo ilustrativo.)

## Coorte de clientes e coorte de receita

- **De clientes:** quantos continuam.
- **De receita:** quanto o grupo paga ao longo do tempo. Se os que ficam passam a comprar mais, a receita da coorte pode crescer mesmo com cancelamentos. É o que o [NRR](/dicionario/nrr/) resume.

## O que dá para descobrir

- Em que mês os clientes mais cancelam.
- Se mudanças de produto ou de preço melhoraram a retenção.
- Quais canais de aquisição trazem clientes que ficam.
- O [LTV](/dicionario/ltv/) real, e não o estimado.
- Em quanto tempo o [CAC](/dicionario/cac/) de cada turma se paga.

## Por que o investidor pede

É a prova de que o crescimento se sustenta. Uma curva que se estabiliza indica produto que retém. Uma curva que cai até zero indica que a empresa precisa repor toda a base o tempo todo.

## Erros comuns

- Olhar só a retenção média.
- Usar coortes pequenas demais para tirar conclusão.
- Misturar planos e perfis muito diferentes no mesmo grupo.
- Começar a medir só quando o investidor pede.
