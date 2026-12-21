# Skills

Coleção pessoal de **skills**, regras e pacotes para agentes de IA (Antigravity, Claude Code, Codex, OpenCode e outros).

Cada pasta na raiz deste repositório é um pacote independente, com sua própria documentação e instruções de instalação.

## Catálogo

| Pacote | Descrição | Conteúdo | Documentação |
| :--- | :--- | :--- | :--- |
| **[`tutoria-agentica`](./tutoria-agentica/)** | Transforma tarefas reais de código, dados e IA em aprendizagem ativa, com respostas enxutas e checkpoints de parada. | `rules/AGENTS.md`, `plugin.json` e 3 skills (`pareamento`, `camadas-rasas`, `raio-x`) | [README](./tutoria-agentica/README.md) |
| **[`git-diff-interativo`](./git-diff-interativo/)** | Gera painel HTML interativo e 100% offline para revisar `git diff`s grandes, com mapa de comunicações, fluxos Antes vs. Depois, aba de docs e delegação para modelo leve. | `plugin.json`, `agents/diff-interativo-builder.md`, skill `git-diff-interativo`, script Python (stdlib) e templates offline | [README](./git-diff-interativo/README.md) |

## Estrutura do repositório

```text
skills/
├── README.md
├── LICENSE
├── tutoria-agentica/
│   ├── README.md
│   ├── plugin.json
│   ├── rules/
│   │   └── AGENTS.md
│   └── skills/
│       ├── pareamento/
│       ├── camadas-rasas/
│       └── raio-x/
└── git-diff-interativo/
    ├── README.md
    ├── plugin.json
    ├── agents/
    │   └── diff-interativo-builder.md
    └── skills/
        └── git-diff-interativo/
            ├── SKILL.md
            ├── scripts/
            ├── resources/
            └── references/
```

Novas skills e pacotes serão adicionados como subpastas próprias na raiz do repositório.

## Como usar

Acesse a pasta do pacote desejado e siga as instruções de instalação no `README.md` correspondente.

## Licença

Distribuído sob a licença **MIT**. Veja [LICENSE](./LICENSE) para mais detalhes.
