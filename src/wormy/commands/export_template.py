"""wormy export-template – generate DAW project files from a VMO."""

import click
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from pathlib import Path

from ..core.db import get_db, get_version_vmo
from ..core.export import export_template
from ..core.plugins import get_plugin_for_effect
from ..core.chain_utils import list_chain

console = Console()

@click.command()
@click.option("--daw", required=True, help="DAW: reaper, ableton, flstudio, logic, studioone, protools")
@click.option("--version", "-v", help="Version tag (default: latest)")
@click.option("--project", "-p", help="Project ID")
@click.option("--output", "-o", default=".", help="Output directory")
@click.option("--dry-run", is_flag=True, help="Show what would be exported")
def export_template(daw, version, project, output, dry_run):
    """Export a DAW template with the processing chain of a version."""
    console.rule(f"[bold cyan]Exporting {daw} template[/]")
    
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
        console.print("[yellow]Version has an empty chain. Nothing to export.[/]")
        db.close()
        return
    
    # Check plugins
    missing = []
    for effect in chain:
        plugin = get_plugin_for_effect(daw, effect.get("effect"))
        if not plugin:
            missing.append(effect.get("effect"))
    
    if missing:
        console.print("[yellow]⚠️ Missing plugins for the following effects:[/]")
        for e in missing:
            console.print(f"  - {e}")
        console.print("[dim]Register plugins with `wormy plugin add`[/]")
        if not click.confirm("Continue with pre‑rendering these effects?", default=False):
            db.close()
            return
    
    if dry_run:
        console.print("[green]Dry run – would export:[/]")
        for effect in chain:
            console.print(f"  - {effect.get('effect')}")
        db.close()
        return
    
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task(f"Generating {daw} template...", total=None)
        try:
            output_dir = Path(output)
            result_path = export_template(daw, vmo, output_dir, version)
        except Exception as e:
            console.print(f"[red]Export failed: {e}[/]")
            db.close()
            raise click.Abort()
        progress.update(task, completed=True)
    
    console.print(f"[green]✅ Template exported to {result_path}[/]")
    
    # Update VMO with template export record
    export_record = {
        "daw": daw,
        "file": str(result_path),
        "generated": vmo["timestamp"],
    }
    if "template_exports" not in vmo:
        vmo["template_exports"] = []
    vmo["template_exports"].append(export_record)
    # Save updated VMO back to DB
    import json
    db.execute(
        "UPDATE versions SET vmo_json = ? WHERE project_id = ? AND version_tag = ?",
        (json.dumps(vmo), project or "local", version)
    )
    db.commit()
    db.close()
    console.rule()