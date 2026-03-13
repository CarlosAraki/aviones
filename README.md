# Monitor de Passagens Aéreas

Aplicação Python on-premise que monitora preços de passagens aéreas de hora em hora, buscando ofertas promocionais e enviando alertas via Telegram.

## Arquitetura

- **config.py** – Carrega variáveis de ambiente e `flights_config.json`
- **flight_search.py** – Busca voos via Tequila/Kiwi API
- **database.py** – SQLite para armazenar o menor preço por rota (evita alertas duplicados)
- **telegram_notifier.py** – Envia alertas formatados no Telegram
- **main.py** – Orquestra o job com APScheduler (execução a cada 1 hora)

## Pré-requisitos

- Docker e Docker Compose
- Conta no [Tequila/Kiwi](https://tequila.kiwi.com) (API de voos)
- Bot do Telegram

---

## 1. Gerar token do Telegram

1. Abra o Telegram e pesquise por **@BotFather**
2. Envie `/newbot` e siga as instruções para criar um bot
3. Copie o **token** retornado (ex: `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)
4. Para obter o **Chat ID**:
   - Envie uma mensagem qualquer para o seu bot
   - Acesse: `https://api.telegram.org/bot<SEU_TOKEN>/getUpdates`
   - No JSON, procure `"chat":{"id":123456789}` – esse número é o `TELEGRAM_CHAT_ID`

---

## 2. Obter chave da API Tequila

1. Acesse [tequila.kiwi.com](https://tequila.kiwi.com/portal/login)
2. Faça login ou crie uma conta
3. No portal, gere ou copie sua **API Key**
4. Plano gratuito: ~100 requisições/minuto

---

## 3. Configurar o .env

```bash
cp .env.example .env
```

Edite o `.env` e preencha:

```env
TELEGRAM_BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrsTUVwxyz
TELEGRAM_CHAT_ID=123456789
FLIGHT_API_KEY=sua_chave_tequila_aqui
```

**Importante:** não commite o arquivo `.env`.

---

## 4. Configurar voos (flights_config.json)

Edite `flights_config.json` com seus critérios:

| Campo | Descrição |
|-------|-----------|
| `origins` | Lista de aeroportos de origem (códigos IATA: GRU, CGH, etc.) |
| `destinations` | Lista de aeroportos de destino |
| `departure_date_range` | `start` e `end` (YYYY-MM-DD) para datas de ida |
| `return_date_range` | `start` e `end` para datas de volta |
| `target_price_brl` | Preço máximo desejado (R$) – só alerta se encontrar abaixo |
| `nights_in_destination_min/max` | Mínimo e máximo de noites no destino |

Exemplo:

```json
{
  "origins": ["GRU", "CGH"],
  "destinations": ["LIS", "OPO", "MAD"],
  "departure_date_range": { "start": "2025-04-01", "end": "2025-06-30" },
  "return_date_range": { "start": "2025-04-15", "end": "2025-07-15" },
  "target_price_brl": 2500,
  "nights_in_destination_min": 6,
  "nights_in_destination_max": 29
}
```

---

## 5. Subir com Docker

Na pasta do projeto:

```bash
docker-compose up -d --build
```

A aplicação irá:

- Rodar em background (`-d`)
- Executar a primeira busca imediatamente
- Repetir a cada 1 hora
- Persistir o banco SQLite em `./data/`

### Ver logs

```bash
docker logs -f flight-monitor
```

### Parar

```bash
docker-compose down
```

---

## Fluxo de funcionamento

1. A cada hora, a aplicação busca voos para todas as combinações origem × destino
2. Filtra resultados pelo `target_price_brl`
3. Para cada voo retornado, verifica no SQLite se o preço é o menor já visto para aquela rota
4. Se for menor (ou primeira vez): envia alerta no Telegram e salva o preço
5. Se não for menor: ignora (evita alertas repetidos)

---

## Estrutura de arquivos

```
.
├── config.py
├── database.py
├── flight_search.py
├── telegram_notifier.py
├── main.py
├── flights_config.json
├── .env.example
├── .env                 # (não versionar)
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── README.md
└── data/                # SQLite (criado automaticamente)
    └── flights.db
```

---

## Resiliência

- Erros de rede ou timeout são logados e a aplicação tenta novamente na próxima hora
- O scheduler não encerra em caso de falha em uma execução
- Logs vão para `stdout` para visualização com `docker logs`
