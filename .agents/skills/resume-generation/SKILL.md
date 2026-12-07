---
name: resume-generation
description: "Gerar currículo em LaTeX e compilar PDF a partir de candidates/<slug>/profile.json. Use quando o pedido for gerar currículo, criar PDF do currículo, versão ATS, versão profissional, currículo em português ou em inglês. Não use para buscar vagas, personalizar currículo para vaga específica (resume-tailoring) ou enviar candidatura."
---

# Resume Generation

Gera currículos em LaTeX a partir do perfil estruturado do candidato, em
dois templates e dois idiomas. A compilação usa `tectonic`, que é
self-contained e baixa pacotes LaTeX sob demanda. A extração textual é
feita com `pdftotext` do Poppler e valida que o PDF contém texto
selecionável e não apenas imagens.

## Templates disponíveis

- `ats`: coluna única, sem fotografia, otimizado para parsers automáticos
  de currículo.
- `professional`: duas colunas com fotografia e barra lateral,
  personalização visual leve. Baseado no layout original da candidata.

## Idiomas disponíveis

- `pt`: português do Brasil.
- `en`: inglês.

Todas as strings de rótulos (ex: "Resumo Profissional" vs. "Professional
Summary") ficam em `templates/i18n/<lang>.json`. Os dados vêm de
`candidates/<slug>/profile.json`.

## Entradas

- Slug do candidato (obrigatório).
- Template (`ats` ou `professional`; default `professional`).
- Idioma (`pt` ou `en`; default `pt`).
- Diretório de saída (default `data/<slug>/`).

## Saídas

- `data/<slug>/<template>_<lang>.tex`: fonte LaTeX renderizada.
- `data/<slug>/<template>_<lang>.pdf`: PDF compilado.
- `data/<slug>/<template>_<lang>.validation.json`: resultado da validação
  textual.

## Como executar

Rodar a partir da raiz do projeto:

```bash
python3 .agents/skills/resume-generation/scripts/build_resume.py \
  --slug alicia-delgado --template professional --lang pt
```

Para gerar os quatro arquivos padrão (ats pt, ats en, professional pt,
professional en) de uma vez:

```bash
python3 .agents/skills/resume-generation/scripts/build_resume.py \
  --slug alicia-delgado --all
```

A validação textual é sempre executada após a compilação. Ela extrai o
texto do PDF com `pdftotext` e verifica a presença de campos-chave do
perfil (nome completo, email, nomes das empresas e títulos de cargo). Se
algum campo-chave não for encontrado, a execução retorna código 2 e o
`validation.json` indica quais campos faltaram.

## Pré-requisitos locais

- `tectonic` instalado e no PATH.
- `pdftotext` do Poppler instalado e no PATH.
- A foto em `candidates/<slug>/resume/profile.png` quando o template usa
  fotografia (`professional`).

## Tratamento de erros

- Profile não validado: a skill falha antes da compilação e orienta a
  rodar `candidate-management validate`.
- Tectonic ausente ou falha de compilação: retorna código 2 com o stderr
  do tectonic no `validation.json`.
- PDF sem texto selecionável ou sem campos-chave: retorna código 2 com a
  lista de campos faltantes.
- Idioma não suportado: lista os idiomas disponíveis.

## Quando não acionar

- Para personalizar o currículo para uma vaga específica, use
  `resume-tailoring` (pendente, ver `docs/backlog.md`).
- Para alterar o layout dos templates, edite diretamente
  `templates/<template>.tex` e `templates/partials/*.tex`.
- Para adicionar um novo idioma, crie `templates/i18n/<lang>.json` e
  registre a mudança em `docs/decisions/ADR-NNN-*.md`.
