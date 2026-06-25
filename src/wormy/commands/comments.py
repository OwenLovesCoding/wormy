"""wormy comments – list comments for a version."""

import click
from rich.console import Console
from rich.table import Table
from ..core.db import get_db, get_comments_for_version

console = Console()

@click.command()
@click.option("--version", "-v", help="Version tag (default: latest)")
@click.option("--project", "-p", help="Project ID")
def comments(version, project):
    """List all comments for a version."""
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

    data = get_comments_for_version(db, project or "local", version)
    if not data:
        console.print(f"[yellow]No comments for {version}[/]")
        db.close()
        return

    table = Table(title=f"Comments on {version}")
    table.add_column("Time (s)", style="cyan")
    table.add_column("Comment", style="green")
    table.add_column("Resolved", style="magenta")
    for ts, text, resolved in data:
        table.add_row(f"{ts/1000:.1f}", text, "✅" if resolved else "❌")
    console.print(table)
    db.close()