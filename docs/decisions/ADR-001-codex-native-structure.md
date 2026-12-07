# ADR-001 — Estrutura nativa do Codex para o job-application-agent

- **Status**: Aceito
- **Data**: 2026-12-06
- **Decisão por**: Davi
- **Implementado por**: Claude Code

## Contexto

O spec `docs/specs/ENG-001.md` exige que o agente use os mecanismos
nativos do Codex, sem desenvolver framework próprio, API REST ou aplicação
web. A estrutura proposta no spec sugeriu `.agents/skills/<skill>/`, mas
precisou ser validada contra a documentação oficial atualizada do Codex.

Foi consultada a documentação oficial em:

- [Build skills](https://learn.chatgpt.com/docs/build-skills)
- [Customization](https://learn.chatgpt.com/docs/customization/overview)
- [Config reference](https://learn.chatgpt.com/docs/config-file/config-reference)

Também foram inspecionados plugins instalados localmente em
`~/.codex/plugins/cache/` (work-pets, visualize, documents) para
confirmar o padrão real.

## Decisão

O repositório adota as três convenções nativas do Codex, sem camadas
adicionais:

1. `AGENTS.md` na raiz, com as instruções operacionais compartilhadas do
   projeto.
2. Skills em `.agents/skills/<nome>/SKILL.md`, com frontmatter YAML
   contendo apenas `name` e `description` (padrão oficial).
3. Config por projeto em `.codex/config.toml`, com o projeto declarado
   como `trusted` no config global do usuário em `~/.codex/config.toml`.

O repositório não é distribuído como plugin do Codex. Nenhum
`.codex-plugin/plugin.json` é criado porque o projeto não precisa ser
instalável via marketplace; é consumido diretamente abrindo o diretório
no Codex CLI.

### Progressive disclosure

A documentação oficial confirma que o Codex lê apenas o frontmatter de
cada `SKILL.md` durante a descoberta, e carrega o corpo da skill somente
quando ela é selecionada. O orçamento padrão do catálogo inicial é 2% da
janela de contexto, com teto de 10000 tokens. As descriptions são
otimizadas para serem curtas, com gatilhos claros e exclusões explícitas.

### Candidato real desde o início

O spec sugeriu "aguardar o fornecimento do currículo real para cadastrar
o primeiro candidato". A direção do projeto é usar diretamente a
candidata Alicia Delgado, cujo currículo em LaTeX já estava disponível em
`curriculo/curriculo_alicia_delgado.tex`. Não foi criado candidato
fictício porque não há dado fictício no projeto: todo o conteúdo é real.

### Templates LaTeX

- `templates/professional.tex`: migração do layout de duas colunas com
  foto e sidebar já existente para a Alicia, generalizado com
  placeholders que aceitam qualquer candidato.
- `templates/ats.tex`: layout de coluna única, sem fotografia, otimizado
  para parsers automatizados de currículo.

Ambos os templates aceitam `lang=pt` ou `lang=en`. As strings dos rótulos
(ex: "Experiência Profissional" vs "Professional Experience") ficam em
`templates/i18n/pt.json` e `templates/i18n/en.json`.

### Renderização dos templates

Os templates são renderizados por um script Python em
`.agents/skills/resume-generation/scripts/build_resume.py`, usando apenas
a stdlib. O motor de templating é uma substituição simples de
placeholders `@@KEY@@` para evitar colisão com a sintaxe de LaTeX (que
usa muito `{` e `}` e também `$`). Blocos repetitivos (experiências,
formação, skills) são expandidos por concatenação de fragmentos lidos
de `templates/partials/`.

### Compilação e validação

- Compilação: `tectonic -X compile` (self-contained, baixa pacotes LaTeX
  sob demanda).
- Validação do PDF: `pdftotext` extrai o texto e o script verifica que
  pelo menos N palavras-chave do `profile.json` aparecem no texto
  extraído (nome, email, cargos, empresas). Isso garante que o PDF tem
  texto selecionável e que não há letra renderizada apenas como imagem.

## Consequências

### Positivas

- O agente aproveita todos os mecanismos nativos do Codex sem
  reimplementar nada.
- Baixo consumo de contexto inicial graças ao progressive disclosure.
- Zero dependências externas em runtime (tectonic e pdftotext são
  binários locais; Python usa só stdlib).
- A estrutura é idêntica à proposta do spec, com validação formal de que
  segue o padrão oficial.

### Negativas

- Trocar de candidato exige passar o slug explicitamente ao agente.
- Migrações de schema do `profile.json` precisam ser manualmente
  propagadas aos candidatos existentes.
- O repositório não pode ser consumido como plugin do Codex em outros
  ambientes sem adaptação. Decisão consciente: o valor estratégico está
  no uso local do candidato.

### Riscos monitorados

- Se a documentação oficial do Codex mudar o diretório de descoberta de
  skills (hoje `.agents/skills/`), será necessário mover o conteúdo. A
  mudança seria mecânica.
- Se a sintaxe de `AGENTS.md` ou `SKILL.md` evoluir, as descrições
  precisarão ser revisadas. O frontmatter atual usa apenas `name` e
  `description`, que são os campos documentados e mais estáveis.

## Alternativas descartadas

- **Distribuir como plugin Codex** (`.codex-plugin/plugin.json`): adiciona
  burocracia sem benefício enquanto o projeto é privado e local.
- **Aplicação Node.js ou Python standalone**: violaria restrição
  arquitetural explícita do spec.
- **Framework próprio de orquestração**: violaria restrição explícita e
  aumentaria custo de manutenção.
- **Jinja2 ou Mako para templates**: introduz dependência externa sem
  benefício frente à substituição de placeholders que já resolve o caso.
