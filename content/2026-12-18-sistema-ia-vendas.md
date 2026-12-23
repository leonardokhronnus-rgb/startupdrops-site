---
titulo: "Como montar seu sistema de IA para GTM"
titulo_seo: "Como montar um sistema de IA para marketing e vendas que melhora a cada uso"
linha_fina: "A maioria dos times usa IA prompt a prompt, e nada melhora de uma tarefa para a outra. Um consultor que trabalha sozinho no ritmo de cinco pessoas mostra como organizar o contexto em quatro camadas."
autor: Leonardo Brasil
editoria: artigos
formato: leitura
data: 2026-12-18 11:30
setor: Inteligência artificial
pais: Estados Unidos
simbolo: "4 camadas"
fonte: Growth Unhinged (Matteo Tittarelli, Genesys)
link_fonte: https://www.growthunhinged.com/p/how-to-build-your-ai-gtm-system
empresas: [Genesys, Anthropic, Pivot, Archive.com]
na_pratica: "Antes de escrever prompts melhores, escreva o que a IA precisa saber sobre o seu negócio: um arquivo com perfil de cliente, concorrentes, posicionamento, mensagens e tom de voz. Guarde numa pasta que toda tarefa de IA lê antes de começar e atualize a cada trimestre com o que aparece nas calls de venda. Comece pelo perfil de cliente, que é o que mais envelhece."
imagem: /static/img/drops/2026-12-18-sistema-ia-vendas.jpg
credito_imagem: "Imagem: StartupDrops (gerada por IA)"
resumo:
  - "Usar IA comando por comando não acumula aprendizado entre uma tarefa e outra."
  - "O consultor Matteo Tittarelli organiza o trabalho em quatro camadas, começando pelo contexto do negócio."
  - "O ganho veio quando ele parou de buscar o comando perfeito e montou um sistema."
---
Matteo Tittarelli é fundador da Genesys, consultoria de marketing de produto que atende startups de software da fase seed até empresas compradas por fundos de private equity. Ele trabalha sozinho e diz entregar no ritmo de um time de cinco pessoas. O ganho, segundo ele, só apareceu em janeiro de 2026, quando parou de buscar o prompt perfeito e passou a montar um sistema no Claude Code. Ele explicou o método no Growth Unhinged, newsletter de Kyle Poyar, em junho.

## O problema

Tittarelli começou como quase todo mundo: colando entrevistas de clientes, notas de vendas e modelos num projeto do Claude e escrevendo comandos cada vez mais longos. Funcionava, mas nada ficava guardado entre uma sessão e outra. Cada material novo começava do zero e nenhum deixava o próximo melhor.

Ele aponta três sintomas que aparecem em quase todo time:

- **Perfil de cliente velho:** as dores que estão no material de vendas já não são as que o cliente sente, e ninguém percebeu porque ninguém atualizou com as calls recentes.
- **Posicionamento parado:** a distância para o concorrente cresce a cada trimestre sem revisão, até virar um projeto de seis semanas que ninguém tem tempo de fazer.
- **Voz da marca diluída:** o fundador posta de um jeito, o agente de IA posta de outro, e a marca passa a soar como qualquer uma.

## As quatro camadas

- **Contexto:** a base. Um arquivo principal que explica o negócio, as regras e onde está cada coisa, e pastas fixas para perfil de cliente, concorrentes, posicionamento, mensagens e marca. Esses arquivos são gerados a partir do site da empresa e das transcrições de calls de venda, e toda tarefa de IA lê deles.
- **Habilidades:** instruções prontas para cada tarefa, como pesquisa de concorrentes, posts para o LinkedIn, anúncios, prospecção ou análise de vendas ganhas e perdidas. Cada uma sabe o que precisa receber, o formato da entrega, como é um bom exemplo e em que pasta guardar o resultado.
- **Orquestração:** agentes que decidem qual habilidade rodar e quando. Um exemplo dele: um agente vê que a análise de vendas ganhas e perdidas não roda há cinco semanas, roda com as calls mais recentes e manda o resultado para atualizar o perfil de cliente, sem ninguém pedir.
- **Integrações:** conexões com as ferramentas da empresa, para puxar dados (CRM, gravações de calls, bases de prospecção) e publicar resultados (agendador de posts, anúncios, e-mail).

Dois arquivos ajudam a IA a lembrar: um de memória curta, com o que mudou desde a última sessão, e um de memória longa, com o histórico. Toda sessão lê os dois antes de começar e escreve neles depois de qualquer ação importante.

## Na prática

O exemplo de Tittarelli é a Pivot, startup de compras corporativas que mudou a marca para a rodada Série B. Ele tinha feito três ferramentas para ela com IA. Em vez de editar uma por uma, atualizou o arquivo da marca uma vez e, numa única conversa com o Claude Code, aplicou fontes, cores e degradês novos nas três, sem mexer no texto nem nos componentes. O mesmo vale para mensagens, posicionamento e tom de voz: muda na base, muda em tudo.

## Por que importa?

A maioria das empresas usa IA como uma ferramenta de texto mais rápida, e o ganho para no primeiro resultado. O método de Tittarelli troca o foco do prompt para o contexto, que é o que faz o trabalho acumular. Para startups pequenas, com uma ou duas pessoas cuidando de marketing e vendas, é um jeito de ter a memória de um time maior. O cuidado é a manutenção: se ninguém atualizar o perfil de cliente e o posicionamento, a IA vai repetir em escala uma estratégia que já envelheceu.
