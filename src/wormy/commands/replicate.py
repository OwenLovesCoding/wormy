"""wormy replicate – apply a VMO's processing chain to a new audio file."""

import click
import soundfile as sf
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel

from ..core.db import get_db, get_version_vmo
from ..core.processing import apply_chain
from ..core.vmo import build_vmo  # if we need to parse a VMO from file

console = Console()

@click.command()
@click.argument("input_audio", type=click.Path(exists=True, path_type=Path))
@click.argument("output_audio", type=click.Path(path_type=Path))
@click.option("--version", "-v", help="Version tag whose chain to replicate (default: latest)")
@click.option("--project", "-p", help="Project ID")
@click.option("--vmo-file", "-f", type=click.Path(exists=True), help="Use a VMO JSON file instead of a committed version")
def replicate(input_audio, output_audio, version, project, vmo_file):
    """Apply the processing chain from a version (or VMO file) to a new audio file."""
    console.rule("[bold cyan]🎛️  Replicating chain[/]")

    if vmo_file:
        # Load VMO from JSON file
        import orjson
        with open(vmo_file, "rb") as f:
            vmo = orjson.loads(f.read())
        chain = vmo.get("chain", [])
        if not chain:
            console.print("[yellow]No chain found in VMO file.[/]")
            return
        console.print(f"[green]Loaded VMO from {vmo_file}[/]")
        version = vmo.get("version_tag", "external")
        project = vmo.get("project_id", "external")
    else:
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
                console.print("[red]No version found. Use --vmo-file to specify a VMO JSON file.[/]")
                db.close()
                return
        vmo = get_version_vmo(db, version, project)
        db.close()
        if not vmo:
            console.print(f"[red]Version {version} not found.[/]")
            return
        chain = vmo.get("chain", [])

    if not chain:
        console.print("[yellow]Chain is empty. Nothing to replicate.[/]")
        return

    # Show chain summary
    console.print(Panel.fit(f"[cyan]Chain from {version} (project: {project or 'local'})[/]"))
    for e in chain:
        console.print(f"  {e.get('order')}. {e.get('effect')}")

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task("Applying effects...", total=None)
        try:
            apply_chain(str(input_audio), str(output_audio), chain)
        except Exception as e:
            console.print(f"[red]Replication failed: {e}[/]")
            raise click.Abort()
        progress.update(task, completed=True)

    console.print(f"[green]✅ Chain replicated to {output_audio}[/]")
    console.rule()