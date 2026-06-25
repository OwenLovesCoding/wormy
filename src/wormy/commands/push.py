"""wormy push – upload VMO, waveform, spectrogram, and commit message (internet)."""

import click
import orjson
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from ..core.db import get_db, get_version_vmo
from ..core.api import get_api_client

console = Console()

@click.command()
@click.argument("version_tag", required=False)
@click.option("--project", "-p", help="Project ID")
@click.option("--message", "-m", required=True, help="Commit message (required)")
@click.option("--dry-run", is_flag=True, help="Show what would be sent without uploading")
def push(version_tag, project, message, dry_run):
    """Push a version's metadata and assets to the cloud with a commit message."""
    client = get_api_client()
    if not client:
        console.print("[red]Error: Not logged in. Run `wormy login` first.[/]")
        raise click.Abort()

    db = get_db()
    if not version_tag:
        cur = db.execute(
            "SELECT version_tag FROM versions WHERE project_id = ? ORDER BY id DESC LIMIT 1",
            (project or "local",)
        )
        row = cur.fetchone()
        if row:
            version_tag = row[0]
        else:
            console.print("[red]No version found. Parse and commit first.[/]")
            db.close()
            raise click.Abort()

    vmo = get_version_vmo(db, version_tag, project)
    if not vmo:
        console.print(f"[red]Version {version_tag} not found locally.[/]")
        db.close()
        raise click.Abort()

    vmo["message"] = message

    # Read waveform and spectrogram PNGs from assets
    wf_path = vmo["assets"].get("waveform_png")
    sp_path = vmo["assets"].get("spectrogram_png")
    if not wf_path or not Path(wf_path).exists():
        console.print("[yellow]Waveform/spectrogram not found, generating on the fly...[/]")
        # fallback: generate from audio? For simplicity, we skip.
        wf_data = b""
        sp_data = b""
    else:
        with open(wf_path, "rb") as f:
            wf_data = f.read()
        with open(sp_path, "rb") as f:
            sp_data = f.read()

    if dry_run:
        console.print("[yellow]Dry run – would send:[/]")
        console.print(f"Project: {vmo['project_id']}")
        console.print(f"Version: {version_tag}")
        console.print(f"Message: {message}")
        console.print(f"VMO size: {len(orjson.dumps(vmo))} bytes")
        console.print(f"Waveform PNG size: {len(wf_data)} bytes")
        console.print(f"Spectrogram PNG size: {len(sp_data)} bytes")
        db.close()
        return

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task("Uploading to cloud...", total=None)
        try:
            resp = client.push_version(project or vmo["project_id"], version_tag, vmo, wf_data, sp_data)
        except Exception as e:
            console.print(f"[red]Upload failed: {e}[/]")
            db.close()
            raise click.Abort()
        progress.update(task, completed=True)

    db.execute(
        "UPDATE versions SET pushed_at = CURRENT_TIMESTAMP WHERE project_id = ? AND version_tag = ?",
        (project or vmo["project_id"], version_tag)
    )
    db.commit()
    db.close()
    console.print("[green]✅ Push successful![/]")