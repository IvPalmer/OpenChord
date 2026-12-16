# Variantes do arranjo (2026-12-16)

Arranjos da tampa gerados por `hardware/cad/variantes.py` para o operador escolher. A escolhida foi a
`v2l-mx-espaco`, que passou para o modelo base (`montagem.base()`). O resumo de cada variante e o
motivo da escolha estão na seção "Variantes avaliadas" de `docs/plans/2026-12-15-modelo-3d.md`.

No git ficam só o `relatorio.md` e o `topo.png` de cada variante, mais as imagens de comparação e a
`pendencia1.md`. As imagens foram reduzidas para uma paleta de 256 cores para o repositório não
crescer. STLs, explodidos e cortes ficam fora (`.gitignore`) e saem quando o script roda de novo.

## Gerar de novo

O script só roda no commit `03f9d6a`. Depois desse commit, os módulos de `hardware/cad/` mudaram
quando a v2l passou para a base.

```bash
git worktree add ../hichord-variantes 03f9d6a
cp hardware/cad/variantes.py ../hichord-variantes/hardware/cad/
cd ../hichord-variantes/hardware/cad
/caminho/do/repo/build/venv/bin/python variantes.py v2l-mx-espaco   # sem nome: todas
```

As saídas vão para `exports/variantes/<nome>/` dentro desse worktree. O venv é o do build
(`build/venv`, fora do git; veja `hardware/cad/README.md`).
