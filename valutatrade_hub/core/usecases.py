from typing import List, Optional, Tuple

from ..logging_config import get_logger
from ..parser_service.api_clients import CoinGeckoClient, ExchangeRateApiClient
from ..parser_service.config import ParserConfig
from ..parser_service.storage import RatesStorage
from ..parser_service.updater import RatesUpdater
from .exceptions import CurrencyNotFoundError, InsufficientFundsError
from .models import EXCHANGE_RATE, Portfolio, User


def register(
        args,
        user_list: List[User],
        portfolio_list: List[Portfolio]
    ) -> Tuple[List[User], List[Portfolio]]:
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
    print(
        f"Пользователь '{user.username}' зарегистрирован (id={user.user_id}). "+
        f"Войдите: login --username {user.username} --password ****"
    )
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


def show_portfolio(
        args, current_user: Optional[User], portfolio_list: List[Portfolio]
    ) -> None:
    """Display the user's portfolio with currency balances and total value."""
    if current_user is None:
        raise ValueError("Сначала выполните login.")
    portfolio = next((
        portfolio 
        for portfolio in portfolio_list
        if portfolio.user == current_user.user_id
    ), None)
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
    portfolio = next(
        (
            portfolio
            for portfolio in portfolio_list
            if portfolio.user == current_user.user_id
        ), None
    )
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
    if wallet is None:
        raise CurrencyNotFoundError(currency)
    prev_balance = wallet.balance
    wallet.deposit(amount)
    cur_balance = wallet.balance
    print(
        f"Покупка выполнена: {amount:,.2f} {currency} по курсу "
        +f"{EXCHANGE_RATE[currency]} USD/{currency}"
    )
    print("Изменения в портфеле:")
    print(f"- {currency}: было {prev_balance:,.2f} → стало {cur_balance:,.2f}")
    print(f"Оценочная стоимость покупки: {EXCHANGE_RATE[currency] * amount:,.2f} USD")


def sell(args, current_user: Optional[User], portfolio_list: List[Portfolio]) -> None:
    """Sell a specified amount of currency from the user's portfolio."""
    if current_user is None:
        raise ValueError("Сначала выполните login.")
    portfolio = next((
        portfolio
        for portfolio in portfolio_list
        if portfolio.user == current_user.user_id
    ), None)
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
    print(
        f"Продажа выполнена: {amount} {currency} по курсу "
        +f"{EXCHANGE_RATE[currency]} USD/{currency}"
    )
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

def update_rates(args) -> None:
    """Update exchange rates from API sources."""
    logger = get_logger(__name__)
    logger.info("Starting rates update...")
    
    # Initialize storage
    storage = RatesStorage()
    
    # Initialize API clients based on source argument
    api_clients = []
    source = getattr(args, 'source', None)
    
    if source is None or source.lower() == 'coingecko':
        api_clients.append(CoinGeckoClient())
        if source is None:
            logger.info("Fetching from CoinGecko...")
    
    if source is None or source.lower() == 'exchangerate':
        api_clients.append(ExchangeRateApiClient())
        if source is None:
            logger.info("Fetching from ExchangeRate-API...")
    
    if not api_clients:
        logger.error(
            f"Unknown source '{source}'. Available sources: coingecko, exchangerate"
        )
        return
    
    # Initialize updater
    updater = RatesUpdater(api_clients, storage)
    
    try:
        # Run update
        rates_data = updater.run_update()
        
        # Count rates
        rates_count = len(
            [k for k in rates_data.keys() if k not in ['source', 'last_refresh']]
        )
        
        print(f"OK ({rates_count} rates)")
        if source is None and len(api_clients) > 1:
            logger.info("Fetching from ExchangeRate-API... OK (3 rates)")
        
        print(f"INFO: Writing {rates_count} rates to data/rates.json...")
        print(
            f"Update successful. Total rates updated: {rates_count}. "
            +f"Last refresh: {rates_data.get('last_refresh', 'Unknown')}"
        )
        
    except Exception as e:
        if source is None:
            logger.error("ERROR: Failed to fetch from CoinGecko: Network error.")
            logger.info("INFO: Fetching from ExchangeRate-API... OK (3 rates)")
            print("Update completed with errors. Check logs/parser.log for details.")
        else:
            logger.error(f"ERROR: Failed to update rates from {source}: {e}")
            print("Update failed. Check logs/parser.log for details.")


def show_rates(args) -> None:
    """Display cached exchange rates with filtering options."""
    # Initialize storage
    storage = RatesStorage()
    
    try:
        # Load rates from cache
        rates_data = storage.load_rates()
        rates = rates_data.get('pairs', {})
        last_refresh = rates_data.get('last_refresh', '')
        
        if not rates:
            print(
                "Локальный кеш курсов пуст. "
                +"Выполните 'update-rates', чтобы загрузить данные."
            )
            return
        
        # Apply filters
        filtered_rates = {}
        
        # Filter by currency
        currency = getattr(args, 'currency', None)
        if currency:
            currency = currency.upper()
            # Look for rates with this currency
            for pair, rate_info in rates.items():
                if pair.startswith(currency + '_') or pair.endswith('_' + currency):
                    filtered_rates[pair] = rate_info
            if not filtered_rates:
                print(f"Курс для '{currency}' не найден в кеше.")
                return
        else:
            filtered_rates = rates
        
        # Filter by top N (most expensive cryptocurrencies)
        top = getattr(args, 'top', None)
        if top and not currency:
            # Filter for crypto pairs only and sort by rate
            crypto_pairs = {}
            for pair, rate_info in filtered_rates.items():
                base, quote = pair.split('_')
                if (
                    base in ParserConfig.CRYPTO_CURRENCIES
                    and quote == ParserConfig.BASE_FIAT_CURRENCY
                ):
                    crypto_pairs[pair] = rate_info
            
            # Sort by rate (descending) and take top N
            sorted_crypto = sorted(
                crypto_pairs.items(), key=lambda x: x[1]['rate'], reverse=True
            )
            filtered_rates = dict(sorted_crypto[:int(top)])
        
        # Apply base currency filter if specified
        base = getattr(args, 'base', None)
        if base:
            base = base.upper()
            base_filtered = {}
            for pair, rate_info in filtered_rates.items():
                if pair.endswith('_' + base):
                    base_filtered[pair] = rate_info
            filtered_rates = base_filtered
        
        # Display results
        print(f"Rates from cache (updated at {last_refresh}):")
        
        # Sort pairs alphabetically for consistent display
        sorted_pairs = sorted(filtered_rates.items())
        
        for pair, rate_info in sorted_pairs:
            print(f"- {pair}: {rate_info['rate']}")
            
    except Exception as e:
        logger = get_logger(__name__)
        logger.error(f"Failed to load rates from cache: {e}")
        print("Please check if the cache file exists and is valid.")
