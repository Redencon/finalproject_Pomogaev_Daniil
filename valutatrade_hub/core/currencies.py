import abc


class Currency(abc.ABC):
    # name: str
    # code: str
    def __init__(self, name: str, code: str) -> None:
        if not name:
            raise ValueError("Название не может быть пустым")
        if not code.isalpha() or len(code) > 5 or len(code) < 2 or " " in code:
            raise ValueError("Код валюты не соответствует требованиям")
        self.name = name
        self.code = code.upper()

    @abc.abstractmethod
    def get_display_info(self) -> str:
        pass

class FiatCurrency(Currency):
    def __init__(self, name: str, code: str, issuing_country: str) -> None:
        super().__init__(name, code)
        self.issuing_country = issuing_country
    
    def get_display_info(self) -> str:
        return f"[FIAT] {self.code} — {self.name} (Issuing: {self.issuing_country})"

class CryptoCurrency(Currency):
    def __init__(self, name: str, code: str, algorithm: str, market_cap: float) -> None:
        super().__init__(name, code)
        self.algorithm = algorithm
        self.market_cap = market_cap

    def get_display_info(self) -> str:
        return (
            f"[CRYPTO] {self.code} — {self.name} "+
            f"(Algo: {self.algorithm}, MCAP: {self.market_cap:.2e})"
        )

currencies: dict[str, Currency] = {} 
def get_currency(code: str) -> Currency:
    if code not in currencies:
        raise ValueError(f"Валюта {code} не найдена")
    return currencies[code]
