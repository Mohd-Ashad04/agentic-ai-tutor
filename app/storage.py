
"""Pluggable storage backends. Default: in-memory. Replace with SQLite/Redis as needed."""
from typing import Dict

class InMemoryStore:
    def __init__(self):
        self._sessions: Dict[str, dict] = {}

    def save_session(self, session_id: str, data: dict):
        self._sessions[session_id] = data

    def get_session(self, session_id: str):
        return self._sessions.get(session_id)

    def list_sessions(self):
        return list(self._sessions.values())
