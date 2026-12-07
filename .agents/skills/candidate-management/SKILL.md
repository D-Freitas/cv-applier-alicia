---
name: candidate-management
description: "Cadastrar, consultar, atualizar e validar os dados do candidato em candidates/<slug>/. Use para criar um novo candidato, verificar consistência de profile.json, preferences.json e screening-answers.json, listar candidatos existentes, ou migrar dados entre schemas. Não use para gerar currículo (resume-generation) nem para buscar vagas (job-discovery)."
---

# Candidate Management

Essa skill é a fonte da verdade para tudo que envolve dados estruturados de
candidatos. Toda alteração nos arquivos JSON de um candidato passa por
aqui, e nenhuma outra skill pode considerar um candidato válido sem antes
chamar a validação desta skill.

## Entradas

- O slug do candidato (ex: `alicia-delgado`).
- A operação pedida: `list`, `show`, `validate`, `create`, `update`, `remove-field`.
- Para `update`: o caminho dot-notation do campo e o novo valor.

## Saídas

- `list`: lista de slugs em `candidates/` com nome e email de cada um.
- `show`: resumo do candidato (nome, headline, email, número de experiências,
  modo de operação em `preferences`), sem despejar os JSONs completos no chat.
- `validate`: código `ok` ou lista estruturada de erros, apontando o campo
  e a violação.
- `create`: diretório criado com arquivos esqueleto preenchíveis pelo usuário.
- `update`: arquivo atualizado e re-validado automaticamente.

## Esquemas

Os três arquivos JSON de cada candidato são validados contra schemas em
`schemas/`:

- `profile.json` → `schemas/profile.schema.json`
- `preferences.json` → `schemas/preferences.schema.json`
- `screening-answers.json` → `schemas/screening-answers.schema.json`

## Como executar

Rode o script a partir da raiz do projeto, passando a operação como
subcomando:

```bash
python3 .agents/skills/candidate-management/scripts/manage_candidate.py \
  validate --slug alicia-delgado
```

```bash
python3 .agents/skills/candidate-management/scripts/manage_candidate.py \
  list
```

```bash
python3 .agents/skills/candidate-management/scripts/manage_candidate.py \
  show --slug alicia-delgado
```

Para criar um novo candidato esqueleto:

```bash
python3 .agents/skills/candidate-management/scripts/manage_candidate.py \
  create --slug <novo-slug>
```

O script retorna código 0 em sucesso, 1 em erro de uso, 2 em erro de
dados, com mensagens estruturadas em stdout e logs em stderr.

## Tratamento de erros

- Arquivo ausente: reportar o arquivo que falta e orientar a criação com
  `create`.
- JSON inválido: reportar linha e caractere do erro de parsing.
- Campo obrigatório ausente: reportar o caminho dot-notation
  (ex: `personal.email`) e sugerir o tipo esperado.
- Valor fora do padrão (enum, formato, regex): reportar valor recebido vs.
  valores esperados.

## Quando não acionar

- Para gerar currículos, acione `resume-generation`.
- Para atualizar respostas do screening durante uma candidatura real,
  acione `job-application` (ainda não implementada; a atualização passa
  por aqui com confirmação do candidato).
- Para alterar schemas, altere diretamente `schemas/*.schema.json` e
  registre em `docs/decisions/ADR-NNN-*.md`.
