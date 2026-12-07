#!/usr/bin/env bash
# Compila o currículo com tectonic (self-contained, baixa pacotes sob demanda).
set -euo pipefail
cd "$(dirname "$0")"
tectonic -X compile curriculo_alicia_delgado.tex
echo "PDF gerado: $(pwd)/curriculo_alicia_delgado.pdf"
