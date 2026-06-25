"""wormy pull – get latest versions and comments (internet)."""

import click
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from ..core.db import get_db, get_project, save_version, save_comment, get_version_vmo_by_tag
from ..core.api import get_api_client

console = Console()

@click.command()
@click.option("--project", "-p", help="Project ID (default: current project)")
def pull(project):
    """Pull latest metadata and comments from the cloud."""
    client = get_api_client()
    if not client:
        console.print("[red]Error: Not logged in. Run `wormy login` first.[/]")
        raise click.Abort()

    db = get_db()
    if not project:
        try:
            with open(".wormy/project", "r") as f:
                project = f.read().strip()
        except FileNotFoundError:
            console.print("[red]No project specified and no .wormy/project found.[/]")
            db.close()
            raise click.Abort()

    proj = get_project(db, project)
    if not proj:
        console.print(f"[yellow]Project {project} not found locally. Run `wormy clone {project}` first.[/]")
        db.close()
        raise click.Abort()

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task(f"Pulling updates for {project}...", total=None)
        try:
            data = client.get_project_versions(project, since=None)  # we could pass since timestamp
        except Exception as e:
            console.print(f"[red]Pull failed: {e}[/]")
            db.close()
            raise click.Abort()
        progress.update(task, completed=True)

    new_versions = 0
    new_comments = 0
    for v in data.get("versions", []):
        if not get_version_vmo_by_tag(db, project, v["tag"]):
            save_version(db, project, v["vmo"], tag=v["tag"])
            new_versions += 1
    for c in data.get("comments", []):
        save_comment(db, project, c["version_tag"], c["timestamp_ms"], c["text"], c.get("author", "unknown"))
        new_comments += 1
    db.commit()
    db.close()

    console.print(f"[green]✅ Pulled {new_versions} new versions, {new_comments} new comments.[/]")