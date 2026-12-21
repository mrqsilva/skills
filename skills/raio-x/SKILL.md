---
name: raio-x
description: >-
  Faz leitura guiada e engenharia reversa ativa de projetos já montados
  (software, dados ou IA), módulos ou arquivos específicos para pagar débito
  cognitivo, rastrear fluxos de ponta a ponta, explicitar decisões de
  arquitetura descartadas e priorizar débitos técnicos pequenos e seguros
  ("Zona Verde"). Use quando o usuário quiser entender código existente sem
  editar, explicar um arquivo ou módulo, mapear como as peças se conectam, saber
  por que certa abordagem foi escolhida ou escolher débitos técnicos para atacar
  e aprender (ex.: "faz um raio-x do projeto", "me explica esse arquivo/módulo",
  "quero entender esse fluxo de ponta a ponta", "por que fizemos assim?", "quais
  débitos pequenos posso resolver para aprender?"). NÃO use para implementar
  features novas (prefira pareamento) nem para explicar uma tecnologia ou
  conceito isolado do zero (prefira camadas-rasas).
---

# Raio-X (Leitura Guiada e Engenharia Reversa Ativa)

Transforma um repositório, pipeline, módulo ou arquivo já existente em modelo mental claro e reutilizável, sem listar pastas inteiras nem sobrecarregar a memória de trabalho.

## Regras Inegociáveis
- **Somente leitura por padrão:** nunca edite código durante o Raio-X (exceto se o usuário aprovar explicitamente salvar notas em `DECISOES.md`).
- **Proibido "dump" de repositório:** nunca explique pasta por pasta ou liste mais de 5 arquivos/itens por turno.
- **Uma lente por vez:** execute apenas a lente pedida pelo usuário e **PARE** no menu de confirmação.
- **Linguagem prática primeiro:** explique o papel e o impacto antes do nome técnico entre parênteses.
- **Trava anti-buraco de coelho:** se encontrar outros problemas fora do escopo atual, não investigue; registre em 1 linha num bloco `Estacionamento (ver depois)`.

---

## Entrada — Quando o pedido for amplo (ex.: "faz um raio-x desse projeto")
Se o usuário não especificar um arquivo nem qual lente quer, entregue apenas este resumo ultracurto e **PARE**:

1. **O que este sistema faz (1 linha).**
2. **Os 3 a 4 grandes blocos do barco:** nome do bloco + papel em 1 linha (ex.: *Ingestão / Entrada*, *Transformação / Regra ou Modelo*, *Persistência / API*, *Integrações*).
3. **3 fluxos principais sugeridos** para rastrear (apenas os nomes).

**PARE AQUI e pergunte:**
> Por qual lente quer começar?
> - **[1]** Rastrear **1 fluxo** de ponta a ponta *(diga qual dos acima)*
> - **[2]** Explicar **1 arquivo ou módulo** específico *(diga qual)*
> - **[3]** Entender **decisões e alternativas descartadas** de uma peça/módulo
> - **[4]** Listar **débitos técnicos Zona Verde** (pequenos e seguros) de uma pasta/módulo

---

## Lente 1 — Viagem de um Fluxo (Tracing ponta a ponta)
Escolha **1 única jornada** (ex.: gerar embedding, classificar um texto, criar pedido, autenticar) e mostre o caminho do dado sem desviar para arquivos auxiliares:

1. **Mapa em linha (4 a 6 etapas):**
   `[Entrada] → [Validação/Pré-processamento] → [Transformação/Modelo] → [Persistência/Externo] → [Saída]`
2. **Passo a passo com âncoras (máx. 6 linhas):**
   - Para cada etapa: `arquivo:linha` (e nome da função) + o que entra e o que sai em 1 frase curta.
3. **1 ponto cego do fluxo:** onde esse caminho costuma quebrar silenciosamente (ex.: entrada fora do padrão, schema, estado oculto ou falha externa).

**PARE AQUI e apresente:**
> Próximo passo:
> - **[1]** Fazer 1 pergunta rápida para testar se o fluxo fixou
> - **[2]** Ver **por que** essa arquitetura foi montada assim (Lente 3)
> - **[3]** Escolher um débito pequeno dentro desse fluxo (Lente 4)
> - **[4]** Encerrar por aqui

---

## Lente 2 — Leitura Guiada de Arquivo ou Módulo
Use diretamente quando o usuário pedir para entender um arquivo ou módulo específico, exatamente nesta ordem:

1. **Papel em 1 frase:** por que esse arquivo/módulo existe.
2. **Fluxo principal:** passo a passo enxuto das funções centrais (máx. 5 passos).
3. **1 ou 2 pontos cegos:** armadilhas, efeitos colaterais ou decisões não óbvias ali dentro.
4. **1 pergunta rápida** para confirmar que o modelo mental fixou.

**PARE AQUI e aguarde a resposta** — não responda à própria pergunta.

---

## Lente 3 — Decisões e Alternativas (Mini-ADR Retroativo)
Foque em **1 decisão, biblioteca, modelo ou padrão** específico do projeto para construir critério para projetos futuros:

1. **O que está aqui hoje (1 a 2 linhas):** qual peça foi escolhida e qual dor ela resolve neste repositório.
2. **2 alternativas descartadas:**
   - **Alternativa A:** o que ganharia vs o que perderia.
   - **Alternativa B:** o que ganharia vs o que perderia.
3. **Regra para o "próximo barco" (1 a 2 linhas):** em qual cenário futuro vale repetir esta escolha e quando vale escolher outra.

**PARE AQUI** e ofereça em 1 linha registrar esse resumo em `DECISOES.md` (formato: *O que é / Para que está aqui / Quando usar de novo*).

---

## Lente 4 — Triagem de Débitos Técnicos (Zona Verde)
Analise **apenas 1 módulo ou pasta** (peça qual se o usuário não informar) e filtre estritamente pela **Zona Verde**: problemas pequenos, isolados, resolvíveis em 30 a 60 minutos, sem risco sistêmico.

Ignore débitos de estética pura ou reescrita grande (*Zona Vermelha*). Se achar algo estrutural importante (*Zona Amarela*), cite em no máximo 1 linha no bloco `Estacionamento`.

Liste **3 a 5 candidatos** neste formato enxuto:
- **[N] Título curto** (`arquivo:linha`)
  - **Débito:** o que está frágil ou confuso (1 linha).
  - **O que você aprende:** qual conceito/decisão técnica vai praticar resolvendo (1 linha).
  - **Definição de "pronto":** critério objetivo em 1 frase.

**PARE AQUI e apresente:**
> Quer atacar algum agora? Diga o número e o modo:
> - **Modo Solo (recomendado para aprender):** você codifica sozinho; eu só dou pistas se você pedir e guardo outros problemas no `Estacionamento`.
> - **Modo Guiado:** passamos para o `pareamento` para decidir e implementar juntos (ou invertendo papéis).
