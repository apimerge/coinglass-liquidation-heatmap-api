from __future__ import annotations

from contextlib import asynccontextmanager
import os
from pathlib import Path
from typing import Any, Literal

from apify_client import ApifyClient
from fastapi import Depends, FastAPI, Header, HTTPException, Query, status
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = PROJECT_ROOT / ".env"
ACTOR_ID = "api_merge/coinglass-liquidation-heatmap"

HeatmapModel = Literal["model1", "model2", "model3"]
HeatmapInterval = Literal["12h", "24h", "48h", "3d", "1w", "2w", "1mo", "3mo"]


class HeatmapRequest(BaseModel):
    symbol: str = Field(default="BTC", min_length=1, examples=["BTC"])
    model: HeatmapModel = Field(default="model1", examples=["model1"])
    interval: HeatmapInterval = Field(default="24h", examples=["24h"])


@asynccontextmanager
async def lifespan(_: FastAPI):
    load_env_file(ENV_FILE)
    yield


app = FastAPI(
    title="CoinGlass Liquidation Heatmap API",
    description="A tiny REST API wrapper around the Apify CoinGlass Liquidation Heatmap Actor.",
    version="1.0.0",
    lifespan=lifespan,
)


def load_env_file(path: Path) -> None:
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()

        if (value.startswith('"') and value.endswith('"')) or (
            value.startswith("'") and value.endswith("'")
        ):
            value = value[1:-1]

        os.environ.setdefault(key, value)


def is_real_token(token: str | None) -> bool:
    return bool(token and token.strip() and not token.strip().startswith("apify_api_your_"))


def get_bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer":
        return None

    return token.strip()


def get_apify_token(authorization: str | None = Header(default=None)) -> str:
    env_token = os.getenv("APIFY_TOKEN", "").strip()
    if is_real_token(env_token):
        return env_token

    header_token = get_bearer_token(authorization)
    if is_real_token(header_token):
        return header_token

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Set APIFY_TOKEN in .env or send Authorization: Bearer <APIFY_TOKEN>.",
    )


def get_run_value(run: object, api_key: str, attr_name: str | None = None) -> object:
    if isinstance(run, dict):
        return run.get(api_key) or (run.get(attr_name) if attr_name else None)

    if attr_name and hasattr(run, attr_name):
        return getattr(run, attr_name)

    if hasattr(run, api_key):
        return getattr(run, api_key)

    if hasattr(run, "model_dump"):
        data = run.model_dump(by_alias=True)
        return data.get(api_key) or (data.get(attr_name) if attr_name else None)

    return None


def get_run_error_detail(
    client: ApifyClient,
    run: object,
    run_input: dict[str, Any],
) -> dict[str, Any]:
    dataset_id = get_run_value(run, "defaultDatasetId", "default_dataset_id")
    dataset_items: list[dict[str, Any]] = []

    if dataset_id:
        try:
            dataset_items = list(client.dataset(str(dataset_id)).iterate_items())
        except Exception:
            dataset_items = []

    detail: dict[str, Any] = {
        "message": "Actor run did not succeed.",
        "actor": ACTOR_ID,
        "runId": get_run_value(run, "id"),
        "status": get_run_value(run, "status"),
        "statusMessage": get_run_value(run, "statusMessage", "status_message"),
        "exitCode": get_run_value(run, "exitCode", "exit_code"),
        "datasetId": dataset_id,
        "input": run_input,
    }

    if dataset_items:
        detail["datasetItems"] = dataset_items

    return detail


def fetch_heatmap(token: str, request: HeatmapRequest) -> dict[str, Any]:
    run_input = {
        "symbol": request.symbol.upper(),
        "model": request.model,
        "interval": request.interval,
    }

    client = ApifyClient(token)
    try:
        run = client.actor(ACTOR_ID).call(run_input=run_input)

        run_status = get_run_value(run, "status")
        if run_status and run_status != "SUCCEEDED":
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=get_run_error_detail(client, run, run_input),
            )

        dataset_id = get_run_value(run, "defaultDatasetId", "default_dataset_id")
        if not dataset_id:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Actor run did not return a default dataset id.",
            )

        items = list(client.dataset(str(dataset_id)).iterate_items())
        if not items:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Actor finished, but the default dataset is empty.",
            )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Apify request failed. Check your token, actor access, and input values.",
        ) from exc

    return {
        "success": True,
        "actor": ACTOR_ID,
        "runId": get_run_value(run, "id"),
        "datasetId": dataset_id,
        "input": run_input,
        "data": items[0] if len(items) == 1 else items,
    }


@app.get("/")
def root() -> dict[str, Any]:
    return {
        "name": "CoinGlass Liquidation Heatmap API",
        "endpoints": {
            "health": "/health",
            "heatmap": "/heatmap?symbol=BTC&model=model1&interval=24h",
            "docs": "/docs",
        },
    }


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/heatmap")
async def get_heatmap(
    symbol: str = Query(default="BTC", min_length=1),
    model: HeatmapModel = Query(default="model1"),
    interval: HeatmapInterval = Query(default="24h"),
    token: str = Depends(get_apify_token),
) -> dict[str, Any]:
    request = HeatmapRequest(symbol=symbol, model=model, interval=interval)
    return await run_in_threadpool(fetch_heatmap, token, request)


@app.post("/heatmap")
async def post_heatmap(
    request: HeatmapRequest,
    token: str = Depends(get_apify_token),
) -> dict[str, Any]:
    return await run_in_threadpool(fetch_heatmap, token, request)
