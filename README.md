# Tutoria Agêntica

Um conjunto enxuto de regras e **skills** para agentes de IA que transforma tarefas reais de código e dados em **aprendizagem ativa**, sem sacrificar o rigor técnico nem sobrecarregar a memória de trabalho.

Projetado especialmente para quem já entrega com ajuda de agentes de IA (em projetos de **software**, **dados** ou **IA/ML**), mas quer evitar a armadilha de "funciona, mas não sei explicar como nem construir o próximo do zero".

---

## O problema que resolve

Quando usamos agentes de IA em stacks ou projetos novos, três atritos se repetem:

1. **Ilusão de fluência:** o agente gera 100 linhas funcionando de uma vez; você lê, parece fazer sentido, mas o conhecimento evapora no dia seguinte.
2. **Dependência de conhecimentos prévios:** você pergunta sobre o conceito **A**, a IA responde usando **B**, **C** e **D** que você também nunca viu.
3. **Débito cognitivo/técnico em projetos avançados:** o sistema já está de pé, mas você não participou das decisões intermediárias e não sabe por onde começar a entender ou refatorar sem se perder.

A **Tutoria Agêntica** resolve isso controlando o **ritmo**, o **tamanho das respostas** e criando **checkpoints explícitos de parada** onde você decide, testa hipóteses e consolida o modelo mental.

---

## O que vem no pacote

| Arquivo / Skill       | Quando aciona                                                               | O que faz                                                                                                                                                             | Exemplos de gatilho no chat                                                                            |
| :-------------------- | :-------------------------------------------------------------------------- | :-------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :----------------------------------------------------------------------------------------------------- |
| **`rules/AGENTS.md`** | Sempre ativo                                                                | Mantém respostas enxutas, exige conceito prático antes do jargão e destaca riscos invisíveis antes de executar.                                                       | *(automático em todas as interações)*                                                                  |
| **`pareamento`**      | Quando há código para escrever, refatorar ou corrigir                       | Você atua como **Navegador** e o agente como **Piloto**. Alinha em 1 bloco curto antes de editar e faz 1 checagem prática depois dos testes.                          | *"ativa o pareamento para..."*, *"vamos parear nesse bug"*                                             |
| **`camadas-rasas`**   | Quando bate numa tecnologia, biblioteca ou conceito desconhecido            | Explica primeiro como **caixa-preta** (Nível 1, sem cascata de jargão), cria ponte com o que você já sabe e lista até 3 pré-requisitos antes de aprofundar.           | *"me explica X em camadas rasas"*, *"não faço ideia do que é X"*                                       |
| **`raio-x`**          | Quando quer entender um projeto pronto, módulo ou arquivo (somente leitura) | Rastreia 1 fluxo de ponta a ponta, faz leitura guiada de arquivo, explicita alternativas descartadas (mini-ADR) e filtra débitos pequenos e seguros (**Zona Verde**). | *"faz um raio-x desse projeto"*, *"me explica esse arquivo"*, *"quais débitos pequenos posso atacar?"* |

> **Saída de emergência:** em qualquer tarefa com prazo apertado, diga `"modo rápido"` ou `"só executa"` para suspender os checkpoints e receber apenas o resultado enxuto.

---

## Antes vs. Depois (`camadas-rasas`)

**Sem a skill (padrão enciclopédico):**
> *"HNSW (Hierarchical Navigable Small World) é um algoritmo de busca aproximada de vizinhos mais próximos (ANN) baseado em grafos multicamadas que combina skip lists probabilísticas com navegação gulosa em espaços vetoriais de alta dimensionalidade, usando métricas como similaridade de cosseno ou produto interno..."*

**Com `camadas-rasas` (Nível 1 — Caixa-Preta):**
> 1. **O papel:** é um índice que acha itens parecidos em segundos sem precisar comparar sua busca com milhões de registros um por um. Sem ele, buscar por significado em bases grandes ficaria lento demais para produção.
> 2. **Caixa-preta:** `Entra [vetor da busca] → navega por atalhos de proximidade → sai [os K itens mais parecidos]`
> 3. **Ponte com o que você já sabe:** pense nisso como um índice `B-Tree` no SQL, mas em vez de acelerar `WHERE id = 10`, ele acelera *"me traga os textos mais parecidos com este"*.
>
> **Como quer seguir?**
> - **[1]** Já basta por agora (ficar na caixa-preta)
> - **[2]** Ver como isso está plugado **neste projeto** (Nível 2)
> - **[3]** Abrir um pré-requisito da escada
> - **[4]** Me faça 1 pergunta rápida para testar se eu entendi

---

## Como instalar

O formato `skills/<nome>/SKILL.md` + `AGENTS.md` segue a convenção aberta adotada pelos principais agentes e CLIs de código.

### Antigravity
Importe ou copie a pasta `tutoria-agentica/` diretamente no diretório de plugins do Antigravity (o `plugin.json`, `rules/AGENTS.md` e `skills/` são reconhecidos automaticamente).

### Claude Code
```bash
# Copie as skills para o diretório de skills (global ou do projeto)
cp -r tutoria-agentica/skills/* ~/.claude/skills/

# Adicione o conteúdo das regras ao seu CLAUDE.md (global ou do projeto)
cat tutoria-agentica/rules/AGENTS.md >> ~/.claude/CLAUDE.md
```

### Codex (OpenAI)
```bash
# Copie as skills e adicione as regras ao AGENTS.md
cp -r tutoria-agentica/skills/* ~/.agents/skills/
cat tutoria-agentica/rules/AGENTS.md >> ~/.agents/AGENTS.md
```

### OpenCode
```bash
# Copie as skills para .opencode/skills/ (ou ~/.config/opencode/skills/)
mkdir -p .opencode/skills
cp -r tutoria-agentica/skills/* .opencode/skills/

# Adicione as regras ao AGENTS.md na raiz do projeto
cat tutoria-agentica/rules/AGENTS.md >> AGENTS.md
```

### DeepSeek e outros modelos (Cline, Grok Build, Chat Web)
Modelos puros (como DeepSeek) seguem as regras do ambiente onde estão rodando:
- Em extensões/IDEs (Cline, Roo, Grok Build): coloque o conteúdo de `rules/AGENTS.md` nas regras globais da ferramenta e aponte os arquivos `SKILL.md` quando precisar daquele fluxo.
- No chat web: cole o `AGENTS.md` nas instruções personalizadas (*System Prompt*) e cole o `SKILL.md` desejado no início da conversa.

---

## Personalização rápida

### 1. Sua stack de referência (`skills/camadas-rasas/SKILL.md`)
Na seção **Stack de referência**, você pode descomentar e preencher as tecnologias que já domina (por exemplo: `Python/Pandas, SQL, REST` ou `TypeScript/React, Git`). Assim o agente sempre fará analogias diretas com o que já é familiar para você sem precisar perguntar.

### 2. Higiene no Git para suas anotações pessoais
As skills oferecem registrar resumos curtos em `NOTAS_STACK.md` e `DECISOES.md`. Se você usar o pacote em repositórios de trabalho e não quiser subir essas notas por acidente em um Pull Request, esconda-as localmente sem alterar o `.gitignore` do time:

```bash
printf "\nNOTAS_STACK.md\nDECISOES.md\n" >> .git/info/exclude
```

---

## Estrutura do repositório

```text
tutoria-agentica/
├── README.md
├── LICENSE
├── plugin.json
├── rules/
│   └── AGENTS.md
└── skills/
    ├── pareamento/
    │   └── SKILL.md
    ├── camadas-rasas/
    │   └── SKILL.md
    └── raio-x/
        └── SKILL.md
```

## Licença

Distribuído sob a licença **MIT**. Veja `LICENSE` para mais detalhes.
