import json

from config import *

def write_json(path, value):
    path.write_text(json.dumps(value))
    return path

def test_load_config_without_local_config_returns_config(tmp_path):
    config_path = write_json(tmp_path / "config.json", {"paths_to_ignore": ["build"]})

    assert load_config(config_path, tmp_path / "missing.json") == {"paths_to_ignore": ["build"]}

def test_load_config_adds_local_config_entries(tmp_path):
    config_path = write_json(tmp_path / "config.json", {
        "paths_to_ignore": ["build"],
        "paths_to_ignore_by_repository": {"one": ["a"]},
        "file_extensions_to_languages": {"py": "Python", "h": "C"},
    })
    local_config_path = write_json(tmp_path / "config.local.json", {
        "paths_to_ignore": ["dist"],
        "paths_to_ignore_by_repository": {"one": ["b"], "two": ["c"]},
        "file_extensions_to_languages": {"h": "C++"},
    })

    assert load_config(config_path, local_config_path) == {
        "paths_to_ignore": ["build", "dist"],
        "paths_to_ignore_by_repository": {"one": ["a", "b"], "two": ["c"]},
        "file_extensions_to_languages": {"py": "Python", "h": "C++"},
    }
