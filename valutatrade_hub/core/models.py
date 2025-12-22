import hashlib
from datetime import datetime

EXCHANGE_RATE = {
    'USD': 1.0,
    'EUR': 0.85,
    'GBP': 0.75,
    'BTC': 10000.0
}


class User:
    def __init__(
        self, user_id: int, username: str,
        hashed_password: str, salt: str, registration_date: datetime
    ):
        self._user_id: int = user_id
        self._username: str = username
        self._hashed_password: bytes = hashed_password.encode()
        self._salt: str = salt
        self._registration_date: datetime = registration_date

    def get_user_info(self):
        return {
            'user_id': self.user_id,
            'username': self.username,
            'registration_date': self.registration_date.strftime('%Y-%m-%dT%H:%M:%S'),
            'hashed_password': self.hashed_password,
            'salt': self.salt
        }

    def change_password(self, new_password: str):
        self._salt = self.generate_salt()
        self._hashed_password = self.generate_hashed_password(
            new_password, self.salt
        ).encode()

    def verify_password(self, password: str) -> bool:
        if hashlib.sha256(
            (password + self.salt).encode()
        ).hexdigest() == self._hashed_password.decode():
            return True
        return False
    
    @property
    def user_id(self) -> int:
        return self._user_id

    @user_id.setter
    def user_id(self, user_id: int):
        self._user_id = user_id

    @property
    def username(self) -> str:
        return self._username
    
    @username.setter
    def username(self, username: str):
        if not username:
            raise ValueError("Username cannot be empty")
        self._username = username

    @property
    def registration_date(self) -> datetime:
        return self._registration_date

    @property
    def hashed_password(self) -> str:
        return self._hashed_password.decode()

    @staticmethod
    def generate_salt() -> str:
        return hashlib.sha256(str(datetime.now()).encode()).hexdigest()
    
    @staticmethod
    def generate_hashed_password(password: str, salt: str) -> str:
        return hashlib.sha256((password + salt).encode()).hexdigest()

    @hashed_password.setter
    def hashed_password(self, hashed_password: str):
        if not hashed_password:
            raise ValueError("Hashed password cannot be empty")
        if len(hashed_password) < 4:
            raise ValueError("Hashed password must be at least 4 characters long")
        self.change_password(hashed_password)

    @property
    def salt(self) -> str:
        return self._salt

    @classmethod
    def new_user(cls, user_id, username, password):
        salt = cls.generate_salt()
        hashed_password = cls.generate_hashed_password(password, salt)
        return cls(user_id, username, hashed_password, salt, datetime.now())

class Wallet:
    def __init__(self, currency_code: str, balance: float = 0.0) -> None:
        self.currency_code: str = currency_code
        self.balance = balance

    def deposit(self, amount: float) -> None:
        if amount < 0:
            raise ValueError("Amount cannot be negative")
        self.balance += amount

    def withdraw(self, amount: float) -> None:
        if amount < 0:
            raise ValueError("Amount cannot be negative")
        if self._balance < amount:
            raise ValueError("Insufficient funds")
        self.balance -= amount

    @property
    def balance(self) -> float:
        return self._balance

    @balance.setter
    def balance(self, balance: float) -> None:
        if balance < 0:
            raise ValueError("Balance cannot be negative")
        if not isinstance(balance, float):
            raise ValueError("Balance must be a float")
        self._balance = balance

    def get_balance_info(self):
        return {
            'currency_code': self.currency_code,
            'balance': self.balance
        }


class Portfolio:
    def __init__(self, user_id: int, wallets: dict[str, Wallet]) -> None:
        self._user_id: int = user_id
        self._wallets: dict[str, Wallet] = wallets

    def add_currency(self, currency_code: str):
        if currency_code in self._wallets:
            raise ValueError("Currency already exists")
        self._wallets[currency_code] = Wallet(currency_code)

    def get_wallet(self, currency_code: str) -> Wallet|None:
        return self._wallets.get(currency_code)

    def get_total_value(self) -> float:
        total_value = 0.0
        for wallet in self._wallets.values():
            if wallet.currency_code not in EXCHANGE_RATE:
                continue
            unit_multiplier = EXCHANGE_RATE[wallet.currency_code]
            total_value += wallet.balance * unit_multiplier
        return total_value

    @property
    def user(self) -> int:
        return self._user_id

    @property
    def wallets(self) -> dict[str, Wallet]:
        return self._wallets.copy()

    def get_portfolio_info(self):
        return {
            'user_id': self.user,
            'wallets': {
                code: {'balance': self._wallets[code].balance}
                for code in self.wallets
            }
        }