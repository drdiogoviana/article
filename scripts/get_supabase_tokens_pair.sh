#!/usr/bin/env bash
set -Eeuo pipefail

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  echo "Este script precisa ser 'source' para exportar JWT_A/JWT_B."
  echo "Use: source scripts/get_supabase_tokens_pair.sh"
  exit 1
fi

echo "Gerando JWT_A (usuario A)..."
JWT_A="$(./.venv/bin/python scripts/get_supabase_token.py)"
export JWT_A

echo "Gerando JWT_B (usuario B)..."
JWT_B="$(./.venv/bin/python scripts/get_supabase_token.py)"
export JWT_B

echo "JWTs exportados: JWT_A e JWT_B (sem imprimir valores)."
