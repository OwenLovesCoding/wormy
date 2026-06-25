import os
import json
import httpx
import orjson
from pathlib import Path
from typing import Optional

CONFIG_DIR = Path.home() / ".wormy"
CONFIG_FILE = CONFIG_DIR / "config.json"

def load_token():
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, "r") as f:
            data = json.load(f)
            return data.get("token")
    return None

API_BASE = os.getenv("WORMY_API_URL", "https://api.wormy.dev")

class WormyAPI:
    def __init__(self, token: str):
        self.token = token
        self.client = httpx.Client(timeout=30.0)

    def _request(self, method, path, **kwargs):
        url = f"{API_BASE}{path}"
        headers = kwargs.pop("headers", {})
        headers["Authorization"] = f"Bearer {self.token}"
        if "json" in kwargs:
            headers["Content-Type"] = "application/json"
        # If files, httpx will handle multipart
        resp = self.client.request(method, url, headers=headers, **kwargs)
        resp.raise_for_status()
        return resp.json()

    # --- Auth ---
    def login(self, email, password):
        # Not used here; handled in login command
        pass

    # --- Project & Version ---
    def push_version(self, project_id, version_tag, vmo, waveform_png, spectrogram_png):
        files = {
            "vmo": ("vmo.json", orjson.dumps(vmo), "application/json"),
            "waveform": ("waveform.png", waveform_png, "image/png"),
            "spectrogram": ("spectrogram.png", spectrogram_png, "image/png"),
        }
        return self._request("POST", f"/api/projects/{project_id}/versions", files=files)

    def get_project_versions(self, project_id, since=None):
        params = {}
        if since:
            params["since"] = since
        return self._request("GET", f"/api/projects/{project_id}/versions", params=params)

    def clone_project(self, project_id):
        return self.get_project_versions(project_id)

    # --- Groups ---
    def create_group(self, name):
        return self._request("POST", "/api/groups", json={"name": name})

    def list_groups(self):
        return self._request("GET", "/api/groups")

    def add_member(self, group_id, username):
        return self._request("POST", f"/api/groups/{group_id}/members", json={"username": username})

    def remove_member(self, group_id, username):
        return self._request("DELETE", f"/api/groups/{group_id}/members/{username}")

    def send_group_message(self, group_id, text):
        return self._request("POST", f"/api/groups/{group_id}/messages", json={"text": text})

    def get_group_messages(self, group_id):
        return self._request("GET", f"/api/groups/{group_id}/messages")

def get_api_client():
    token = load_token()
    if not token:
        return None
    return WormyAPI(token)