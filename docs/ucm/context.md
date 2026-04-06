Objetivo
- Sessão 2026-03-29 (continuação): Trabalho de UI/UX no frontend `/opt/article-canvas` — cleanup dos elementos 3D do /login e redesign final com imagem estática, partículas e responsividade.

O que importa (estado atual)
- Frontend em `/opt/article-canvas` (Vite + React 18 + Tailwind + Shadcn/UI).
- Página `/login` redesenhada (estado final):
  - z-0: orbs teal/azul + grid (atrás de tudo)
  - z-10: imagem full-screen `object-fit: cover` (`/images/login-hero.png`)
  - z-20: 120 partículas brilhantes (LCG determinístico, seed 0xdeadbeef), azul/teal, espalhadas em toda a tela
  - z-30: texto hero ("Estudos potencializados por IA") + backdrop `rgba(0,0,0,0.78)` + `rounded-2xl`, totalmente responsivo (sm/lg breakpoints)
  - z-40: botão "Login" top-right
  - z-50: modal glassmorphism com formulário Entrar/Criar conta
- Todas as páginas `/teste1`–`/teste7` deletadas. Componentes 3D (NeuralNetwork, DNAViewerOverlay, DNAHelix) deletados.
- Packages 3D/viz desinstalados: three, R3F, drei, spline, 3dmol, babylon, plotly, visx, d3.
- `vite.config.ts` limpo (sem bloco build customizado). `index.html` limpo (sem scripts externos).
- Vite sobe em ~400ms sem erros.

Estado infra (herdado de 2026-03-11 — 9.7.1)
- API no compose bindada em `127.0.0.1:9011` com `security_opt: no-new-privileges` em api/worker.
- CORS restrito a `https://article.drdiogoviana.com.br`.
- Caddy com headers de hardening; TLS funcional em `https://apiarticle.drdiogoviana.com.br`.
- Backup+restore smoke validado (103 jobs).
- Evidência 100% em `docs/evidencias/9.7.1_deploy_producao_100pct.md`.

Restrições de edição
- Mudanças mínimas, aditivas e reversíveis.
- Não logar segredos.
- Alterações de infra/backend somente quando explicitamente solicitadas.

Próximos itens pendentes (cronograma)
- 9.7.2 — Clusterização + réplicas (13d atrasado)
- 9.7.3 — Monitoramento + alertas (13d atrasado)
- 9.8.1 — Testes integrados (6d atrasado)
- 9.8.2 — Hardening final + polimento (marco 29/mar/2026)
