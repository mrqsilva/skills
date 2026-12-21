# Git Diff Interativo

Uma **skill** (e pacote de plugin) para agentes de IA que transforma qualquer `git diff` — especialmente diffs gigantes gerados durante coding agêntico — em um **painel HTML interativo, 100% offline**, fácil de navegar e revisar.

Projetado para manter o contexto principal limpo, **zero alucinação de código** e **baixo consumo de tokens/cota**: um script Python extrai o diff real e monta o HTML, enquanto um subagente em **modelo leve/rápido** preenche apenas a camada semântica em JSON.

---

## O problema que resolve

Quando agentes editam vários arquivos de código, testes e documentação ao mesmo tempo:

1. **Diff bruto ilegível:** ler centenas ou milhares de linhas no terminal mistura refatoração, regra de negócio, docs e ruído (`lockfiles`, gerados).
2. **Perda da visão de conexões:** o diff mostra linhas soltas, mas esconde **quais novas comunicações** surgiram entre módulos, configs e documentos.
3. **Custo alto para revisar:** pedir para um modelo pesado reescrever o diff inteiro em HTML desperdiça tokens e pode truncar trechos reais.

---

## Como funciona (Arquitetura Híbrida + Modelo Leve)

```text
Pedido no chat ("gera o git-diff-interativo da branch vs main")
    │
    ▼  delega por padrão para modelo leve/rápido (esforço baixo/médio)
[diff-interativo-builder]
    │
    ├─ 1. extract (Python stdlib) ──► raw.json (diff lossless) + manifest.json (compacto)
    ├─ 2. análise (LLM leve)      ──► semantic.json (resumo, temas, grafo, fluxos, docs)
    └─ 3. render (Python stdlib)  ──► docs/git-diff-interativo/<branch>/<alvo>.html
                                      docs/git-diff-interativo/index.html
```

- **Sem modelo pesado obrigatório:** usa `flash` / Helium Low-Medium no Antigravity, `haiku`/`sonnet` no Claude Code, ou perfil leve/`effort: low-medium` em Codex/OpenCode — com fallback automático para a sessão atual caso o harness não suporte delegação.
- **Override opcional:** peça *"modo profundo"* ou *"usa o modelo forte"* se quiser uma análise mais detalhada em mudanças críticas.

---

## Modos Git suportados

| Modo | Exemplo de pedido | Arquivo gerado |
| :--- | :--- | :--- |
| **`wip`** | *"diff interativo das minhas alterações locais"* | `<branch>/wip-<head>.html` |
| **`commit`** | *"diff interativo do último commit"* ou *"commit `a1b2c3d`"* | `<branch>/<sha>.html` |
| **`branch`** | *"diff interativo desta branch vs `main`"* | `<branch>/<head>.html` |
| **`range`** | *"diff interativo de `a1b2c3d..f9e8d7c`"* | `<branch>/<shaA>..<shaB>.html` |

*(Nomes de branch com `/` são sanitizados para `--`, por exemplo `feat/login` → `feat--login`.)*

---

## O que vem no painel HTML (100% offline)

- **Visão Geral:** resumo executivo, métricas (código, testes, docs, ruído), nível de risco, hotspots clicáveis e agrupamento temático.
- **Mapa de Comunicações (Grafo SVG interativo):** nós de código, docs, config e testes; arestas coloridas por status (**nova**, **alterada**, **removida**, **mantida**); drag, pan/zoom, filtros e painel lateral levando direto ao diff.
- **Fluxos Antes vs. Depois:** comparação visual lado a lado das jornadas principais afetadas.
- **Documentação:** docs alterados + alertas cirúrgicos de possíveis *gaps* (código relevante mudou sem atualizar a documentação relacionada).
- **Explorador de Diffs:** agrupamento **Por Tema** ou **Árvore de Pastas**, busca rápida, lockfiles/gerados colapsados por padrão, toggle **Side-by-Side (Antes | Agora)** e **Unified**, destaque inline de linhas modificadas, syntax highlight leve offline e checklist de arquivos revisados salvo em `localStorage`.
- **Visual e idioma:** Dark mode padrão com botão Claro/Escuro e interface em PT-BR (zero CDN, zero dependências externas).

---

## Como instalar

Requer apenas **Python 3** (somente biblioteca padrão — zero `pip install`).

### Antigravity
Importe ou copie a pasta `git-diff-interativo/` para o diretório de plugins do Antigravity. O `plugin.json`, o subagente em `agents/diff-interativo-builder.md` e a skill em `skills/git-diff-interativo/` são reconhecidos automaticamente.

### Claude Code
```bash
# Copia a skill
cp -r git-diff-interativo/skills/git-diff-interativo ~/.claude/skills/

# Opcional: copia o subagente dedicado (você pode adicionar `model: haiku` no frontmatter)
cp git-diff-interativo/agents/diff-interativo-builder.md ~/.claude/agents/
```

### Codex (OpenAI)
```bash
cp -r git-diff-interativo/skills/git-diff-interativo ~/.agents/skills/
```

### OpenCode
```bash
mkdir -p .opencode/skills
cp -r git-diff-interativo/skills/git-diff-interativo .opencode/skills/
```

---

## Higiene no Git

Os relatórios são pensados como documentação local de revisão. Para evitar subir `docs/git-diff-interativo/` por acidente em um Pull Request sem alterar o `.gitignore` do time:

```bash
printf "\ndocs/git-diff-interativo/\n" >> .git/info/exclude
```

Se quiser versionar os relatórios como histórico do projeto, basta não adicionar essa linha.

---

## Estrutura do pacote

```text
git-diff-interativo/
├── README.md
├── plugin.json
├── agents/
│   └── diff-interativo-builder.md
└── skills/
    └── git-diff-interativo/
        ├── SKILL.md
        ├── scripts/
        │   └── git_diff_interativo.py
        ├── resources/
        │   ├── report_template.html
        │   └── index_template.html
        └── references/
            └── semantic-schema.md
```

## Licença

Distribuído sob a licença **MIT**. Veja [LICENSE](../LICENSE) para mais detalhes.
