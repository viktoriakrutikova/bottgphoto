import json
import os

import config

HISTORY_LIMIT = 5


def _load_all():
    if not os.path.exists(config.SETTINGS_FILE):
        return {}
    try:
        with open(config.SETTINGS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}


def _save_all(data):
    with open(config.SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def add_query(user_id, query):
    data = _load_all()
    user = data.get(str(user_id), {})
    history = user.get("history", [])
    if query in history:
        history.remove(query)
    history.insert(0, query)
    user["history"] = history[:HISTORY_LIMIT]
    data[str(user_id)] = user
    _save_all(data)


def get_history(user_id):
    return _load_all().get(str(user_id), {}).get("history", [])