---
name: git-diff-interativo
description: >-
  Gera um painel HTML interativo e 100% offline em docs/git-diff-interativo/
  para revisar git diffs grandes ou complexos (branch vs base, commit específico,
  range A..B ou alterações locais não commitadas/WIP). Inclui visão executiva,
  mapa clicável de comunicações entre arquivos e docs, fluxos Antes vs. Depois,
  aba dedicada de documentação com alertas de possíveis gaps e explorador de
  diffs Side-by-Side/Unified com agrupamento semântico e checklist local.
  Delega por padrão para um subagente em modelo leve/rápido (esforço baixo/médio).
  Use quando o usuário quiser visualizar, inspecionar ou revisar um git diff,
  entender o que mudou numa branch/commit/PR ou mapear novas comunicações entre
  arquivos. NÃO use para editar código do projeto, resolver conflitos de merge
  ou criar commits.
---

# Git Diff Interativo

Transforma qualquer `git diff` (especialmente diffs extensos gerados por agentes) em um painel HTML autocontido, 100% offline, salvo em `docs/git-diff-interativo/<branch-sanitizada>/<alvo>.html` com índice em `docs/git-diff-interativo/index.html`.

Arquitetura híbrida: o script Python (`scripts/git_diff_interativo.py`) extrai o diff 100% fiel e monta o HTML via template; o agente gera apenas a camada semântica enxuta em JSON (`references/semantic-schema.md`).

## Regras Inegociáveis
- **Somente leitura no projeto:** nunca edite código do repositório alvo e nunca execute `git add`, `git commit`, `git checkout` ou `git stash`. Escreva apenas os relatórios em `docs/git-diff-interativo/` e arquivos temporários em `/tmp`.
- **Sempre use o pipeline híbrido:** nunca escreva HTML/CSS/JS manualmente do zero.
- **Nunca copie linhas de código para o JSON semântico:** o script injeta o diff completo a partir de `raw.json`.
- **Limpe arquivos temporários** (`/tmp/gdi_*.json`) ao concluir.

---

## Estratégia de Execução Econômica (Modelo Leve por Padrão)

Como o script já resolve a extração e a renderização do HTML, a análise semântica **não precisa de um modelo pesado**.

- **Regra padrão:** sempre que o ambiente/harness suportar subagentes com escolha de modelo, delegue os 3 passos abaixo ao subagente **`diff-interativo-builder`** (ou a um subagente genérico com acesso a leitura, escrita e terminal) usando **tier leve/rápido com esforço baixo ou médio**:

| Harness / Ambiente | Perfil recomendado |
| :--- | :--- |
| **Antigravity** | `flash` (ou tier leve equivalente, ex.: Helium Low/Medium) |
| **Claude Code** | `haiku` (ou `sonnet` se o diff for muito grande) |
| **Codex / OpenCode** | Modelo leve/mini com `effort: low` ou `effort: medium` |
| **Sem suporte a subagente/seleção** | Fallback automático: execute os mesmos 3 passos diretamente na sessão atual |

- **Override explícito:** se o usuário pedir `"modo profundo"` ou `"usa o modelo forte"`, execute com o modelo principal da sessão em vez do tier leve.

Ao delegar, passe no prompt do subagente:
1. O caminho do repositório alvo (`<REPO>`).
2. O modo Git (`wip`, `commit`, `branch` ou `range`) e os argumentos (`--commit`, `--base`, `--head`, `--range`).
3. O caminho desta pasta de skill (`<SKILL_DIR>`) para localizar `scripts/git_diff_interativo.py` e `references/semantic-schema.md`.
4. O idioma esperado da análise (padrão: mesmo idioma do usuário).

---

## Seleção do Modo Git

| Pedido do usuário | `--mode` | Argumentos extras | Arquivo gerado |
| :--- | :--- | :--- | :--- |
| Alterações locais / staged / untracked (sem commit) | `wip` | — | `<branch>/wip-<head>.html` |
| Commit específico (ex.: *"último commit"*, *"commit abc123"*) | `commit` | `--commit <ref>` (padrão `HEAD`) | `<branch>/<sha>.html` |
| Branch inteira comparada com a base (ex.: *"minha branch vs main"*) | `branch` | `--base <ref>` (autodetecta `main`/`master`) e `--head <ref>` (padrão `HEAD`) | `<branch>/<head>.html` |
| Intervalo entre dois refs (ex.: *"a1b2..c3d4"*) | `range` | `--range <A..B>` | `<branch>/<shaA>..<shaB>.html` |

Se o pedido for genérico (*"gera o git diff interativo"*):
- Se houver alterações locais não commitadas (`git status --porcelain`), use `wip`.
- Caso contrário, se a branch atual for diferente de `main`/`master`, use `branch`.
- Caso contrário, use `commit` com `HEAD`.

---

## Execução em 3 Passos (referência para o subagente ou fallback)

### Passo 1 — Extrair diff estruturado e manifesto compacto
```bash
python3 "<SKILL_DIR>/scripts/git_diff_interativo.py" extract \
  --repo "<REPO>" \
  --mode "<MODE>" \
  --out-raw "/tmp/gdi_raw.json" \
  --out-manifest "/tmp/gdi_manifest.json"
```
*(Passe `--commit`, `--base`, `--head` ou `--range` conforme o modo. Por padrão, `docs/git-diff-interativo/` é excluído automaticamente para evitar loops.)*

### Passo 2 — Gerar análise semântica enxuta
1. Leia [`./references/semantic-schema.md`](./references/semantic-schema.md).
2. Leia `/tmp/gdi_manifest.json` (contém estatísticas, flags `isDoc`/`isTest`/`isNoise`, previews limitados e `staticHints` de imports/referências). Só abra arquivos do repositório pontualmente se algo central estiver ambíguo.
3. Salve `/tmp/gdi_semantic.json` respeitando o schema (temas, resumo executivo, hotspots, notas por arquivo, nós/arestas de comunicação, fluxos Antes vs. Depois e seção de documentação + gaps).

### Passo 3 — Renderizar HTML offline e atualizar índice
```bash
python3 "<SKILL_DIR>/scripts/git_diff_interativo.py" render \
  --repo "<REPO>" \
  --raw "/tmp/gdi_raw.json" \
  --semantic "/tmp/gdi_semantic.json"
```
*(Se desejar um relatório rápido sem camada semântica do agente, omita `--semantic` para usar o fallback automático baseado em `staticHints`.)*

Por fim, remova `/tmp/gdi_raw.json`, `/tmp/gdi_manifest.json` e `/tmp/gdi_semantic.json`.

---

## Entrega no Chat

Após o subagente (ou o fallback) terminar, responda de forma enxuta:
1. Links/caminhos para o **relatório gerado** (`docs/git-diff-interativo/<branch>/<alvo>.html`) e para o **índice** (`docs/git-diff-interativo/index.html`).
2. Métricas rápidas: modo, branch, alvo, arquivos alterados, `+`/`-`, docs tocados.
3. Resumo executivo (3 a 5 bullets) + principais comunicações novas/alteradas + eventuais alertas de documentação desatualizada.
4. **Higiene Git:** se `gitIgnored` retornar `false`, sugira em 1 linha ocultar os relatórios localmente sem mexer no `.gitignore` do time:
   ```bash
   printf "\ndocs/git-diff-interativo/\n" >> .git/info/exclude
   ```
