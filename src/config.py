import json
from pathlib import Path

def load_config(config_path="config.json", local_config_path="config.local.json"):
    """Loads the config, adding in the entries from the local config when there is one"""
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))

    if Path(local_config_path).exists():
        config = merge_config(config, json.loads(Path(local_config_path).read_text(encoding="utf-8")))

    return config

def merge_config(config, local_config):
    if isinstance(config, dict) and isinstance(local_config, dict):
        merged = dict(config)
        for key, value in local_config.items():
            merged[key] = merge_config(config[key], value) if key in config else value
        return merged

    if isinstance(config, list) and isinstance(local_config, list):
        return config + local_config

    return local_config
