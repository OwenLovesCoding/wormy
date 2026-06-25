"""wormy chain – edit the processing chain of a version."""

import click
import json as jsonlib
from rich.console import Console
from rich.table import Table

from ..core.db import get_db, get_version_vmo
from ..core.chain_utils import add_effect_to_chain, remove_effect_from_chain, list_chain

console = Console()

@click.group()
def chain():
    """Edit the processing chain of a version."""
    pass

@chain.command()
@click.argument("effect_type")
@click.option("--version", "-v", help="Version tag (default: latest)")
@click.option("--project", "-p", help="Project ID")
@click.option("--param", multiple=True, help="Parameter in key=value format (can be repeated)")
def add(effect_type, version, project, param):
    """Add an effect to the chain. Parameters: --param key=value --param key2=value2"""
    db = get_db()
    if not version:
        cur = db.execute(
            "SELECT version_tag FROM versions WHERE project_id = ? ORDER BY id DESC LIMIT 1",
            (project or "local",)
        )
        row = cur.fetchone()
        if row:
            version = row[0]
        else:
            console.print("[red]No version found. Parse a file first or specify --version.[/]")
            db.close()
            return

    # Build params dict from --param key=value
    params = {}
    for p in param:
        if '=' not in p:
            console.print(f"[red]Invalid parameter: {p}. Use key=value.[/]")
            db.close()
            return
        key, val = p.split('=', 1)
        # auto-convert numbers
        try:
            val = int(val)
        except ValueError:
            try:
                val = float(val)
            except ValueError:
                if val.lower() in ('true', 'false'):
                    val = val.lower() == 'true'
        params[key] = val

    vmo = get_version_vmo(db, version, project)
    if not vmo:
        console.print(f"[red]Version {version} not found.[/]")
        db.close()
        return

    effect_dict = {"effect": effect_type}
    effect_dict.update(params)

    vmo = add_effect_to_chain(vmo, effect_dict)
    # Update the version in DB
    db.execute(
        "UPDATE versions SET vmo_json = ? WHERE project_id = ? AND version_tag = ?",
        (jsonlib.dumps(vmo), project or "local", version)
    )
    db.commit()
    db.close()
    console.print(f"[green]✅ Added {effect_type} to chain of {version}[/]")

@chain.command()
@click.argument("order", type=int)
@click.option("--version", "-v", help="Version tag (default: latest)")
@click.option("--project", "-p", help="Project ID")
def remove(order, version, project):
    """Remove an effect from the chain by order number."""
    db = get_db()
    if not version:
        cur = db.execute(
            "SELECT version_tag FROM versions WHERE project_id = ? ORDER BY id DESC LIMIT 1",
            (project or "local",)
        )
        row = cur.fetchone()
        if row:
            version = row[0]
        else:
            console.print("[red]No version found.[/]")
            db.close()
            return

    vmo = get_version_vmo(db, version, project)
    if not vmo:
        console.print(f"[red]Version {version} not found.[/]")
        db.close()
        return

    vmo = remove_effect_from_chain(vmo, order)
    db.execute(
        "UPDATE versions SET vmo_json = ? WHERE project_id = ? AND version_tag = ?",
        (jsonlib.dumps(vmo), project or "local", version)
    )
    db.commit()
    db.close()
    console.print(f"[green]✅ Removed effect {order} from chain of {version}[/]")

@chain.command()
@click.option("--version", "-v", help="Version tag (default: latest)")
@click.option("--project", "-p", help="Project ID")
def list(version, project):
    """List the processing chain of a version."""
    db = get_db()
    if not version:
        cur = db.execute(
            "SELECT version_tag FROM versions WHERE project_id = ? ORDER BY id DESC LIMIT 1",
            (project or "local",)
        )
        row = cur.fetchone()
        if row:
            version = row[0]
        else:
            console.print("[red]No version found.[/]")
            db.close()
            return

    vmo = get_version_vmo(db, version, project)
    if not vmo:
        console.print(f"[red]Version {version} not found.[/]")
        db.close()
        return

    chain = list_chain(vmo)
    if not chain:
        console.print("[yellow]Chain is empty.[/]")
        db.close()
        return

    table = Table(title=f"Chain for {version}")
    table.add_column("Order", style="cyan")
    table.add_column("Effect", style="green")
    table.add_column("Parameters", style="yellow")
    for e in chain:
        params = {k: v for k, v in e.items() if k not in ["order", "effect"]}
        table.add_row(str(e["order"]), e["effect"], str(params))
    console.print(table)
    db.close()