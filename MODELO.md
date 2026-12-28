# Modelo de drop

Cada drop é um arquivo `.md` dentro da pasta `content/`, com nome `AAAA-MM-DD-assunto.md`.
O cabeçalho fica entre as linhas `---`. Depois dele vem o texto, em Markdown.

```
---
titulo: Título do drop
linha_fina: Uma ou duas frases que resumem e dão contexto.
titulo_seo: (opcional) Título mais completo que aparece só no Google, até ~70 caracteres. Sem ele, o site tenta juntar o título com o começo da linha fina.
editoria: rodadas          # rodadas | modelos | economia | artigos
formato: coluna            # só em artigos: coluna | leitura | playbook | dados
data: 2026-11-11 09:00
autor: Leonardo Brasil     # opcional (padrão: Redação StartupDrops)
setor: Fintech             # opcional: só use quando acrescentar informação (setor da rodada, tema do artigo)
imagem: /static/img/2026-11-11-assunto.jpg   # opcional; sem imagem, o site mostra o bloco com o símbolo
simbolo: 2,7×              # opcional: texto curto do bloco visual (ex.: YC↗, 13,75%, R$30M)
credito_imagem: Ilustração StartupDrops      # opcional
hrefs_antigos: ["/rodadas/endereco-antigo/"]   # opcional: endereços antigos desta matéria (título ou editoria mudou depois de publicada); viram redirecionamento
fonte: Pipeline Valor      # quem apurou
link_fonte: https://...    # link para o original
valor: R$ 30 milhões       # rodadas: valor da rodada ou da transação
valuation: R$ 150 milhões  # rodadas: valuation, se divulgado ou estimado
deal_da_semana: true       # marca o Deal da Semana (aparece em destaque na home)
leitura_valuation: Texto da leitura de valuation do deal.
empresas: [Empresa A, Fundo B]
destaque: true             # coloca o drop como manchete da home
na_pratica: O que muda para o fundador e o que ele pode fazer.
posicao: manchete         # opcional: manchete | lateral-1 | lateral-2 | card-1 ... card-9
rascunho: true             # opcional: não publica enquanto estiver true
---
A notícia: o que aconteceu, quem, quanto e quando. Dois ou três parágrafos curtos.

## Por que importa?
O que esse fato diz sobre o mercado e por que o fundador deveria se importar.
```

## Estrutura das matérias (Deals, Tendências, Economia)

Toda matéria segue a mesma ordem na página:

1. **A notícia**: o texto logo depois do cabeçalho.
2. **Por que importa**: a seção `## Por que importa?`.
3. **Insight**: o campo `na_pratica`, que aparece na faixa destacada com o título INSIGHT.
4. **Fonte**: os campos `fonte` e `link_fonte`, que aparecem no fim como "Com informações de ...".

O site não publica uma matéria dessas editorias se faltar qualquer uma das quatro partes. No Deal da Semana, a leitura de valuation entra entre "Por que importa" e "Insight".

Artigos (colunas, leituras, playbooks) têm estrutura livre.

## Em resumo (opcional, recomendado)

Campo `resumo` no frontmatter: lista de 2 a 4 frases curtas com os fatos principais (valor, quem, o que muda). Aparece num quadro "EM RESUMO" antes do texto.

## Fonte

Quando houver, cite a fonte primária (comunicado da empresa, release, blog oficial, documento público) em `fonte`/`link_fonte`, em vez de outro veículo. Fale com a empresa ou use falas oficiais para ter citação direta.

## Pautas recebidas (triagem)

Vira matéria editorial (gratuita): captação, aquisição, venda de participação, número novo de receita/clientes, entrada em mercado, troca de comando, dado próprio. Autopromoção (lançamento de funcionalidade, prêmio, evento, contratação, parceria sem números) não vira matéria, salvo se a empresa for grande ou o fato tiver peso real para o mercado. Nos demais casos, responder oferecendo os pacotes de divulgação (/anuncie/#divulgacao), que saem como patrocinado.

## Links no texto

- Só a empresa principal da matéria (a primeira da lista `empresas`) leva link, para o site dela.
- Investidores, fundos e outras empresas citadas ficam sem link. O build remove sozinho o link de qualquer nome que esteja em `empresas` depois do primeiro.
- O link para a fonte ("segundo o Startups") continua.

## Assinatura

As matérias saem assinadas por Leonardo Brasil (padrão em `config.AUTOR_PADRAO`). Branded content sai como "Redação StartupDrops".

## Campos opcionais de SEO e imagem (desde 22/12/2026)

- `titulo_seo`: título para o Google, mais descritivo que o título curto do site.
- `titulo_social`: título para LinkedIn, WhatsApp e redes (og:title). Sem ele, vale o título do site.
- `descricao`: meta description própria. Sem ela, vale a linha fina.
- `imagem_social`: imagem de compartilhamento diferente da foto da matéria (caminho em /static/...).
- `alt_imagem`: descrição da foto principal para leitores de tela e buscadores. Sem ela, vale o título.
- `imagem_ia: true`: ilustração gerada por IA; o crédito vira "Imagem ilustrativa gerada por inteligência artificial."
- `atualizado: 2026-12-23 10:30`: só depois de mudança relevante no conteúdo. Nunca para "renovar" a data.

## Base de deals (content/relatorios/rodadas-investidores.json)

Base única: toda operação noticiada (rodada, dívida, M&A, IPO, fundo) é lançada só em `rodadas-investidores.json`.
A página Base de Deals, os perfis, os setores, o ranking e o StartupDrops Data são gerados dela.
Não lance nada em `base-de-deals.json` (aposentado em 23/12/2026). Em M&A, `investidores` é o comprador.
Campo `operacao`: mesmo identificador em matérias diferentes sobre a mesma transação, para ela contar uma vez.

Total captado = equity + dívida. Aquisições, IPOs e fundos de gestoras ficam à parte (metodologia.py).
Campos opcionais por operação: `natureza` (equity, divida, misto, ma, ipo, fundo; sem o campo é deduzida do tipo),
`status: estimado`, `recompra_usd`, `linha: true` (limite de crédito), `gestora` (para fundos), `rodada_id` (liga a extensão à rodada original), `nota`.

Campos de sede, subsetor e valuation (desde 24/12/2026). Preencha em toda operação nova, sempre que a matéria ou a fonte disser:
- `cidade` e `uf`: sede da empresa no Brasil (ex.: `"cidade": "Criciúma", "uf": "SC"`). Se a fonte só disser o estado ("startup paranaense"), preencha só `uf`. Não deduza a cidade. Fontes aceitas, nesta ordem: a matéria, o endereço no rodapé do site oficial e o município do CNPJ na Receita Federal.
- `setor`: a mesma empresa leva sempre o mesmo setor em todas as operações. Antes de cadastrar uma operação nova, veja o setor já usado para a empresa. A auditoria avisa quando houver diferença.
- `subsetor`: só para fintechs e empresas de IA, de software B2B e de saúde, e só das listas fechadas em `entidades.SUB_FINTECH`, `entidades.SUB_IA`, `entidades.SUB_SOFT` e `entidades.SUB_SAUDE`. Ele alimenta os mapas de mercado em /data/mapas/. A logo de cada empresa no mapa vem do domínio cadastrado em `content/empresas.json`; sem domínio, a empresa aparece só com o nome. Na dúvida, deixe vazio: a empresa aparece em "Outras".
- `valuation`: só quando divulgado, no mesmo formato do valor (ex.: `"US$ 1,2 bi"`, `"acima de R$ 1 bi"`). Nunca estime. Só em captações, não em M&A.
- Em M&A, sempre preencha o comprador em `investidores`. Em captações, preencha `estagio` quando a fonte disser.
- Site da empresa: cadastre o domínio oficial em `content/empresas.json` (`dominios`), só quando confirmado na matéria, na fonte ou no próprio site. Ele mostra a logo e o link na página da empresa.
A auditoria confere estado válido, cidade com estado, formato do valuation e subsetor de fintech dentro da lista.

- `vinculo: StartupHero` (ou `Elevu`): obrigatório quando a empresa principal da matéria é cliente da StartupHero ou da Elevu. Mostra o aviso de transparência no fim do texto.
- Imagens com crédito "Ilustração StartupDrops", "Imagem: StartupDrops" ou "gerada por IA" mostram automaticamente "Imagem ilustrativa gerada por inteligência artificial."

## Selos editoriais

Campo opcional `selo` no cabeçalho da matéria: `exclusivo`, `entrevista`, `analise` ou `estudo` (Estudo StartupDrops Data). Use só quando a matéria tiver apuração, entrevista, análise ou dado próprio. O selo aparece na matéria e nas listas.
