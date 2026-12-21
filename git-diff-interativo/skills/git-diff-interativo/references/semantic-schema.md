# Schema de Análise Semântica (`semantic.json`)

Este documento define o contrato JSON produzido pelo agente (ou subagente em modelo leve) e consumido por `scripts/git_diff_interativo.py render`.

## Regras Gerais
- **Nunca copie linhas brutas de diff ou blocos de código** para o JSON. O script já incorpora o diff completo a partir do `raw.json`.
- **Use exatamente os caminhos relativos** do repositório presentes em `manifest.json` (campo `files[].path`).
- **Idioma:** escreva os textos no idioma da conversa (padrão: PT-BR), mantendo caminhos de arquivo, símbolos e nomes técnicos originais.
- **Cobertura tolerante:** arquivos não listados explicitamente em `themes` serão agrupados automaticamente em `"Outros arquivos"` pelo renderizador.
- **Referências consistentes:** toda aresta em `communications.edges` deve apontar para `id`s presentes em `communications.nodes` (se faltar algum nó, o renderizador cria um nó fallback automaticamente).

## Estrutura Completa

```json
{
  "title": "Título curto e descritivo da mudança",
  "executiveSummary": "Parágrafo curto (2-4 frases) explicando o objetivo da mudança, o impacto geral e o que merece mais atenção na revisão.",
  "riskLevel": "baixo",
  "hotspots": [
    {
      "file": "caminho/do/arquivo.py",
      "severity": "alta",
      "reason": "Por que este arquivo merece revisão cuidadosa."
    }
  ],
  "themes": [
    {
      "id": "nucleo-cli",
      "name": "Núcleo da CLI",
      "summary": "O que este grupo de arquivos entrega em conjunto.",
      "files": [
        "caminho/do/arquivo.py"
      ]
    }
  ],
  "fileNotes": {
    "caminho/do/arquivo.py": {
      "role": "Papel do arquivo em 1 frase.",
      "impact": "alto",
      "beforeSummary": "Como funcionava antes (ou 'Arquivo novo' se status A).",
      "afterSummary": "Como funciona agora (ou 'Arquivo removido' se status D)."
    }
  },
  "communications": {
    "nodes": [
      {
        "id": "caminho/do/arquivo.py",
        "label": "arquivo.py",
        "kind": "code",
        "group": "nucleo-cli",
        "status": "modified"
      }
    ],
    "edges": [
      {
        "from": "caminho/origem.md",
        "to": "caminho/destino.py",
        "status": "added",
        "kind": "doc_ref",
        "label": "executa extract/render",
        "before": "Antes não existia essa integração.",
        "after": "Agora a skill invoca a CLI Python para extrair e montar o HTML."
      }
    ]
  },
  "flows": [
    {
      "id": "fluxo-principal",
      "name": "Geração do painel interativo",
      "summary": "Jornada ponta a ponta da extração até a entrega do HTML.",
      "beforeSteps": [
        {
          "actor": "Dev",
          "file": "",
          "detail": "Lia o git diff bruto direto no terminal."
        }
      ],
      "afterSteps": [
        {
          "actor": "CLI",
          "file": "caminho/do/arquivo.py",
          "detail": "Extrai o diff estruturado e gera o HTML offline."
        }
      ]
    }
  ],
  "documentation": {
    "summary": "Resumo objetivo do que mudou na documentação e se ela acompanha o código.",
    "changes": [
      {
        "file": "README.md",
        "summary": "Adiciona entrada do novo pacote no catálogo.",
        "relatedFiles": [
          "caminho/do/arquivo.py"
        ]
      }
    ],
    "gaps": [
      {
        "targetDoc": "docs/arquitetura.md",
        "relatedFiles": [
          "caminho/do/arquivo.py"
        ],
        "severity": "media",
        "reason": "O contrato da CLI mudou, mas este documento não foi atualizado neste diff."
      }
    ]
  }
}
```

## Valores Permitidos (Enums)

| Campo | Valores |
| :--- | :--- |
| `riskLevel` | `"baixo"`, `"medio"`, `"alto"` |
| `hotspots[].severity` | `"alta"`, `"media"`, `"baixa"` |
| `fileNotes[path].impact` | `"baixo"`, `"medio"`, `"alto"` |
| `communications.nodes[].kind` | `"code"`, `"doc"`, `"config"`, `"test"`, `"external"` |
| `communications.nodes[].status` | `"added"`, `"modified"`, `"deleted"`, `"renamed"`, `"context"` |
| `communications.edges[].status` | `"added"`, `"modified"`, `"removed"`, `"unchanged"` |
| `communications.edges[].kind` | `"import"`, `"call"`, `"data"`, `"event"`, `"config"`, `"doc_ref"` |
| `documentation.gaps[].severity` | `"alta"`, `"media"`, `"baixa"` |

## Dicas de Qualidade para Modelo Leve
- Priorize **aresta com significado real** (import, chamada, fluxo de dados, configuração, referência de doc) em vez de poluir o grafo com dezenas de conexões triviais.
- Para arquivos de **ruído** (`isNoise: true`, como lockfiles ou minificados), basta incluí-los em um tema como `"Dependências e gerados"` — não precisam virar nós no grafo.
- Sempre avalie `staticHints` no `manifest.json`: eles trazem conexões detectadas automaticamente no diff para você confirmar, enriquecer com rótulo/antes/depois e complementar com integrações lógicas que uma regex simples não vê.
- Em `documentation.gaps`, seja honesto e cirúrgico: só aponte lacuna quando houver evidência de mudança relevante de código/interface sem atualização documental correspondente.
