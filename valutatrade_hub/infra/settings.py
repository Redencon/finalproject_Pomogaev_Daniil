from typing import Self

default_settings = {
    'TTL': 3600,  # exchange rates time-to-live, sec
    'rates_path': 'data/rates.json'

}

class SettingsLoader:
    """
    Settings Singleton
    """
    instance = None

    def __new__(cls) -> Self:
        if cls.instance is None:
            cls.instance = super().__new__(cls)
        return cls.instance

    def __init__(self, ) -> None:
        self.settings = {}

    def get(self, key: str) -> str:
        return self.settings[key]

    def reload(self):
        pass