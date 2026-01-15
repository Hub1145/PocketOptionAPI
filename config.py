import json

class Config:
    """Loads and manages the configuration from config.json."""
    def __init__(self, filepath='config.json'):
        try:
            with open(filepath, 'r') as f:
                self._config = json.load(f)
        except FileNotFoundError:
            raise Exception(f"Configuration file not found at {filepath}. Please create it.")
        except json.JSONDecodeError:
            raise Exception(f"Error decoding JSON from {filepath}. Please check its format.")

    @property
    def telegram_api_id(self):
        return self._config.get('telegram', {}).get('api_id')

    @property
    def telegram_api_hash(self):
        return self._config.get('telegram', {}).get('api_hash')

    @property
    def telegram_channel_id(self):
        # The channel ID can be an integer or a string (username)
        return self._config.get('telegram', {}).get('channel_id')

    @property
    def pocket_option_ssid(self):
        return self._config.get('pocket_option', {}).get('ssid')

    @property
    def pocket_option_is_demo(self):
        return self._config.get('pocket_option', {}).get('is_demo', True)

    @property
    def trade_amount(self):
        return self._config.get('trading', {}).get('trade_amount', 1)
