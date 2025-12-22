import abc
import json

import requests

from ..core.exceptions import ApiRequestError
from .config import ParserConfig


class BaseApiClient(abc.ABC):
    @abc.abstractmethod
    def fetch_rates(self) -> dict:
        pass


class CoinGeckoClient(BaseApiClient):
    def fetch_rates(self) -> dict:
        url = ParserConfig.CG_API.format(
            currency_ids=",".join(ParserConfig.CRYPTO_ID_MAP.values()),
            base=ParserConfig.BASE_FIAT_CURRENCY.lower()
        )
        map_reverse = {v: k for k, v in ParserConfig.CRYPTO_ID_MAP.items()}
        try:
            result = requests.get(url)
            data = json.loads(result.text)
            return {
                f"{map_reverse[currency]}_{ParserConfig.BASE_FIAT_CURRENCY}":
                value[ParserConfig.BASE_FIAT_CURRENCY.lower()]
                for currency, value in data.items()
            }
        except Exception as e:
            raise ApiRequestError(f"Error fetching rates from CoinGecko: {e}")

class ExchangeRateApiClient(BaseApiClient):
    def fetch_rates(self) -> dict:
        url = ParserConfig.ER_URL.format(
            key=ParserConfig.EXCHANGERATE_API_KEY,
            currency=ParserConfig.BASE_FIAT_CURRENCY
        )
        try:
            result = requests.get(url)
            data = json.loads(result.text)
            return {
                f"{currency}_{ParserConfig.BASE_FIAT_CURRENCY}": value
                for currency, value in data["rates"].items()
            }
        except Exception as e:
            raise ApiRequestError(f"Error fetching rates from ExchangeRateApi: {e}")