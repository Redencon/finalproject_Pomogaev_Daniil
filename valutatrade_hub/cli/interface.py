import argparse
import json
from datetime import datetime

from ..core.exceptions import CurrencyNotFoundError, InsufficientFundsError
from ..core.models import Portfolio, User, Wallet
from ..core.usecases import (
    buy,
    get_rate,
    login,
    register,
    sell,
    show_portfolio,
    show_rates,
    update_rates,
)

# def get_command():
#     a = input("Введите команду: ")
#     return a

def save_all(user_list: list[User], portfolio_list: list[Portfolio]):
    dict_list = [user.get_user_info() for user in user_list]
    with open("data/users.json", "w") as f:
        json.dump(dict_list, f)
    dict_list = [portfolio.get_portfolio_info() for portfolio in portfolio_list]
    with open("data/portfolios.json", "w") as f:
        json.dump(portfolio_list, f)

def load_all() -> tuple[list[User], list[Portfolio]]:
    user_list = []
    try:
        with open("data/users.json", "r") as f:
            dict_list = json.load(f)
            for d in dict_list:
                try:
                    # Check if required fields are present
                    if not all(key in d for key in [
                        'user_id', 'username', 'hashed_password', 'salt'
                    ]):
                        continue
                    
                    # Convert registration_date from string to datetime if present
                    user_data = d.copy()
                    if 'registration_date' in user_data:
                        try:
                            user_data['registration_date'] = datetime.fromisoformat(
                                user_data['registration_date']
                            )
                        except (ValueError, TypeError):
                            # If date is invalid, use current date
                            user_data['registration_date'] = datetime.now()
                    else:
                        # If date is missing, use current date
                        user_data['registration_date'] = datetime.now()
                    
                    user_list.append(User(**user_data))
                except (KeyError, TypeError, ValueError):
                    # Skip invalid user data
                    continue
    except (FileNotFoundError, json.JSONDecodeError):
        # If file doesn't exist or is corrupted, start with empty list
        user_list = []
    
    portfolio_list = []
    try:
        with open("data/portfolios.json", "r") as f:
            dict_list = json.load(f)
            for d in dict_list:
                try:
                    if 'wallets' not in d or 'user_id' not in d:
                        continue
                    wallets = {}
                    for k, v in d['wallets'].items():
                        try:
                            if 'balance' in v:
                                wallets[k] = Wallet(k, v['balance'])
                        except (KeyError, TypeError, ValueError):
                            # Skip invalid wallet data
                            continue
                    portfolio_list.append(Portfolio(d['user_id'], wallets))
                except (KeyError, TypeError, ValueError):
                    # Skip invalid portfolio data
                    continue
    except (FileNotFoundError, json.JSONDecodeError):
        # If file doesn't exist or is corrupted, start with empty list
        portfolio_list = []
    
    return user_list, portfolio_list

def one_loop(
        user_list: list[User],
        portfolio_list: list[Portfolio],
        current_user: User|None, parser: argparse.ArgumentParser
):
    user_input = input("> ")
    try:
        args = parser.parse_args(user_input.split())
    except SystemExit:
        return user_list, portfolio_list, current_user
    command = args.command
    match command:
        case "exit":
            return
        case "help":
            parser.print_help()
        case "register":
            user_list, portfolio_list = register(args, user_list, portfolio_list)
        case "login":
            current_user = login(args, user_list)
        case "show-portfolio":
            show_portfolio(args, current_user, portfolio_list)
        case "buy":
            buy(args, current_user, portfolio_list)
        case "sell":
            sell(args, current_user, portfolio_list)
        case "get-rate":
            get_rate(args)
        case "update-rates":
            update_rates(args)
        case "show-rates":
            show_rates(args)
        case _:
            print("Unknown command. Use help to see the list of commands.")
    save_all(user_list, portfolio_list)
    return user_list, portfolio_list, current_user



def run():
    parser = argparse.ArgumentParser(
        prog='Valuta Trade Hub',
        description='Hub for trading currencies'
    )

    parser.add_argument('command', help='Command to execute')
    parser.add_argument('-u', '--username', required=False)
    parser.add_argument('-p', '--password', required=False)
    parser.add_argument('-b', '--base', required=False)
    parser.add_argument('-c', '--currency', required=False)
    parser.add_argument('-a', '--amount', required=False)
    parser.add_argument('--fromс', required=False)
    parser.add_argument('--toс', required=False)
    parser.add_argument(
        '--source', required=False,
        help='Source for update-rates: coingecko or exchangerate'
    )
    parser.add_argument(
        '--top', type=int, required=False,
        help='Show top N most expensive cryptocurrencies'
    )
    user_list, portfolio_list = load_all()
    current_user = None
    while True:
        try:
            ret = one_loop(
                user_list, portfolio_list, current_user, parser
            )
            if ret is None:
                break
            user_list, portfolio_list, current_user = ret
        except ValueError as e:
            print(str(e))
        except CurrencyNotFoundError as e:
            print(str(e))
        except InsufficientFundsError as e:
            print(str(e))
