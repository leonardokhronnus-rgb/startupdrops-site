---
titulo: "Google confirma roubo de código do Gemini 4 em ataque no Natal"
titulo_seo: "Google confirma roubo de código do Gemini 4 em ataque hacker"
linha_fina: "O invasor usou uma falha ligada à credencial de um funcionário e entrou em um ambiente de testes. A empresa diz que dados de clientes não foram acessados."
editoria: modelos
data: 2026-12-30 10:52
setor: Cibersegurança
pais: Estados Unidos
simbolo: "24 e 25/12"
fonte: "Google"
link_fonte: https://blog.google/innovation-and-ai/technology/safety-security/unauthorized-exfiltration-testing-environment/
empresas: [Google]
na_pratica: "Peça hoje uma lista de todos os ambientes de teste da empresa e de quem tem acesso a cada um. Apague os que ninguém usa, retire os acessos de quem saiu e exija segunda etapa de login nos demais. Se algum deles tiver dados reais de clientes, troque por dados fictícios."
imagem: /static/img/drops/2026-12-30-gemini-codigo-roubado.jpg
alt_imagem: "Ilustração de ladrão com gorro de Natal que foge de um cofre do Gemini 4 com um cubo de código"
credito_imagem: "Imagem: StartupDrops (gerada por IA)"
autor: Leonardo Brasil
---
O Google confirmou que um invasor copiou código de duas versões do Gemini 4, sua inteligência artificial. O ataque aconteceu nos dias 24 e 25 de dezembro e foi [divulgado pela empresa](https://blog.google/innovation-and-ai/technology/safety-security/unauthorized-exfiltration-testing-environment/) na terça-feira (29).

A entrada foi por um ambiente de testes, separado dos sistemas principais. O invasor explorou uma falha ligada à credencial de um funcionário. O Google não explicou que falha foi essa nem quem está por trás do ataque.

| O que o Google confirma | O que o Google diz não ter encontrado |
|---|---|
| Cópia de código do Gemini 4 Hydrogen | Acesso a dados de clientes e usuários |
| Cópia de código do Gemini 4 Carbon | Alteração nos modelos |
| Acesso do invasor já bloqueado | Participação de funcionários |

A empresa também não detalhou exatamente quais arquivos foram levados. Essa é a dúvida principal entre especialistas: copiar partes do código é grave, mas levar o modelo treinado inteiro seria muito pior. As autoridades americanas foram acionadas, e os produtos continuam funcionando.

## Por que importa?

O alvo foi uma das empresas mais protegidas do mundo, e a porta foi um ambiente de testes no feriado. É o tipo de lugar que quase toda startup tem e quase nenhuma vigia: uma cópia do sistema criada para experimentar algo, muitas vezes com senha simples e dados de verdade. O susto pesa também para quem usa IA de terceiros. Mesmo sem vazamento de clientes neste caso, vale saber quais informações da sua empresa estão em cada ferramenta e o que o contrato prevê se elas escaparem.
