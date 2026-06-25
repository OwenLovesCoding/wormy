"""wormy edit – open VMO in $EDITOR, modify, and commit as new version."""

import click
import subprocess
import tempfile
import os
import orjson
from rich.console import Console
from ..core.db import get_db, get_version_vmo, save_version

console = Console()

@click.command()
@click.option("--version", "-v", help="Version tag to edit (default: latest)")
@click.option("--project", "-p", help="Project ID")
@click.option("--message", "-m", help="Commit message for the new version")
def edit(version, project, message):
    """Open the VMO in your default editor, modify, and save as a new version."""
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

    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        f.write(orjson.dumps(vmo, option=orjson.OPT_INDENT_2).decode())
        temp_path = f.name

    editor = os.environ.get("EDITOR", "vi")
    subprocess.call([editor, temp_path])

    with open(temp_path, "rb") as f:
        try:
            new_vmo = orjson.loads(f.read())
        except Exception as e:
            console.print(f"[red]Invalid JSON: {e}[/]")
            os.unlink(temp_path)
            db.close()
            return

    new_vmo["parent_version"] = version
    new_vmo["message"] = message or f"Edited from {version}"
    new_tag = save_version(db, project or "local", new_vmo)
    db.commit()
    db.close()
    os.unlink(temp_path)
    console.print(f"[green]✅ Edited VMO saved as new version {new_tag}[/]")
    console.print("[yellow]Use `wormy push` to upload to the cloud.[/]")