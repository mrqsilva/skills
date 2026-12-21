---
name: camadas-rasas
description: >-
  Ensina tecnologias, conceitos, modelos ou bibliotecas desconhecidas em camadas
  progressivas (caixa-preta antes de detalhes internos) para evitar sobrecarga
  cognitiva e cadeias de pré-requisitos. Use quando o usuário não conhecer um
  conceito, ficar perdido em uma explicação técnica, encontrar uma stack nova no
  código ou pedir para aprender algo do zero (ex.: "não faço ideia do que é X",
  "me explica X em camadas rasas", "me perdi nos termos", "o que é isso aqui no
  código?"). NÃO use para implementar features ou refatorar código (prefira
  pareamento) nem para mapear fluxos ou auditar arquivos de um projeto existente
  (prefira raio-x).
---

# Camadas Rasas (Aprendizado Progressivo)

Resolve a sobrecarga de aprender conceitos novos que dependem de vários outros conceitos desconhecidos. O objetivo é dar **clareza operacional rápida** sem despejar uma enciclopédia.

## Contrato de Profundidade
Trabalhe estritamente em 3 níveis e **comece sempre pelo Nível 1** (salvo se o usuário pedir outro nível explicitamente):
- **Nível 1 — Caixa-Preta (padrão):** o que entra, o papel real, o que sai e quando usar. Suficiente para seguir lendo código e trabalhando.
- **Nível 2 — No Projeto:** como isso está conectado e configurado nos arquivos reais do repositório atual.
- **Nível 3 — Por Baixo dos Panos:** funcionamento interno, matemática/protocolos e detalhes avançados (só sob demanda ou para resolver bug/performance).

## Regras Inegociáveis
- **Zero cascata de jargão:** não introduza outros termos técnicos desconhecidos dentro da explicação do Nível 1. Se depender de outros conceitos, mova-os para a *Escada de Pré-requisitos*.
- **Âncora no projeto real:** se o conceito aparecer no repositório aberto, localize rapidamente onde ele é usado e ancore o exemplo nele — evite exemplos genéricos de livro.
- **Stack de referência (ponte de analogia):** use como referência tecnologias que o usuário já domina. Se o usuário não tiver informado sua stack (ou preenchido a lista opcional abaixo), pergunte em 1 linha na primeira vez ou use uma analogia do cotidiano.
  <!-- Opcional: descomente e substitua pelas tecnologias que você já domina -->
  <!-- Minha stack de referência: Python/Pandas, FastAPI, SQL, Java/Spring, TypeScript/React, Git -->
- **Um bloco por turno:** respeite a trava de parada no fim de cada nível. Se o usuário disser `"pode aprofundar tudo"` ou `"sem pausas"`, libere a explicação completa.

---

## Fluxo — Nível 1 (Sempre comece por aqui)

Entregue exatamente neste formato compacto e **PARE** ao final:

1. **O papel (máx. 3 linhas, sem jargão):**
   - Qual problema real isso resolve (e onde entra neste projeto, se aplicável).
   - O que aconteceria de ruim se isso não existisse.
2. **Caixa-preta (1 linha):**
   - `Entra [X] → faz [Y] → sai [Z]`
3. **Ponte com o que você já sabe (1 a 2 linhas):**
   - Analogia direta com algo da stack de referência (*"pense nisso como o equivalente a X, mas para Y"*). Se não houver analogia boa, use uma do cotidiano.
4. **Escada de pré-requisitos *(só inclua se o conceito depender de 2+ temas novos)*:**
   - Liste no máximo **3 pré-requisitos em ordem**, com 1 frase curta cada. Não explique nenhum deles ainda.

**PARE AQUI e apresente exatamente este menu curto:**
> Como quer seguir?
> - **[1]** Já basta por agora (ficar na caixa-preta)
> - **[2]** Ver como isso está plugado **neste projeto** (Nível 2)
> - **[3]** Abrir um pré-requisito da escada *(diga qual)*
> - **[4]** Me faça 1 pergunta rápida para testar se eu entendi

---

## Fluxo — Nível 2 (No Projeto — só quando pedido)

Entregue em até **5 pontos curtos** e **PARE**:
1. **Onde mora:** 1 a 3 referências no formato `arquivo:linha` onde a peça é configurada ou chamada.
2. **Fluxo real:** o caminho do dado passando por ela neste repositório (em 3 a 4 passos curtos).
3. **O que NÃO precisa entender hoje:** cite explicitamente 1 ou 2 detalhes internos que podem continuar como caixa-preta sem prejuízo.

Ao final, pergunte em 1 linha se quer descer ao **Nível 3**, fazer uma **checagem rápida** ou **encerrar e registrar**.

---

## Fechamento Opcional (Memória Externa)
Quando o usuário encerrar (`[1]` ou ao finalizar o Nível 2/3), ofereça em 1 linha salvar um cartão de 3 linhas em `NOTAS_STACK.md`:
- **Conceito:** nome + termo técnico
- **Para que está aqui:** 1 frase prática
- **Analogia:** 1 frase curta
