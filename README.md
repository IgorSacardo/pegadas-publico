# Pegadas

**Uma trilha para treinar habilidades sociais: sem pontos, sem pressa e sem pegadinha.**

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.162-009688?logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Testes](https://img.shields.io/badge/testes-134%20passando-2E7D32)
![TCC](https://img.shields.io/badge/TCC-FAFRAM%202026-555555)

A Pegadas é uma plataforma web gamificada que apoia o trabalho com **habilidades sociais de crianças e adolescentes com Transtorno do Espectro Autista (TEA)**, de até 16 anos. Ela é sempre usada com um profissional do lado.

A ideia nasceu de um problema prático que a gente viu em equipes clínicas especializadas e em associações como as APAEs. Quase toda ferramenta gamificada que existe foi pensada para a escola, não para o atendimento. E muitas funcionam à base de pontos, medalhas e prêmios. Aqui a gente foi por outro caminho: a plataforma **explica** a resposta em vez de premiar, e essa explicação vai diminuindo à medida que a criança aprende.

> [!NOTE]
> **Pegadas** é o nome que quem usa vê. Por dentro, o nome técnico continua `trilha-social`: é ele que aparece nos pacotes, nas pastas, no banco, nas variáveis de ambiente e nos serviços do Render e da Vercel.

---

## O que dá para fazer nela

Por enquanto, são duas atividades, percorridas numa trilha de 14 paradas:

| Etapa | Habilidade | Itens |
| --- | --- | --- |
| **A – Emoções** | reconhecer alegria, tristeza, raiva e medo | E1 a E8 |
| **B – Civilidade** | cumprimentar, agradecer e pedir | C1 a C6 |

Cada parada mostra uma ilustração, uma pergunta e três respostas.

## O que a gente fez diferente

- **Sem prêmio, com explicação.** Não tem pontos, medalhas, ranking, vidas nem cronômetro. Quando a criança acerta, a plataforma explica por que a resposta está certa.
- **O apoio vai saindo aos poucos (esvanecimento).** O retorno começa completo, fica mais curto e, no fim, só o marcador anda na trilha. Assim a habilidade não fica dependendo da plataforma.
- **Tudo previsível.** Nada avança sozinho, os botões nunca mudam de lugar e toda troca de tela é avisada antes ("Próxima: ...").
- **Ajustável para cada participante:** cores, animações, som, tamanho do texto, alto contraste, ritmo, leitura em voz alta e os limites do esvanecimento.
- **Nenhum dado pessoal da criança.** O participante é só um código, como `DEM-AAA`. Não tem nome, foto nem campo de texto livre.

## Como é uma sessão

```mermaid
flowchart LR
    A["Como você está<br/>se sentindo?"] --> B[Escolha do<br/>marcador]
    B --> C[Mapa]
    C --> D["Emoções<br/>E1 a E8"]
    D --> E[Mapa]
    E --> F[Resumo de<br/>Emoções]
    F --> G[Mapa]
    G --> H["Civilidade<br/>C1 a C6"]
    H --> I[Mapa]
    I --> J[Resumo de<br/>Civilidade]
    J --> K[Mapa]
    K --> L((Fim))
```

- **Se errar:** no 1º erro, vem uma pista, e a alternativa escolhida fica desabilitada. No 2º, a plataforma explica a resposta e deixa só a certa disponível, com o rótulo "Escolha esta". Escolhida a certa, aparece "Isso." e o botão Continuar.
- **Ritmo:** entre uma pergunta e outra, o mapa aparece ou não, dependendo do ritmo configurado ("Direto", que é o padrão, ou "Com mapa entre as perguntas").
- **Leitura em voz alta:** quando está ligada, cada texto ganha um botão "Ouvir". Ele só lê quando alguém toca, e usa a voz em português instalada no aparelho.
- **Saída:** o profissional sai pelo link **Encerrar**, no rodapé, digitando a senha. Pode encerrar, voltar ou pausar. Ao retomar, a sessão volta exatamente na mesma tela.

### O esvanecimento, em um desenho

```mermaid
stateDiagram-v2
    direction LR
    state "Aprendizagem" as A
    state "Consolidação" as C
    state "Manutenção" as M
    A --> C: 3 acertos de primeira
    C --> M: 5 acertos de primeira
    M --> C: 1 erro
    C --> A: 1 erro
```

| Etapa | O que aparece quando acerta |
| --- | --- |
| Aprendizagem | "Resposta certa." e a explicação completa |
| Consolidação | "Resposta certa." e uma pista |
| Manutenção | nenhum texto: só o marcador anda uma parada |

Só a primeira resposta de cada pergunta conta. Os limites 3 e 5 são o padrão, e o profissional pode mudar. Toda mudança de etapa ganha uma tela de aviso antes de valer. A regra completa está em [`docs/decisoes.md`](docs/decisoes.md), itens 5 a 13.

---

## Do que ela é feita

| Parte | Tecnologia |
| --- | --- |
| API | Python 3.13, FastAPI, SQLAlchemy 2, Alembic |
| Banco | PostgreSQL 16 |
| Interface | Next.js 16, React 19, Tailwind CSS 4 |
| Hospedagem | API e banco no Render, interface na Vercel |

```
backend/    API: FastAPI + SQLAlchemy 2 + Alembic + PostgreSQL 16
            conteudo/   tipos.json e itens.json (os 14 itens da trilha)
frontend/   Next.js 16 + React 19 + Tailwind CSS 4
            public/estimulos/   E1–E8, C1–C6, M1–M3 (marcadores) e T1 (mapa antigo, sem uso)
docs/       decisoes.md (escolhas e custos) · rastreabilidade.md (requisito → código → teste)
```

## Rodando na sua máquina

Você vai precisar de: **Python 3.13** (o mínimo é 3.12), **Node 22.18+** (ou 24 LTS) e **Docker** (ou um PostgreSQL 16 seu).

**1. Banco**

```bash
docker compose up -d        # cria trilha_social e trilha_social_teste na porta 5432
```

**2. API** (terminal 1)

```bash
cd backend
python3.13 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
alembic upgrade head                                             # rode de novo sempre que atualizar o código
python -m app.cli criar-profissional --nome "Teste" --email teste@example.com
python -m app.cli carregar-conteudo                              # tipos e itens (também depois de atualizar)
python -m app.cli semear-demonstracao --email teste@example.com  # perfis A, B e C
uvicorn app.main:app --reload                                    # http://localhost:8000/api/docs
```

**3. Interface** (terminal 2)

```bash
cd frontend
npm ci
cp .env.example .env.local
npm run dev                                                      # http://localhost:3000
```

Pronto: é só entrar em `http://localhost:3000` com o e-mail e a senha do profissional que você criou.

> [!TIP]
> Esqueceu a senha? A plataforma não manda e-mail. Rode
> `python -m app.cli redefinir-senha --email teste@example.com`, que também derruba os logins abertos.

## Participantes de demonstração

São três perfis fictícios, para ver a plataforma funcionando com configurações diferentes:

| Código | Perfil | Configuração |
| --- | --- | --- |
| `DEM-AAA` | A | intensidade média, animações reduzidas, som ligado; Aprendizagem nas duas atividades |
| `DEM-BBB` | B | intensidade baixa, sem animações, sem som; Consolidação em Emoções e Manutenção em Civilidade |
| `DEM-CCC` | C | intensidade baixa, sem animações, sem som; limites do esvanecimento 5 e 8; mapa entre as perguntas |

Para zerar os três antes de uma demonstração (apaga as sessões e as respostas deles):

```bash
python -m app.cli semear-demonstracao --email teste@example.com --redefinir
```

## Testes e verificações

| Comando | O que confere |
| --- | --- |
| `cd backend && pytest` | 134 testes contra um PostgreSQL de verdade: regras do esvanecimento, fluxo completo da trilha, retomada, conteúdo, perfis de demonstração, login, isolamento entre profissionais, migrações iguais aos modelos e contrato da API |
| `cd backend && ruff check . && ruff format --check .` | estilo e erros comuns |
| `cd frontend && npm run verificar` | ESLint (inclusive: nada de navegar por rota no modo participante), tipos, nenhuma cor, duração, estilo fixo ou temporizador fora dos tokens, e o contraste WCAG de todas as paletas |

Mexeu na API? Rode `python -m app.cli exportar-openapi openapi.json` no backend e `npm run gerar:tipos` no frontend. Se esquecer, o teste `test_contrato_openapi_esta_atualizado` avisa.

## Colocando no ar

**API e banco no Render:** New → Blueprint → este repositório. Ele usa o `render.yaml`, e a migração roda toda vez que o serviço sobe.

**Interface na Vercel:** importe o repositório, coloque *Root Directory* = `frontend` e cadastre a variável `TS_URL_API` com a URL do serviço no Render **antes** do primeiro build, porque ela é lida durante o build. O navegador só conversa com o domínio da Vercel, e tudo em `/api/*` é repassado para o Render.

**Criar profissional, carregar conteúdo e demonstração em produção:** o Render gratuito não tem terminal. Rode os comandos no seu computador, apontando para a URL **externa** do banco (Render → banco → Connect → External):

```bash
cd backend
export TS_URL_BANCO="<url externa>"
python -m app.cli criar-profissional --nome "..." --email "..."
python -m app.cli carregar-conteudo
python -m app.cli semear-demonstracao --email "..."
```

> [!WARNING]
> **Plano gratuito do Render:** a API dorme depois de 15 min sem uso e leva cerca de 1 min para acordar. Abra o painel antes do atendimento. O PostgreSQL gratuito **expira 30 dias depois de criado** e **não tem backup**. Para usar de verdade, com dados reais, contrate um plano pago. Os detalhes estão em [`docs/decisoes.md`](docs/decisoes.md#infraestrutura).

## Documentação

- [`docs/decisoes.md`](docs/decisoes.md): cada escolha do projeto, o motivo e o custo dela.
- [`docs/rastreabilidade.md`](docs/rastreabilidade.md): cada requisito ligado ao código que o implementa e ao teste que o confere.

## Quem fez

Trabalho de conclusão do curso de **Sistemas de Informação** da Faculdade Dr. Francisco Maeda (FAFRAM), em Ituverava-SP, 2026.

- Igor Ortegozo Sacardo
- Matheus Cestari de Mello
- Orientação: Prof. Esp. Carlos Augusto Tetsuo Ito

## Uso de IA

O código-fonte foi desenvolvido com o apoio do Claude (Anthropic), um assistente de IA. As ilustrações dos estímulos foram geradas pelos autores com o Gemini (Google). O uso de IA também está declarado no TCC.