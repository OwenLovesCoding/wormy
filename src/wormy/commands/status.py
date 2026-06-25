"""wormy status – show current project, latest version, pending comments."""

import click
from rich.console import Console
from rich.table import Table
from ..core.db import get_db

console = Console()

@click.command()
@click.option("--project", "-p", help="Project ID (default: current)")
def status(project):
    """Show current project status, latest version, and pending comments."""
    db = get_db()
    if not project:
        try:
            with open(".wormy/project", "r") as f:
                project = f.read().strip()
        except FileNotFoundError:
            console.print("[red]No project found. Run `wormy parse --commit` or `wormy clone`.[/]")
            db.close()
            return

    # Get latest version
    cur = db.execute(
        "SELECT version_tag, created_at, pushed_at FROM versions WHERE project_id = ? ORDER BY id DESC LIMIT 1",
        (project,)
    )
    latest = cur.fetchone()
    # Get number of comments not pushed? (simplified: count all comments on latest version)
    if latest:
        cur2 = db.execute(
            "SELECT COUNT(*) FROM comments WHERE version_id = (SELECT id FROM versions WHERE project_id = ? AND version_tag = ?)",
            (project, latest[0])
        )
        comment_count = cur2.fetchone()[0]
    else:
        comment_count = 0

    table = Table(title=f"Status of {project}")
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="green")
    table.add_row("Latest version", latest[0] if latest else "None")
    table.add_row("Created at", latest[1] if latest else "-")
    table.add_row("Pushed at", latest[2] if latest and latest[2] else "Not pushed")
    table.add_row("Comments on latest", str(comment_count))
    console.print(table)
    db.close()