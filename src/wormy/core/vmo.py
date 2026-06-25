import time
import os
from pathlib import Path

def build_vmo(filepath, sha256, info, analysis, project_id="local",
              version_tag=None, message="", author=None, parent=None, branch="main"):
    if author is None:
        # Try git config, then OS user
        try:
            import subprocess
            name = subprocess.check_output(["git", "config", "user.name"]).decode().strip()
            email = subprocess.check_output(["git", "config", "user.email"]).decode().strip()
            author = f"{name} <{email}>"
        except:
            author = os.getenv("USER", "unknown")
    return {
        "avp_version": "1.0",
        "project_id": project_id,
        "version_tag": version_tag or "v0",
        "message": message,
        "author": author,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "sha256": sha256,
        "file_size": info["size"],
        "duration_ms": int(info["duration"] * 1000),
        "audio": {
            "sample_rate": info["sample_rate"],
            "bit_depth": info["bit_depth"],
            "channels": info["channels"],
            "format": info["format"],
        },
        "analysis": analysis,
        "chain": [],
        "assets": {
            "waveform_png": "",
            "spectrogram_png": "",
        },
        "parent_version": parent or "",
        "branch": branch,
        "template_exports": [],
        "processing_backend": "pedalboard",
        "plugin_fallbacks": [],
    }