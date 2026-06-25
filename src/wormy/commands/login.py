"""wormy login – authenticate with the backend and store token."""

import click
import os
import json
import httpx
from pathlib import Path
from rich.console import Console
from rich.prompt import Prompt
from rich.panel import Panel

console = Console()
CONFIG_DIR = Path.home() / ".wormy"
CONFIG_FILE = CONFIG_DIR / "config.json"

def save_token(token, user_data=None):
    CONFIG_DIR.mkdir(exist_ok=True)
    data = {"token": token}
    if user_data:
        data["user"] = user_data
    with open(CONFIG_FILE, "w") as f:
        json.dump(data, f, indent=2)

def load_token():
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, "r") as f:
            data = json.load(f)
            return data.get("token")
    return None

def load_user():
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, "r") as f:
            data = json.load(f)
            return data.get("user")
    return None

@click.command()
@click.option("--email", "-e", help="Email address")
@click.option("--password", "-p", help="Password (not recommended for security)")
@click.option("--server", "-s", default="https://api.wormy.dev", help="API server URL")
def login(email, password, server):
    """Log in to the Wormy cloud service."""
    console.print(Panel.fit(
        "[bold cyan]Wormy Login[/]",
        border_style="blue"
    ))
    
    # Get credentials if not provided
    if not email:
        email = Prompt.ask("[bold cyan]Email[/]")
    if not password:
        password = Prompt.ask("[bold cyan]Password[/]", password=True)
    
    # Simulated login (replace with actual backend call)
    console.print("[yellow]⚠️  Using simulated login. Replace with actual backend call.[/]")
    
    try:
        # Uncomment when backend is ready:
        # response = httpx.post(
        #     f"{server}/auth/login",
        #     json={"email": email, "password": password},
        #     timeout=10.0
        # )
        # response.raise_for_status()
        # data = response.json()
        # token = data.get("token")
        # user = data.get("user", {})
        
        # Simulated token
        import time
        import hashlib
        token = hashlib.sha256(f"{email}:{time.time()}".encode()).hexdigest()
        user = {
            "email": email,
            "name": email.split("@")[0],
            "id": "user_123"
        }
        
        save_token(token, user)
        console.print(f"[green]✅ Logged in as [bold]{user['name']}[/bold][/]")
        console.print(f"[dim]Token: {token[:16]}...[/dim]")
        
        # Save server URL
        with open(CONFIG_DIR / "server.txt", "w") as f:
            f.write(server)
            
    except Exception as e:
        console.print(f"[red]❌ Login failed: {e}[/]")
        raise click.Abort()