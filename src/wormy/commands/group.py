"""wormy group – manage collaboration groups (internet)."""

import click
from rich.console import Console
from rich.table import Table

from ..core.api import get_api_client

console = Console()

@click.group()
def group():
    """Manage collaboration groups."""
    pass

@group.command()
@click.argument("name")
def create(name):
    """Create a new group."""
    client = get_api_client()
    if not client:
        console.print("[red]Not logged in.[/]")
        return
    try:
        resp = client.create_group(name)
        console.print(f"[green]✅ Group '{name}' created with ID {resp['id']}[/]")
    except Exception as e:
        console.print(f"[red]Failed: {e}[/]")

@group.command()
def list():
    """List all groups you are a member of."""
    client = get_api_client()
    if not client:
        console.print("[red]Not logged in.[/]")
        return
    try:
        groups = client.list_groups()
        table = Table(title="Your Groups")
        table.add_column("ID", style="cyan")
        table.add_column("Name", style="green")
        table.add_column("Members", style="yellow")
        for g in groups:
            table.add_row(g["id"], g["name"], str(len(g.get("members", []))))
        console.print(table)
    except Exception as e:
        console.print(f"[red]Failed: {e}[/]")

@group.command()
@click.argument("group_id")
@click.argument("username")
def add(group_id, username):
    """Add a member to a group."""
    client = get_api_client()
    if not client:
        console.print("[red]Not logged in.[/]")
        return
    try:
        client.add_member(group_id, username)
        console.print(f"[green]✅ {username} added to group {group_id}[/]")
    except Exception as e:
        console.print(f"[red]Failed: {e}[/]")

@group.command()
@click.argument("group_id")
@click.argument("username")
def remove(group_id, username):
    """Remove a member from a group."""
    client = get_api_client()
    if not client:
        console.print("[red]Not logged in.[/]")
        return
    try:
        client.remove_member(group_id, username)
        console.print(f"[green]✅ {username} removed from group {group_id}[/]")
    except Exception as e:
        console.print(f"[red]Failed: {e}[/]")

@group.command()
@click.argument("group_id")
@click.argument("text")
def message(group_id, text):
    """Send a message/ping to a group."""
    client = get_api_client()
    if not client:
        console.print("[red]Not logged in.[/]")
        return
    try:
        client.send_group_message(group_id, text)
        console.print(f"[green]✅ Message sent to {group_id}[/]")
    except Exception as e:
        console.print(f"[red]Failed: {e}[/]")

@group.command()
@click.argument("group_id")
def messages(group_id):
    """Get messages from a group."""
    client = get_api_client()
    if not client:
        console.print("[red]Not logged in.[/]")
        return
    try:
        msgs = client.get_group_messages(group_id)
        table = Table(title=f"Messages in {group_id}")
        table.add_column("Time", style="cyan")
        table.add_column("From", style="green")
        table.add_column("Message", style="white")
        for m in msgs:
            table.add_row(m["time"], m["author"], m["text"])
        console.print(table)
    except Exception as e:
        console.print(f"[red]Failed: {e}[/]")