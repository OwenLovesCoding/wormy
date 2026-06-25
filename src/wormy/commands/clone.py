"""wormy clone – download all metadata for a project (internet)."""

import click
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

from ..core.db import get_db, init_project, save_version, save_comment
from ..core.api import get_api_client

console = Console()

@click.command()
@click.argument("project_id")
def clone(project_id):
    """Clone a project's metadata from the cloud (audio files are NOT downloaded)."""
    client = get_api_client()
    if not client:
        console.print("[red]Error: Not logged in. Run `wormy login` first.[/]")
        raise click.Abort()

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task(f"Cloning project {project_id}...", total=None)
        try:
            data = client.clone_project(project_id)
        except Exception as e:
            console.print(f"[red]Clone failed: {e}[/]")
            raise click.Abort()
        progress.update(task, completed=True)

    db = get_db()
    init_project(db, project_id, data.get("name", project_id))
    for v in data.get("versions", []):
        vmo = v["vmo"]
        save_version(db, project_id, vmo, tag=v.get("tag"))
    for c in data.get("comments", []):
        save_comment(db, project_id, c["version_tag"], c["timestamp_ms"], c["text"], c.get("author", "unknown"))
    db.commit()
    db.close()

    table = Table(title=f"Cloned {project_id}")
    table.add_column("Versions", style="cyan")
    table.add_column("Comments", style="green")
    table.add_row(str(len(data.get("versions", []))), str(len(data.get("comments", []))))
    console.print(table)
    console.print("[green]✅ Clone complete![/]")