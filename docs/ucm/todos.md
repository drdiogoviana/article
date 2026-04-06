Arquivos em docs/inputs (progresso)
- [x] /opt/article-saas/docs/inputs/00-cronograma.csv
- [x] /opt/article-saas/docs/inputs/01-Projeto_Article.md
- [x] /opt/article-saas/docs/inputs/unlimited_memory_for_ai_guide.md

Sessão anterior (Semana 09 — 9.7.1, 100%) — CONCLUÍDA
- [x] E0–E9: deploy produção completo (TLS/secrets/backups/hardening/smoke/evidência/UCM)

Sessão 2026-03-29 — Frontend /login (parte 1) — CONCLUÍDA
- [x] E0: leitura UCM/cronograma/evidências
- [x] E1: redesign /login (dark theme, design system CLAUDE.md)
- [x] E2: remoção de textos descartados do painel esquerdo
- [x] E3: instalação @react-three/fiber@8.18.0 + @react-three/drei + three (R3F v8 compat React 18)
- [x] E4: componente NeuralNetwork.tsx (rede neural 3D R3F)
- [x] E5: integração NeuralNetwork no painel esquerdo do /login
- [x] E6: /teste1 — hélice DNA R3F (Three.js puro)
- [x] E7: /teste2–/teste7 — 6 demos de libs 3D/científicas (Spline, 3Dmol, Plotly, Babylon, Cesium, Visx+D3)
- [x] E8: resolução OOM no build (3dmol+babylon externalizados em public/libs/, vite.config.ts manualChunks+minify:false)
- [x] E9: ajustes /teste3 — rotate X=45 + spin Z (eixo helicoidal)
- [x] E10: redesign completo /login — NeuralNetwork full-screen, DNA overlay à frente, texto centrado, modal popup
- [x] E11: UCM atualizado (context/todos/insights)

Sessão 2026-03-29 — Frontend /login (parte 2, continuação) — CONCLUÍDA
- [x] E1: cleanup 3D do /login (removidos NeuralNetwork z-10 e DNAViewerOverlay z-20)
- [x] E2: cleanup /teste1–/teste7 (pages, componentes, packages, vite.config, index.html, public/libs)
- [x] E3: diagnóstico e fix Vite (remoção do bloco build resolvia o dev server)
- [x] E4: criação de /opt/article-canvas/public/images/ + img no /login
- [x] E5: imagem full-screen object-fit:cover, orbs/grid atrás (z-0), partículas à frente (z-20)
- [x] E6: partículas 8 → 24 → 120 via gerador LCG determinístico
- [x] E7: backdrop rgba(0,0,0,0.78) + rounded-2xl atrás do texto hero
- [x] E8: ajustes visuais (texto branco, opacidade backdrop, título "Estudos potencializados por IA")
- [x] E9: responsividade do bloco de texto (breakpoints sm/lg para mobile/tablet/desktop)
- [x] E10: UCM + log atualizados

Arquivos alterados na sessão 2026-03-29 (parte 2)
- [x] /opt/article-canvas/src/pages/Login.tsx
- [x] /opt/article-canvas/src/App.tsx (rotas /teste1–/teste7 removidas)
- [x] /opt/article-canvas/vite.config.ts (bloco build removido)
- [x] /opt/article-canvas/index.html (scripts externos removidos)
- [x] /opt/article-canvas/public/images/ (pasta criada)
- [x] /opt/article-canvas/package.json (packages 3D/viz desinstalados)
- [x] Deletados: Teste1-7.tsx, NeuralNetwork.tsx, DNAViewerOverlay.tsx, DNAHelix.tsx
- [x] Deletados: public/libs/3dmol.js, public/libs/babylon.js
