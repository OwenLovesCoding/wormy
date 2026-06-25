"""Plugin registry for DAW template export."""

import json
from pathlib import Path

PLUGIN_DB = Path.home() / ".wormy" / "plugins.json"

def load_plugins():
    PLUGIN_DB.parent.mkdir(parents=True, exist_ok=True)
    if PLUGIN_DB.exists():
        with open(PLUGIN_DB, "r") as f:
            return json.load(f)
    return {}

def save_plugins(plugins):
    with open(PLUGIN_DB, "w") as f:
        json.dump(plugins, f, indent=2)

def register_plugin(daw, name, effect_type, free=True):
    plugins = load_plugins()
    if daw not in plugins:
        plugins[daw] = []
    # Avoid duplicates
    for p in plugins[daw]:
        if p["name"] == name:
            return False
    plugins[daw].append({
        "name": name,
        "effect_type": effect_type,
        "free": free
    })
    save_plugins(plugins)
    return True

def unregister_plugin(daw, name):
    plugins = load_plugins()
    if daw in plugins:
        plugins[daw] = [p for p in plugins[daw] if p["name"] != name]
        save_plugins(plugins)
        return True
    return False

def get_plugins(daw=None):
    plugins = load_plugins()
    if daw:
        return plugins.get(daw, [])
    return plugins

def get_plugin_for_effect(daw, effect_type):
    """Find a registered plugin for a given effect type."""
    plugins = get_plugins(daw)
    for p in plugins:
        if p["effect_type"] == effect_type:
            return p
    return None