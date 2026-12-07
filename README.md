# alicia — Job Application Agent

Agente especializado em descoberta de vagas e automação de candidaturas,
construído sobre os mecanismos nativos do OpenAI Codex CLI.

## O que este repositório é

Um projeto Codex local que reúne:

- um agente `job-application-agent`, configurado via `AGENTS.md`;
- skills nativas em `.agents/skills/` que coordenam cada etapa do fluxo;
- schemas JSON para validar dados de candidatos;
- templates LaTeX para geração de currículos em PT e EN;
- scripts determinísticos de compilação e validação.

Não é uma aplicação web, uma API ou um framework. O agente roda no Codex,
usando apenas as convenções oficiais do CLI.

## O que este repositório NÃO é

- Não é um servidor REST.
- Não depende de LLMs externos. O único LLM usado é o do próprio Codex.
- Não implementa framework próprio de agentes.
- Não armazena dados pessoais reais no git.

## Pré-requisitos

| Ferramenta  | Versão mínima | Verificação                |
|-------------|---------------|----------------------------|
| `codex`     | 0.174.0       | `codex --version`          |
| `tectonic`  | 0.16          | `tectonic --version`       |
| `pdftotext` | 24            | `pdftotext -v`             |
| `python3`   | 3.11          | `python3 --version`        |

No macOS via Homebrew:

```bash
brew install tectonic poppler python
pnpm add -g @openai/codex
```

## Instalação

1. Clone o repositório onde preferir (o path abaixo é o padrão do autor):

```bash
git clone <url> ~/www/agents/cv-applier/alicia
cd ~/www/agents/cv-applier/alicia
```

2. Marque o projeto como trusted no config do Codex. Adicione ao
`~/.codex/config.toml`:

```toml
[projects."/Users/davi/www/agents/cv-applier/alicia"]
trust_level = "trusted"
```

Sem isso, o Codex ignora o `.codex/config.toml` e as skills locais do
projeto.

3. Configure o candidato ativo em `candidates/<slug>/`:

- `profile.json` conforme `schemas/profile.schema.json`
- `preferences.json` conforme `schemas/preferences.schema.json`
- `screening-answers.json` conforme `schemas/screening-answers.schema.json`
- `resume/profile.png` para templates com fotografia

Estes arquivos ficam em `.gitignore` por padrão. Para a candidata Alicia,
eles já estão presentes no repositório local (não versionados).

## Fluxos básicos

Rodar o Codex no diretório do projeto:

```bash
cd ~/www/agents/cv-applier/alicia
codex
```

Em seguida, usar comandos em linguagem natural:

### Validar dados do candidato

```text
Valide o perfil da Alícia e me diga se há inconsistências.
```

O Codex aciona a skill `candidate-management`, que roda
`scripts/validate_candidate.py` e reporta eventuais problemas.

### Gerar currículo

```text
Gere o currículo da Alícia no template profissional em português.
```

O Codex aciona `resume-generation`, que:

1. carrega `candidates/alicia-delgado/profile.json`;
2. renderiza `templates/professional.tex` com os dados;
3. compila via `tectonic`;
4. extrai o texto com `pdftotext` e verifica palavras-chave;
5. grava o PDF em `data/alicia-delgado/professional_pt.pdf`.

Para ATS em inglês:

```text
Gere a versão ATS do currículo da Alícia em inglês.
```

### Outras skills

As skills de descoberta (`job-discovery`), análise de compatibilidade
(`job-matching`), personalização (`resume-tailoring`), envio
(`job-application`) e rastreamento (`application-tracking`) estão
documentadas como pendências em `docs/backlog.md`. Até serem
implementadas, qualquer comando correspondente é rejeitado pelo agente.

## Modos de operação

Configurados em `candidates/<slug>/preferences.json → operation_mode`:

- `discovery`: busca e classifica. Nenhum envio.
- `draft`: prepara candidaturas completas sem enviar.
- `supervised`: envia após aprovação explícita por envio.
- `autonomous`: envia dentro dos critérios autorizados pelo candidato.

O modo `autonomous` só é ativado com autorização explícita registrada em
`preferences.json` e com `autonomous_requirements` preenchidos.

## Estrutura

```text
alicia/
├── AGENTS.md                      # Instruções do agente
├── CLAUDE.md                      # Orientações para evolução do projeto
├── README.md                      # Este arquivo
├── .codex/config.toml             # Config do Codex para o projeto
├── .agents/skills/                # Skills do agente
├── candidates/                    # Dados dos candidatos (gitignored)
├── templates/                     # Templates LaTeX e i18n
├── schemas/                       # JSON Schemas de validação
├── scripts/                       # Scripts determinísticos compartilhados
├── data/                          # Saídas geradas (gitignored)
├── reports/                       # Relatórios e histórico (gitignored)
└── docs/
    ├── specs/ENG-001.md
    ├── decisions/ADR-001-codex-native-structure.md
    └── backlog.md
```

## Documentação adicional

- [Spec original](docs/specs/ENG-001.md)
- [Decisões arquiteturais](docs/decisions/ADR-001-codex-native-structure.md)
- [Backlog das próximas fases](docs/backlog.md)
- [Codex Skills — docs oficiais](https://learn.chatgpt.com/docs/build-skills)
- [Codex Customization](https://learn.chatgpt.com/docs/customization/overview)
- [Codex Config reference](https://learn.chatgpt.com/docs/config-file/config-reference)

## Fases do projeto

| Fase | Entrega                             | Status      |
|------|-------------------------------------|-------------|
| 1    | Agent Foundation                    | Concluída   |
| 2    | LaTeX Resume                        | Concluída   |
| 3    | Job Discovery and Matching          | Pendente    |
| 4    | Application Automation              | Pendente    |
| 5    | Scheduling and Reporting            | Pendente    |

Consulte `docs/backlog.md` para o plano detalhado das fases 3, 4 e 5.
