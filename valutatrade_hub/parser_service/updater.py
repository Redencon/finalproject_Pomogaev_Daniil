from datetime import datetime
from typing import Any, Dict, List

from ..core.exceptions import ApiRequestError
from ..logging_config import get_logger
from .api_clients import BaseApiClient
from .storage import RatesStorage


class RatesUpdater:
    """Main class for updating exchange rates from multiple API clients."""
    
    def __init__(self, api_clients: List[BaseApiClient], storage: RatesStorage):
        """Initialize the RatesUpdater with API clients and storage."""
        self.api_clients = api_clients
        self.storage = storage
        self.logger = get_logger(__name__)
        
    
    def run_update(self) -> Dict[str, Any]:
        """Run the complete rates update process."""
        
        merged_rates = {}
        successful_clients = []
        failed_clients = []
        
        for i, client in enumerate(self.api_clients):
            client_name = client.__class__.__name__
            try:
                rates = client.fetch_rates()
                merged_rates.update(rates)
                successful_clients.append(client_name)
            except ApiRequestError as e:
                self.logger.error(f"API request failed for {client_name}: {e}")
                failed_clients.append(client_name)
            except Exception as e:
                self.logger.error(
                    f"Unexpected error fetching rates from {client_name}: {e}"
                )
                failed_clients.append(client_name)
        
        if not successful_clients:
            error_msg = f"All API clients failed: {failed_clients}"
            self.logger.error(error_msg)
            raise Exception(error_msg)
        
        current_time = datetime.now().isoformat()
        sources = ", ".join(successful_clients)
        
        merged_rates.update({
            'source': sources,
            'last_refresh': current_time
        })
        
        if failed_clients:
            self.logger.warning(
                f"Failed to fetch from {len(failed_clients)} clients: {failed_clients}"
            )
        
        try:
            self.storage.save_rates(merged_rates)
        except Exception as e:
            self.logger.error(f"Failed to save rates to storage: {e}")
        
        return merged_rates
    
    def get_current_rates(self) -> Dict[str, Any]:
        """Get current rates from storage."""
        try:
            rates = self.storage.load_rates()
            return dict(rates)
            
        except Exception as e:
            self.logger.error(f"Failed to load rates from storage: {e}")
            return {"pairs": {}, "last_refresh": ""}