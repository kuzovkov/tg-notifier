import json
import os
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

def load_tasks(filepath: str) -> List[Dict[str, Any]]:
    if not os.path.exists(filepath):
        logger.warning(f"Tasks file '{filepath}' not found. Returning empty list.")
        return []
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error reading tasks file '{filepath}': {e}")
        return []

def load_state(filepath: str) -> Dict[str, Any]:
    if not os.path.exists(filepath) or os.path.isdir(filepath):
        return {}
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error reading state file '{filepath}': {e}")
        return {}

def save_state(filepath: str, state: Dict[str, Any]) -> bool:
    """Persist ``state`` atomically; return True only if it was written.

    Writes go to a temp file followed by ``os.replace`` so a crash or a
    concurrent read never sees a truncated/partial state.json.
    """
    if os.path.isdir(filepath):
        logger.error(f"Cannot save state: '{filepath}' is a directory.")
        return False
    tmp_filepath = f"{filepath}.tmp"
    try:
        with open(tmp_filepath, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2, ensure_ascii=False)
        os.replace(tmp_filepath, filepath)
        return True
    except Exception as e:
        logger.error(f"Error saving state to '{filepath}': {e}")
        return False

