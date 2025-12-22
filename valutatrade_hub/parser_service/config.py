import json
import os
from dataclasses import dataclass
from typing import Any, TypedDict


@dataclass
class ParserConfig:
    CRYPTO_ID_MAP = {"BTC": "bitcoin", "ETH": "ethereum", "SOL": "solana"}
    FIAT_CURRENCIES = ["USD", "EUR", "RUB", "GBP", "CNY"]
    CRYPTO_CURRENCIES = ["BTC", "ETH", "SOL"]
    BASE_FIAT_CURRENCY = "USD"
    REQUEST_TIMEOUT = 10

    RATES_PATH = "data/rates.json"
    EXCHANGE_LOG_PATH = "data/exchange_rates.json"

    EXCHANGERATE_API_KEY: str = os.getenv("EXCHANGERATE_API_KEY") or ""
    ER_URL = "https://v6.exchangerate-api.com/v6/{key}/latest/{currency}"
    CG_API =  "https://api.coingecko.com/api/v3/simple/price?ids={currency_ids}&vs_currencies={base}"

@dataclass
class ExchangeLog:
    id: str
    from_currency: str
    to_currency: str
    rate: float
    timestamp: str
    source: str
    meta: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "from_currency": self.from_currency,
            "to_currency": self.to_currency,
            "rate": self.rate,
            "timestamp": self.timestamp,
            "source": self.source,
            "meta": self.meta,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ExchangeLog":
        return cls(
            id=data["id"],
            from_currency=data["from_currency"],
            to_currency=data["to_currency"],
            rate=data["rate"],
            timestamp=data["timestamp"],
            source=data["source"],
            meta=data["meta"],
        )

class RatePair(TypedDict):
    rate: float
    updated_at: str
    source: str

class RatesJson(TypedDict):
    pairs: dict[str, RatePair]
    last_refresh: str


with open("data/secret.json") as f:
    secret = json.load(f)
    ER_API = secret.get("ER_API")
    # CG_API = secret.get("CG_API")

 
