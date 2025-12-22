"""
Example usage of the logging decorator and configuration.
"""

from valutatrade_hub.logging_config import setup_logging, get_logger
from valutatrade_hub.decorators import log_buy, log_sell, log_register, log_login
from valutatrade_hub.core.models import User, Portfolio, Wallet, EXCHANGE_RATE
from valutatrade_hub.core.exceptions import InsufficientFundsError, CurrencyNotFoundError


# Initialize logging
setup_logging(debug=True)
logger = get_logger("example")


class ExampleTradingService:
    """Example service to demonstrate logging decorators."""
    
    def __init__(self):
        self.users = {}
        self.portfolios = {}
    
    @log_register(verbose=True)
    def register_user(self, username: str, password: str) -> User:
        """Register a new user with logging."""
        user_id = len(self.users) + 1
        user = User.new_user(user_id, username, password)
        self.users[user_id] = user
        
        # Create empty portfolio for the user
        self.portfolios[user_id] = Portfolio(user_id, {})
        
        return user
    
    @log_login(verbose=True)
    def login_user(self, username: str, password: str) -> User:
        """Login a user with logging."""
        for user in self.users.values():
            if user.username == username and user.verify_password(password):
                return user
        raise ValueError("Invalid username or password")
    
    @log_buy(verbose=True)
    def buy_currency(self, user: User, currency_code: str, amount: float, base_currency: str = 'USD') -> None:
        """Buy currency with detailed logging."""
        if currency_code not in EXCHANGE_RATE:
            raise CurrencyNotFoundError(currency_code)
        
        if base_currency not in EXCHANGE_RATE:
            raise CurrencyNotFoundError(base_currency)
        
        # Calculate the cost in base currency
        rate = EXCHANGE_RATE[currency_code] / EXCHANGE_RATE[base_currency]
        cost = amount * rate
        
        portfolio = self.portfolios[user.user_id]
        
        # Check if user has base currency wallet
        if base_currency not in portfolio.wallets:
            portfolio.add_currency(base_currency)
        
        base_wallet = portfolio.get_wallet(base_currency)
        
        # Check if user has sufficient funds
        if base_wallet.balance < cost:
            raise InsufficientFundsError(base_wallet.balance, cost, base_currency)
        
        # Create target currency wallet if it doesn't exist
        if currency_code not in portfolio.wallets:
            portfolio.add_currency(currency_code)
        
        target_wallet = portfolio.get_wallet(currency_code)
        
        # Perform the transaction
        base_wallet.withdraw(cost)
        target_wallet.deposit(amount)
    
    @log_sell(verbose=True)
    def sell_currency(self, user: User, currency_code: str, amount: float, base_currency: str = 'USD') -> None:
        """Sell currency with detailed logging."""
        if currency_code not in EXCHANGE_RATE:
            raise CurrencyNotFoundError(currency_code)
        
        if base_currency not in EXCHANGE_RATE:
            raise CurrencyNotFoundError(base_currency)
        
        portfolio = self.portfolios[user.user_id]
        
        # Check if user has the currency to sell
        if currency_code not in portfolio.wallets:
            raise InsufficientFundsError(0, amount, currency_code)
        
        source_wallet = portfolio.get_wallet(currency_code)
        
        # Check if user has sufficient currency to sell
        if source_wallet.balance < amount:
            raise InsufficientFundsError(source_wallet.balance, amount, currency_code)
        
        # Calculate the proceeds in base currency
        rate = EXCHANGE_RATE[currency_code] / EXCHANGE_RATE[base_currency]
        proceeds = amount * rate
        
        # Create base currency wallet if it doesn't exist
        if base_currency not in portfolio.wallets:
            portfolio.add_currency(base_currency)
        
        base_wallet = portfolio.get_wallet(base_currency)
        
        # Perform the transaction
        source_wallet.withdraw(amount)
        base_wallet.deposit(proceeds)


def main():
    """Demonstrate the logging functionality."""
    service = ExampleTradingService()
    
    try:
        # Register a user
        user = service.register_user("john_doe", "secure_password")
        print(f"User registered: {user.username}")
        
        # Login the user
        logged_user = service.login_user("john_doe", "secure_password")
        print(f"User logged in: {logged_user.username}")
        
        # Add some initial funds to USD wallet
        portfolio = service.portfolios[user.user_id]
        portfolio.add_currency('USD')
        usd_wallet = portfolio.get_wallet('USD')
        usd_wallet.deposit(1000.0)
        
        # Buy some EUR
        service.buy_currency(user, 'EUR', 100.0, 'USD')
        print("Bought 100 EUR")
        
        # Sell some EUR back to USD
        service.sell_currency(user, 'EUR', 50.0, 'USD')
        print("Sold 50 EUR")
        
        # Try to buy an unknown currency (will log error)
        try:
            service.buy_currency(user, 'XYZ', 100.0, 'USD')
        except CurrencyNotFoundError as e:
            print(f"Expected error: {e}")
        
        # Try to buy with insufficient funds (will log error)
        try:
            service.buy_currency(user, 'BTC', 1.0, 'USD')
        except InsufficientFundsError as e:
            print(f"Expected error: {e}")
            
    except Exception as e:
        logger.error(f"Unexpected error in main: {e}", exc_info=True)


if __name__ == "__main__":
    main()