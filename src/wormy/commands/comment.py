"""wormy comment – add a timestamped comment to a version (local)."""

import click
from rich.console import Console
from ..core.db import get_db, save_comment

console = Console()

@click.command()
@click.argument("timestamp", type=float)
@click.argument("text")
@click.option("--version", "-v", help="Version tag (default: latest)")
@click.option("--project", "-p", help="Project ID")
def comment(timestamp, text, version, project):
    """Add a comment at a specific timestamp (in seconds) for a version."""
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
            console.print("[red]No version found. Parse and commit first.[/]")
            db.close()
            raise click.Abort()

    save_comment(db, project or "local", version, int(timestamp * 1000), text, author="local_user")
    db.commit()
    db.close()
    console.print(f"[green]✅ Comment added at {timestamp}s for {version}[/]")
    console.print("[yellow]Use `wormy push` to upload comments to the cloud.[/]")