# CoinGlass Liquidation Heatmap API

Run a tiny REST API for CoinGlass liquidation heatmap data, powered by the Apify Actor:

https://apify.com/api_merge/coinglass-liquidation-heatmap

This project is for developers who want a simple endpoint like:

```text
GET /heatmap?symbol=BTC&model=model1&interval=24h
```

No scraper setup. No browser automation. Just send a request and get clean JSON.

## Run the API

Install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Start FastAPI:

```bash
uvicorn app.main:app --reload
```

Open the interactive docs:

```text
http://127.0.0.1:8000/docs
```

## Call the API

Send your Apify token with the request:

```bash
curl "http://127.0.0.1:8000/heatmap?symbol=BTC&model=model1&interval=24h" \
  -H "Authorization: Bearer apify_api_your_token_here"
```

Response shape:

```json
{
  "success": true,
  "actor": "api_merge/coinglass-liquidation-heatmap",
  "runId": "abc123",
  "datasetId": "def456",
  "input": {
    "symbol": "BTC",
    "model": "model1",
    "interval": "24h"
  },
  "data": {
    "success": true,
    "message": "Liquidation heatmap data fetched successfully.",
    "y_axis": [47968.54, 48000.0, 48031.46],
    "liquidation_leverage_data": [
      [5, 124, 2288867.26],
      [6, 123, 318624.82]
    ],
    "price_candlesticks": [
      [
        1722676500,
        "61486",
        "61596.4",
        "61434.4",
        "61539.9",
        "63753192.1129"
      ]
    ],
    "updateTime": 1779381262573
  }
}
```

## Optional: use .env

If you do not want to send the token in every request:

```bash
cp .env.example .env
```

Edit `.env`:

```env
APIFY_TOKEN=apify_api_your_real_token_here
SYMBOL=BTC
MODEL=model1
INTERVAL=24h
```

Then call the API without the `Authorization` header:

```bash
curl "http://127.0.0.1:8000/heatmap?symbol=ETH&model=model2&interval=1w"
```

Keep `.env` private. It is ignored by Git.

## POST example

```bash
curl -X POST "http://127.0.0.1:8000/heatmap" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer apify_api_your_token_here" \
  -d '{"symbol":"SOL","model":"model1","interval":"48h"}'
```

## Error response

If the Apify Actor finishes with a non-success status, the API returns run details and any dataset error items that were available.

```json
{
  "detail": {
    "message": "Actor run did not succeed.",
    "actor": "api_merge/coinglass-liquidation-heatmap",
    "runId": "abc123",
    "status": "FAILED",
    "statusMessage": "CoinGlass did not return usable data right now.",
    "exitCode": 91,
    "datasetId": "def456",
    "input": {
      "symbol": "BTC",
      "model": "model1",
      "interval": "24h"
    },
    "datasetItems": []
  }
}
```

## Input

| Field | Required | Example | Description |
| --- | --- | --- | --- |
| `symbol` | Yes | `BTC` | Market symbol to fetch. Use symbols such as `BTC`, `ETH`, or `SOL`. |
| `model` | Yes | `model1` | Heatmap model. Options: `model1`, `model2`, `model3`. |
| `interval` | Yes | `24h` | Time range. Options: `12h`, `24h`, `48h`, `3d`, `1w`, `2w`, `1mo`, `3mo`. |

## Python script

You can also run the Actor directly from a Python script:

```bash
python examples/run_heatmap.py
```

The script asks for your Apify token in a hidden prompt, starts the Actor, prints the dataset result, and saves it to `result.json`.

Override the input:

```bash
python examples/run_heatmap.py --symbol SOL --model model1 --interval 48h
```

## Get an Apify token

1. Open Apify Console.
2. Go to **API & Integrations**.
3. Copy or create an API token.
4. Use it in the `Authorization` header, paste it into the script prompt, or save it in `.env` as `APIFY_TOKEN`.

## What you can build

- Crypto liquidation dashboards
- Market monitoring scripts
- Trading research notebooks
- Alerts around dense liquidation zones
- Scheduled heatmap snapshots through Apify

## Deployment note

If you deploy this API publicly with your own `APIFY_TOKEN` in `.env`, protect the service with your own auth, rate limits, or billing. Otherwise, public users can consume your Apify account.

## Official Apify API examples

Use the hosted Actor and Apify API examples here:

https://apify.com/api_merge/coinglass-liquidation-heatmap/api/python

## Files

```text
.
├── .env.example
├── README.md
├── requirements.txt
├── app
│   ├── __init__.py
│   └── main.py
└── examples
    ├── fastapi.md
    ├── python.md
    └── run_heatmap.py
```
