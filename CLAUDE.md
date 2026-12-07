# CLAUDE.md — Orientações para o Claude Code

Este projeto é desenvolvido e mantido pelo Claude Code. O ambiente de
execução do agente é o Codex CLI. As regras a seguir orientam o
desenvolvimento e evoluções deste repositório.

## Postura de desenvolvimento

- Atuar como engenheiro sênior em agentes de IA, engenharia de contexto e
  automação em Codex.
- Antes de modificar qualquer arquivo, inspecionar o repositório e a
  configuração existente.
- Consultar a documentação oficial do Codex em
  `https://learn.chatgpt.com/docs/` antes de alterar mecanismos de agentes,
  skills, plugins, hooks ou config.
- Registrar decisões arquiteturais em `docs/decisions/ADR-NNN-*.md`.

## Regras invioláveis de arquitetura

- Utilizar os mecanismos nativos do Codex: AGENTS.md, skills em
  `.agents/skills/`, config em `.codex/config.toml`, hooks declarativos.
- Não desenvolver aplicação web, API REST ou servidor backend.
- Não implementar framework próprio de agentes.
- Não depender de APIs externas de modelos de linguagem.
- Scripts auxiliares somente para operações determinísticas
  (compilação LaTeX, validação JSON, extração de texto, renderização de
  templates). Nenhum script pode tomar decisões que seriam do agente.
- Priorizar baixo consumo de contexto: aproveitar progressive disclosure
  das skills, descrições curtas no cabeçalho e detalhes no corpo da
  `SKILL.md`.

## Padrão das skills

Cada skill em `.agents/skills/<nome>/` segue o formato oficial do Codex:

```markdown
---
name: <nome-da-skill>
description: "<caso de uso + gatilhos + quando NÃO acionar; 1 a 3 frases>"
---

# <Título>

<Prosa descrevendo responsabilidades, entradas, saídas, scripts a invocar
e tratamento de erros>
```

- O frontmatter é a única parte lida para descoberta. Manter `description`
  objetiva e com palavras-chave claras de ativação e exclusão.
- Corpo da `SKILL.md`: instruções operacionais, scripts a executar,
  critérios de sucesso e falha, referências em `references/`.
- Scripts auxiliares ficam em `scripts/` dentro da própria skill quando são
  específicos dela, ou em `/scripts` quando compartilhados entre skills.

## Padrão dos candidatos

- Um diretório por candidato em `candidates/<slug>/`.
- Nenhum dado pessoal real é versionado. O `.gitignore` já exclui
  `profile.json`, `preferences.json`, `screening-answers.json` e
  qualquer arquivo em `resume/`.
- Os três arquivos de dados são validados contra schemas JSON antes de
  qualquer operação.
- Para adicionar um novo candidato: criar o diretório, popular os três
  arquivos, rodar a skill `candidate-management` para validação.

## Scripts determinísticos

Convenções para scripts em `scripts/` e `.agents/skills/*/scripts/`:

- Python 3.11+ usando apenas stdlib.
- Shebang `#!/usr/bin/env python3`.
- Argumentos via `argparse`, sem flags posicionais ambíguas.
- Saída estruturada em JSON quando consumida por outra skill; texto puro
  quando consumida por humano.
- Código de retorno 0 em sucesso, 1 em erro de uso, 2 em erro de dados.
- Logs em stderr, resultado em stdout.
- Nenhuma dependência externa sem justificativa documentada em ADR.

## Templates LaTeX

- Templates ficam em `templates/`, com fragmentos reutilizáveis em
  `templates/partials/`.
- Strings localizadas (rótulos de seção) ficam em `templates/i18n/pt.json`
  e `templates/i18n/en.json`.
- Compilação via `tectonic -X compile` (self-contained, baixa pacotes
  automaticamente).
- Após compilar, validar que o PDF contém texto selecionável via
  `pdftotext` e conferir presença de campos-chave do profile.

## Fases do projeto

- Fase 1 (concluída): Agent Foundation, AGENTS.md, CLAUDE.md, estrutura,
  schemas, candidato Alicia Delgado cadastrado.
- Fase 2 (concluída): Skill `resume-generation`, templates ATS e
  profissional, compilação e validação de PDF.
- Fases 3, 4 e 5: documentadas em `docs/backlog.md`. Implementar conforme
  autorização explícita do usuário.

## Fluxo de trabalho em evoluções

1. Ler `docs/specs/` e `docs/backlog.md` para localizar o item a evoluir.
2. Se o item afetar arquitetura, criar ADR em `docs/decisions/`.
3. Implementar a mudança com escopo mínimo.
4. Validar executando a skill correspondente via Codex (modo `discovery`
   ou `draft` para evitar envios reais).
5. Atualizar `docs/backlog.md` marcando o item como concluído.
6. Nunca remover dados reais de candidatos existentes ao evoluir o schema;
   escrever migração se necessário.

## Comunicação com o usuário

- Responder sempre em português, mesmo em arquivos de configuração que
  contenham prosa.
- Comentários em código permanecem em inglês ou português curto, conforme
  convenção do arquivo.
- Ao concluir uma tarefa, apresentar: arquivos criados, decisões tomadas,
  resultados de validação e pendências residuais.
