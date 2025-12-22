"""
Decorators for the valuta trade hub application.
"""

import functools
from datetime import datetime
from typing import Any, Callable

from valutatrade_hub.logging_config import get_logger


def log_action(
    action: str,
    verbose: bool = False,
    logger_name: str = "valutatrade_hub"
) -> Callable:
    """
    Decorator to log user actions with structured information.
    
    Args:
        action: Action type (BUY/SELL/REGISTER/LOGIN)
        verbose: If True, adds additional context like wallet state changes
        logger_name: Name of the logger to use
        
    Returns:
        Decorated function that logs the action
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            logger = get_logger(logger_name)
            start_time = datetime.now()
            
            # Extract user information from first argument (usually self or user object)
            user_identifier = None
            if args:
                first_arg = args[0]
                # Check if it's a user object with username or user_id
                if hasattr(first_arg, 'username'):
                    user_identifier = first_arg.username
                elif hasattr(first_arg, 'user_id'):
                    user_identifier = str(first_arg.user_id)
                elif isinstance(first_arg, (int, str)):
                    user_identifier = str(first_arg)
            
            # Extract action-specific parameters
            currency_code = kwargs.get('currency_code') or (
                args[1] if len(args) > 1 and isinstance(args[1], str) else None
            )
            amount = kwargs.get('amount') or (
                args[2] if len(args) > 2 and isinstance(args[2], (int, float)) else None
            )
            rate = kwargs.get('rate')
            base = kwargs.get('base')
            
            # Prepare context for verbose mode
            context_before: dict[str, Any] = {}
            context_after: dict[str, Any] = {}
            
            if verbose and args:
                # Capture state before action
                first_arg = args[0]
                if hasattr(first_arg, 'get_portfolio_info'):
                    context_before['portfolio'] = first_arg.get_portfolio_info()
                elif hasattr(first_arg, 'get_balance_info'):
                    context_before['wallet'] = first_arg.get_balance_info()
                elif hasattr(first_arg, 'get_user_info'):
                    context_before['user'] = first_arg.get_user_info()
            
            # Log the action start
            log_data: dict[str, Any] = {
                'action': action,
                'timestamp': start_time.isoformat(),
                'result': 'OK'
            }
            
            if user_identifier:
                if user_identifier.replace('_', '').replace('-', '').isalnum():
                    log_data['username'] = user_identifier
                else:
                    log_data['user_id'] = user_identifier
                    
            if currency_code:
                log_data['currency_code'] = currency_code
            if amount is not None:
                log_data['amount'] = amount
            if rate is not None:
                log_data['rate'] = rate
            if base:
                log_data['base'] = base
                
            if verbose and context_before:
                log_data['context'] = {'before': context_before}
            
            try:
                # Execute the function
                result = func(*args, **kwargs)
                
                # Capture state after action for verbose mode
                if verbose and args:
                    first_arg = args[0]
                    if hasattr(first_arg, 'get_portfolio_info'):
                        context_after['portfolio'] = first_arg.get_portfolio_info()
                    elif hasattr(first_arg, 'get_balance_info'):
                        context_after['wallet'] = first_arg.get_balance_info()
                    elif hasattr(first_arg, 'get_user_info'):
                        context_after['user'] = first_arg.get_user_info()
                    
                    if context_before and context_after:
                        # Calculate changes
                        changes = {}
                        for key in context_before:
                            if key in context_after:
                                before_val = context_before[key]
                                after_val = context_after[key]
                                if before_val != after_val:
                                    changes[key] = {
                                        'before': before_val, 'after': after_val
                                    }
                        
                        if changes:
                            context_dict = log_data.setdefault('context', {})
                            if isinstance(context_dict, dict):
                                context_dict['changes'] = changes
                            else:
                                log_data['context'] = {'changes': changes}
                
                # Log successful completion
                logger.info("Action completed successfully", extra=log_data)
                return result
                
            except Exception as e:
                # Log error with details
                log_data['result'] = 'ERROR'
                log_data['error_type'] = type(e).__name__
                log_data['error_message'] = str(e)
                
                logger.error("Action failed", extra=log_data, exc_info=True)
                # Re-raise the exception as required
                raise
                
        return wrapper
    return decorator


def log_buy(verbose: bool = False) -> Callable:
    """Shortcut decorator for BUY actions."""
    return log_action("BUY", verbose=verbose)


def log_sell(verbose: bool = False) -> Callable:
    """Shortcut decorator for SELL actions."""
    return log_action("SELL", verbose=verbose)


def log_register(verbose: bool = False) -> Callable:
    """Shortcut decorator for REGISTER actions."""
    return log_action("REGISTER", verbose=verbose)


def log_login(verbose: bool = False) -> Callable:
    """Shortcut decorator for LOGIN actions."""
    return log_action("LOGIN", verbose=verbose)