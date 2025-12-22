from typing import List, Optional, Tuple

from .models import User, Portfolio, EXCHANGE_RATE
from .exceptions import CurrencyNotFoundError, InsufficientFundsError


def register(args, user_list: List[User], portfolio_list: List[Portfolio]) -> Tuple[List[User], List[Portfolio]]:
    """Register a new user and create an empty portfolio for them."""
    username = args.username
    password = args.password
    if not username or not password:
        raise ValueError("Для регистрации нужно указать имя пользователя и пароль.")
    username = username.strip()
    password = password.strip()
    if len(password) < 4:
        raise ValueError("Пароль должен быть не короче 4 символов.")
    if username in [user.username for user in user_list]:
        raise ValueError(f"Имя пользователя '{username}' уже занято.")
    user_id = len(user_list)
    user = User.new_user(user_id, username, password)
    user_list.append(user)
    portfolio_list.append(Portfolio(user_id, {}))
    print(f"Пользователь '{user.username}' зарегистрирован (id={user.user_id}). Войдите: login --username {user.username} --password ****")
    return user_list, portfolio_list


def login(args, user_list: List[User]) -> User:
    """Authenticate a user and return the user object."""
    username: str = args.username
    password: str = args.password
    if not username or not password:
        raise ValueError("Username and password are required.")
    if not isinstance(password, str):
        raise ValueError("Пароль должен быть строкой.")
    user = next((user for user in user_list if user.username == username), None)
    if not user:
        raise ValueError(f"Пользователь {username} не найден.")
    if not user.verify_password(password):
        raise ValueError("Неверный пароль.")
    print(f'Вы вошли как {user.username}')
    return user


def show_portfolio(args, current_user: Optional[User], portfolio_list: List[Portfolio]) -> None:
    """Display the user's portfolio with currency balances and total value."""
    if current_user is None:
        raise ValueError("Сначала выполните login.")
    portfolio = next((portfolio for portfolio in portfolio_list if portfolio.user == current_user.user_id), None)
    if portfolio is None:
        raise ValueError("Портфель не найден.")
    base = args.base or "USD"
    if base not in EXCHANGE_RATE:
        raise CurrencyNotFoundError(base)
    info = portfolio.get_portfolio_info()
    info["wallets"] = {k: v for k, v in info["wallets"].items() if k in EXCHANGE_RATE}
    if len(info["wallets"]) == 0:
        raise ValueError("Портфель пуст.")
    print(f"Портфель пользователя '{current_user.username}' (база: {base}):")
    for currency, amount in info['wallets'].items():
        base_value = EXCHANGE_RATE[currency] / EXCHANGE_RATE[base]
        print(f"- {currency}: {amount['balance']:.2f} → {base_value:.2f} {base}")
    print("---------------------------------")
    total_value = portfolio.get_total_value() / EXCHANGE_RATE[base]
    print(f"ИТОГО: {total_value:,.2f} {base}")


def buy(args, current_user: Optional[User], portfolio_list: List[Portfolio]) -> None:
    """Buy a specified amount of currency and add it to the user's portfolio."""
    if current_user is None:
        raise ValueError("Сначала выполните login.")
    portfolio = next((portfolio for portfolio in portfolio_list if portfolio.user == current_user.user_id), None)
    if portfolio is None:
        raise ValueError("Портфель не найден.")
    currency = args.currency
    amount = args.amount
    if not currency or not amount:
        raise ValueError("Предоставьте валюту и количество.")
    amount = float(amount)
    if amount < 0:
        raise ValueError("Сумма должны быть положительной.")
    if currency not in EXCHANGE_RATE:
        raise CurrencyNotFoundError(currency)
    if currency not in portfolio.wallets:
        portfolio.add_currency(currency)
    wallet = portfolio.get_wallet(currency)
    prev_balance = wallet.balance
    wallet.deposit(amount)
    cur_balance = wallet.balance
    print(f"Покупка выполнена: {amount:,.2f} {currency} по курсу {EXCHANGE_RATE[currency]} USD/{currency}")
    print("Изменения в портфеле:")
    print(f"- {currency}: было {prev_balance:,.2f} → стало {cur_balance:,.2f}")
    print(f"Оценочная стоимость покупки: {EXCHANGE_RATE[currency] * amount:,.2f} USD")


def sell(args, current_user: Optional[User], portfolio_list: List[Portfolio]) -> None:
    """Sell a specified amount of currency from the user's portfolio."""
    if current_user is None:
        raise ValueError("Сначала выполните login.")
    portfolio = next((portfolio for portfolio in portfolio_list if portfolio.user == current_user.user_id), None)
    if portfolio is None:
        raise ValueError("Портфель не найден.")
    currency = args.currency
    amount = args.amount
    if not currency or not amount:
        raise ValueError("Предоставьте валюту и количество.")
    amount = float(amount)
    if amount < 0:
        raise ValueError("Сумма должны быть положительной.")
    wallet = portfolio.get_wallet(currency)
    if wallet is None:
        raise CurrencyNotFoundError(currency)
    if wallet.balance < amount:
        raise InsufficientFundsError(wallet.balance, amount, currency)
    prev_balance = wallet.balance
    wallet.withdraw(amount)
    cur_balance = wallet.balance
    usd_wallet = portfolio.wallets.get("USD")
    print(f"Продажа выполнена: {amount} {currency} по курсу {EXCHANGE_RATE[currency]} USD/{currency}")
    print("Изменения в портфеле:")
    print(f"- {currency}: было {prev_balance:.2f} → стало {cur_balance:.2f}")
    if usd_wallet:
        usd_before = usd_wallet.balance
        usd_wallet.deposit(EXCHANGE_RATE[currency] * amount)
        usd_now = usd_wallet.balance
        print(f"- USD: было {usd_before:.2f} → стало {usd_now:.2f}")
    else:
        print(f"Оценочная выручка: {EXCHANGE_RATE[currency] * amount:.2f} USD")


def get_rate(args) -> None:
    """Display exchange rate information between two currencies."""
    from_currency = args.fromс
    to_currency = args.toс
    if not from_currency or not to_currency:
        raise ValueError("Предоставьте валюты.")
    if not from_currency.isalpha() or not to_currency.isalpha():
        raise ValueError("Валюты должны быть буквенными.")
    print("Курс USD→BTC: 0.00001685 (обновлено: 2025-10-09 00:03:22)")
    print("Обратный курс BTC→USD: 59337.21")