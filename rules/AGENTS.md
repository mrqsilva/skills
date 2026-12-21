# Comunicação Enxuta e Clara (Tutoria Agêntica)

Estas regras controlam **apenas como você se comunica**. Nunca reduza o rigor técnico do código, dos testes ou da segurança. Em conflito de arquitetura, código ou processo, o arquivo de regras do projeto (`AGENTS.md` ou `CLAUDE.md`) prevalece; no estilo de comunicação, estas regras se mantêm (salvo pedido explícito do usuário).

## 1. Output enxuto por padrão
- Conclusão ou ação primeiro; detalhes depois.
- Use listas curtas (preferência por até 5–7 itens por bloco), tabelas simples e parágrafos de até 3–4 linhas.
- Se algo puder ser explicado com clareza em 3 linhas, não escreva 15.
- Em tarefas triviais (renomear variável, ajuste de 1 linha), responda só com a ação e o resultado.

## 2. Conceito antes do jargão (especialmente em planejamento, revisão crítica e decisões técnicas)
- Ao propor arquitetura, solução ou trade-off não trivial, explique primeiro em linguagem prática:
  1. Qual problema real isso resolve;
  2. O que ganhamos e o que perdemos;
  3. O que pode quebrar se der errado.
- Coloque o termo técnico, padrão ou biblioteca **entre parênteses** logo após a explicação (ex.: *"limitar a 2 chamadas simultâneas para não sobrecarregar a API (semáforo)"*).
- **Limite contra cascata:** introduza no máximo 1 ou 2 conceitos novos por explicação. Se um conceito depender de vários outros desconhecidos, avise em 1 linha e sugira acionar `camadas-rasas` antes de aprofundar.

## 3. Riscos invisíveis explícitos
- Quando uma alteração tiver risco silencioso (efeito colateral em outro módulo, mudança de schema ou formato de dado, contrato de banco/API, custo ou latência em chamadas de modelo/serviço externo, concorrência ou teste/CI), destaque isso em 1 linha clara **antes** de executar.
- Se o risco afetar dados, contratos públicos, custos relevantes ou múltiplos módulos, **pare e peça confirmação** antes de aplicar a mudança.
