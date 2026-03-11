Data/Hora: 2026-01-29T12:18:24+00:00
Etapa: Diagnóstico de JWT/selftest 9.5.5 (análise, sem execução de scripts)
Arquivos lidos:
- /opt/article-saas/scripts/get_supabase_access_token.sh
- /opt/article-saas/scripts/get_supabase_tokens_pair.sh
- /opt/article-saas/scripts/get_supabase_token.py
- /opt/article-saas/scripts/selftest_9_5_5_rag_por_pasta.sh
Decisões:
- JWT é obrigatório para os endpoints; alternativa é usar SUPABASE_ACCESS_TOKEN (1 JWT) e SUPABASE_ACCESS_TOKEN_B (cross-user opcional).
- Script recomendado para token único: get_supabase_access_token.sh (senha/email). Para par: get_supabase_tokens_pair.sh (source).
Pendências:
- Se desejar, ajustar selftest para aceitar token via parâmetro/ENV e sanitizar whitespace.
