import os
from typing import Any
import yaml


def _load_config() -> dict:
    config_file_path = os.getenv('THUNDER_SERVICE_CONFIG_DATA')
    # if len(config_file_path) == 0:
    if config_file_path is None:
        return {}
    data = {}
    with open(config_file_path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)
    return data

_config_data = _load_config()

def get_config(key: str, default: Any = None) -> Any:
    return _config_data.get(key, default)


if __name__ == '__main__':
    a = get_config('REDIS_PORTf', 44)
    c = 1
