"""wormy plugin – manage plugin registry."""

import click
from rich.console import Console
from rich.table import Table

from ..core.plugins import register_plugin, unregister_plugin, get_plugins

console = Console()

@click.group()
def plugin():
    """Manage plugin registry for DAW template export."""
    pass

@plugin.command()
@click.option("--daw", required=True, help="DAW name (reaper, ableton, etc.)")
@click.option("--name", required=True, help="Plugin name (e.g., ReaEQ, Pro-Q3)")
@click.option("--type", "effect_type", required=True, help="Effect type: eq, compressor, limiter, etc.")
@click.option("--free", is_flag=True, default=True, help="Is the plugin free?")
def add(daw, name, effect_type, free):
    """Register a plugin for a DAW."""
    if register_plugin(daw, name, effect_type, free):
        console.print(f"[green]✅ Registered {name} for {daw}[/]")
    else:
        console.print(f"[yellow]⚠️ {name} already registered for {daw}[/]")

@plugin.command()
@click.option("--daw", required=True, help="DAW name")
@click.option("--name", required=True, help="Plugin name to remove")
def remove(daw, name):
    """Unregister a plugin."""
    if unregister_plugin(daw, name):
        console.print(f"[green]✅ Removed {name} from {daw}[/]")
    else:
        console.print(f"[yellow]⚠️ {name} not found for {daw}[/]")

@plugin.command()
@click.option("--daw", help="Filter by DAW")
def list(daw):
    """List registered plugins."""
    plugins = get_plugins(daw)
    if not plugins:
        console.print("[yellow]No plugins registered.[/]")
        return
    table = Table(title="Registered Plugins")
    table.add_column("DAW", style="cyan")
    table.add_column("Name", style="green")
    table.add_column("Type", style="yellow")
    table.add_column("Free", style="magenta")
    for daw_name, plist in plugins.items():
        for p in plist:
            table.add_row(daw_name, p["name"], p["effect_type"], "✅" if p["free"] else "❌")
    console.print(table)

# Register plugin group in cli.py