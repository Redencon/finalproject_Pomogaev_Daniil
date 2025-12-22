import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

from ..logging_config import get_logger
from .config import ParserConfig, RatePair, RatesJson


class RatesStorage:
    """Storage class for saving and loading exchange rates data."""
    
    def __init__(self, rates_path: str | None = None):
        self.rates_path = rates_path or ParserConfig.RATES_PATH
        self.logger = get_logger(__name__)
        
        # Ensure data directory exists
        Path(os.path.dirname(self.rates_path)).mkdir(parents=True, exist_ok=True)
    
    def save_rates(self, rates_data: Dict[str, Any]) -> None:
        """Save rates data to JSON file."""
        try:
            self.logger.info(f"Saving rates data to {self.rates_path}")
            
            # Format data according to RatesJson structure
            formatted_data = self._format_rates_data(rates_data)
            
            with open(self.rates_path, 'w', encoding='utf-8') as f:
                json.dump(formatted_data, f, indent=2, ensure_ascii=False)
            
            self.logger.info(
                f"Successfully saved {len(formatted_data['pairs'])} rate pairs"
            )
            
        except Exception as e:
            self.logger.error(f"Failed to save rates data: {e}")
            raise
    
    def load_rates(self) -> RatesJson:
        """Load rates data from JSON file."""
        try:
            if not os.path.exists(self.rates_path):
                self.logger.warning(
                    f"Rates file {self.rates_path} does not exist, returning empty data"
                )
                return {"pairs": {}, "last_refresh": ""}
            
            with open(self.rates_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self.logger.info(
                f"Loaded {len(data.get('pairs', {}))} rate pairs from {self.rates_path}"
            )
            return data
            
        except Exception as e:
            self.logger.error(f"Failed to load rates data: {e}")
            raise
    
    def _format_rates_data(self, rates_data: Dict[str, Any]) -> RatesJson:
        """Format raw rates data into the expected RatesJson structure."""
        current_time = datetime.now().isoformat()
        
        pairs = {}
        for pair_key, rate_value in rates_data.items():
            if pair_key in ['source', 'last_refresh']:
                continue
            
            pairs[pair_key] = RatePair(
                rate=float(rate_value),
                updated_at=current_time,
                source=rates_data.get('source', 'unknown')
            )
        
        return RatesJson(
            pairs=pairs,
            last_refresh=current_time
        )