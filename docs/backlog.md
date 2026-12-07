# Backlog — Fases 3, 4 e 5

Este backlog organiza as fases do spec `docs/specs/ENG-001.md` que ainda
não foram implementadas. Cada fase lista as entregas esperadas, as
dependências, pontos de atenção e sinais de pronto. Nenhuma das fases
abaixo começa sem autorização explícita do usuário.

## Status geral

| Fase | Entrega                              | Status      |
|------|--------------------------------------|-------------|
| 1    | Agent Foundation                     | Concluída   |
| 2    | LaTeX Resume                         | Concluída   |
| 3    | Job Discovery and Matching           | Pendente    |
| 4    | Application Automation               | Pendente    |
| 5    | Scheduling and Reporting             | Pendente    |

## Fase 3 — Job Discovery and Matching

Skills a implementar:

### `job-discovery`

- Buscar oportunidades nas plataformas listadas em
  `preferences.platforms`: LinkedIn, Indeed, Gupy, Greenhouse, Lever,
  páginas oficiais de carreira.
- Normalizar os resultados em um JSON canônico com `title`, `company`,
  `location`, `work_mode`, `platform`, `url`, `description_raw`,
  `discovered_at`.
- Deduplicar oportunidades já conhecidas por `(platform, url)` e por
  hash do par `(company, title)`.
- Persistir em `data/<slug>/discoveries/YYYY-MM-DD.json`.
- Respeitar `excluded_companies` e `allowed_locations`.
- Não burlar paywalls, autenticação ou mecanismos anti-bot das
  plataformas.

Dependências:

- Investigar quais ferramentas nativas de navegação o Codex disponibiliza
  neste ambiente (`codex` + plugins instalados `browser@openai-bundled`
  e `chrome@openai-bundled` são candidatos).
- Mapear a hierarquia de ferramentas a usar e registrar em
  `docs/decisions/ADR-002-job-discovery-navigation.md` antes de codar.

Critérios de pronto:

- A skill retorna ao menos 5 oportunidades únicas quando executada
  contra uma plataforma com vagas públicas da candidata.
- A deduplicação impede que a mesma vaga apareça duas vezes em execuções
  consecutivas do mesmo dia.

### `job-matching`

- Analisar `description_raw` da vaga e compará-la com `profile.json`.
- Produzir `data/<slug>/matches/<vaga-id>.json` com:
  - `match_score` (0 a 100) representando estimativa interna de
    compatibilidade.
  - `requirements_met`: lista dos requisitos atendidos, com evidência
    apontando a experiência ou skill do profile.
  - `requirements_missing`: requisitos não atendidos.
  - `requirements_unverifiable`: requisitos impossíveis de aferir só
    pelo perfil.
  - `eliminatory_blocks`: motivos que impedem a candidatura (visto,
    senioridade, localização, idioma).
  - `rationale`: justificativa em texto, em PT e EN.
  - `recommendation`: `apply`, `review`, `skip`.
- Nunca inventar competências ou experiências para elevar o score.
- Explicar o score sempre que `recommendation` diferir do default
  esperado pela pontuação.

Dependências:

- A skill é chamada pelo agente (não por script determinístico), já que o
  raciocínio semântico fica no modelo. Script auxiliar apenas consolida
  os JSONs e aplica filtros estruturais (minimum_match_score,
  excluded_companies).

Critérios de pronto:

- 10 vagas de teste geram `match_score` consistente com revisão manual
  do usuário.
- Vagas com restrição eliminatória conhecida (ex: exige C1 em inglês)
  são corretamente marcadas como `skip` mesmo com score alto em outros
  critérios.

## Fase 4 — Application Automation

### `resume-tailoring`

- Adaptar `profile.json` para uma oportunidade específica sem inventar
  conteúdo:
  - Reordenar experiências para destacar as mais relevantes à vaga.
  - Realçar competências citadas na descrição.
  - Adaptar o resumo profissional.
  - Selecionar projetos pertinentes.
- Salvar a versão adaptada em
  `data/<slug>/tailored/<vaga-id>/profile.json` e gerar o currículo com
  `resume-generation` apontando para essa versão.
- Registrar o diff entre o profile base e o tailored em
  `data/<slug>/tailored/<vaga-id>/diff.md`.

Pontos de atenção:

- Toda adaptação precisa ser reversível e rastreável; o `profile.json`
  base em `candidates/<slug>/` nunca é alterado.
- A skill deve rejeitar adaptações que introduzam competência ou
  experiência que não exista no profile base.

### `job-application`

- Executar o fluxo de candidatura em uma plataforma dada uma oportunidade
  autorizada:
  1. Verificar se a vaga ainda está ativa.
  2. Consultar `application-tracking` para evitar duplicata.
  3. Selecionar o currículo gerado por `resume-generation`.
  4. Preencher o formulário com dados do profile.
  5. Responder às perguntas de screening usando
     `screening-answers.json`.
  6. Conferir o preenchimento antes do envio.
  7. Enviar quando o modo for `supervised` com aprovação ou
     `autonomous` com todos os critérios cumpridos.
  8. Registrar confirmação ou falha em `application-tracking`.
- Nunca burlar CAPTCHA, MFA, consentimento de cookies, termos de uso ou
  qualquer outra barreira.
- Em modo `supervised`, pedir confirmação a cada envio.
- Em modo `autonomous`, exigir todos os `autonomous_requirements` da
  `preferences.json`.

### `application-tracking`

- Consolidar o histórico em `reports/applications.json`.
- Cada registro contém:
  - `candidate_slug`, `company`, `title`, `url`, `platform`,
    `discovered_at`, `applied_at`, `match_score`, `resume_file`,
    `status`, `submission_confirmation`, `notes`, `errors`.
- Status permitidos: `discovered`, `drafted`, `submitted`, `interviewing`,
  `offered`, `rejected`, `withdrawn`.
- Gerar relatórios agregados por período (diário, semanal, mensal) em
  `reports/digests/YYYY-MM-DD.md`.
- Expor comando "verificar processos pendentes" que lista candidaturas
  em `submitted` ou `interviewing` sem atualização há mais de X dias.

Dependências:

- Fase 3 completa (para ter oportunidades a aplicar).
- Decisão arquitetural sobre persistência: SQLite local, JSON append-only
  ou arquivo por candidatura. Avaliar em ADR-003 antes de implementar.

## Fase 5 — Scheduling and Reporting

- Investigar mecanismos de automação periódica disponíveis no Codex:
  hooks `SessionStart`/`SessionEnd`, cron externo via LaunchAgent no
  macOS, ou plugin dedicado.
- Configurar buscas recorrentes (ex: diárias às 9h) que invocam
  `job-discovery` e `job-matching` em modo `discovery` e enviam resumo
  via notificação.
- Relatórios consolidados semanais em `reports/weekly/<data>.md`.
- Acompanhamento ativo dos processos: identificar candidaturas sem
  movimento, sugerir ações (follow-up, remover do pipeline).
- Integração opcional com calendários para registrar entrevistas
  agendadas, apenas após autorização explícita do candidato.

## Pendências menores

- Criar `docs/architecture.md` com visão de alto nível do fluxo entre
  skills.
- Adicionar suporte a certificações e projetos no template profissional
  (os campos já existem em `profile.schema.json` mas não são renderizados
  nos templates ATS e professional atuais; a Alicia não tem certificações
  cadastradas no momento).
- Permitir sobrescrever `templates/i18n/<lang>.json` por candidato para
  localizações específicas (ex: português de Portugal).
- Avaliar se faz sentido suportar PDF/A para currículos destinados a
  órgãos públicos.

## Quando iniciar cada fase

Nenhuma fase começa sem o usuário autorizar explicitamente. Ao receber a
autorização para iniciar, o Claude Code deve:

1. Reler esta entrada do backlog.
2. Verificar dependências listadas.
3. Criar o ADR correspondente em `docs/decisions/`.
4. Apresentar plano curto de implementação antes de codar.
5. Implementar com escopo mínimo.
6. Atualizar esta tabela de status ao concluir.
