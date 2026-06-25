"""wormy parse – analyze audio, generate VMO, waveform & spectrogram (no internet)."""

import click
import time
import json
import os
import numpy as np
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn
from rich.table import Table
from rich import box
from rich.syntax import Syntax

from ..core.io import load_audio, get_audio_info, sha256_file
from ..core.analysis import analyze_audio
from ..core.vmo import build_vmo
from ..core.db import get_db, init_project, save_version, get_project
from ..core.visual import generate_waveform_png, generate_spectrogram_png

console = Console()

def convert_numpy_types(obj):
    """Recursively convert numpy types to Python native types for JSON serialization."""
    if isinstance(obj, dict):
        return {k: convert_numpy_types(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [convert_numpy_types(item) for item in obj]
    elif isinstance(obj, (np.float32, np.float64)):
        return float(obj)
    elif isinstance(obj, (np.int32, np.int64)):
        return int(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    else:
        return obj

def get_git_author():
    try:
        import subprocess
        name = subprocess.check_output(["git", "config", "user.name"]).decode().strip()
        email = subprocess.check_output(["git", "config", "user.email"]).decode().strip()
        return f"{name} <{email}>"
    except:
        return os.getenv("USER", "unknown")

@click.command()
@click.argument("audio_file", type=click.Path(exists=True, path_type=Path))
@click.option("--project", "-p", help="Project ID (auto-created if not exists)")
@click.option("--commit", "-c", is_flag=True, help="Commit this version to local DB")
@click.option("--output", "-o", type=click.Path(), help="Save VMO JSON to file")
@click.option("--verbose", "-v", is_flag=True, help="Show the full VMO JSON in the terminal")
@click.option("--author", "-a", help="Author name (default: git user or OS user)")
@click.option("--message", "-m", help="Commit message")
@click.option("--parent", "-P", help="Parent version tag (if this is a derivative)")
@click.option("--branch", "-b", default="main", help="Branch name (default: main)")
def parse(audio_file, project, commit, output, verbose, author, message, parent, branch):
    """Parse an audio file and generate a Version Metadata Object (VMO)."""
    
    # Header
    console.rule(f"[bold cyan]🎵 Parsing: {audio_file.name}[/]")
    console.print(f"[dim]File size: {audio_file.stat().st_size / (1024*1024):.2f} MB[/dim]")
    
    project_id = project or "local"
    
    # Create assets directory
    assets_dir = Path(".wormy/assets")
    assets_dir.mkdir(parents=True, exist_ok=True)
    
    # Progress bar for analysis steps
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TimeElapsedColumn(),
        console=console,
        transient=False,
    ) as progress:
        
        # Step 1: Load audio
        task1 = progress.add_task("[cyan]Loading audio...", total=100)
        try:
            y, sr = load_audio(str(audio_file))
            info = get_audio_info(str(audio_file))
            sha = sha256_file(audio_file)
            progress.update(task1, completed=100)
        except Exception as e:
            console.print(f"[red]❌ Error loading audio: {e}[/]")
            raise click.Abort()
        
        # Step 2: Analyze with librosa & pyloudnorm
        task2 = progress.add_task("[yellow]Analyzing (BPM, LUFS, spectral, key)...", total=100)
        analysis = analyze_audio(y, sr)
        progress.update(task2, completed=100)
        
        # Step 3: Build VMO
        task3 = progress.add_task("[green]Building VMO...", total=100)
        # Use provided metadata or fallback
        if not author:
            author = get_git_author()
        if not message:
            message = f"Parsed {audio_file.name}"
        vmo = build_vmo(
            filepath=audio_file,
            sha256=sha,
            info=info,
            analysis=analysis,
            project_id=project_id,
            version_tag=None,  # will auto-generate on commit
            message=message,
            author=author,
            parent=parent,
            branch=branch,
        )
        progress.update(task3, completed=100)
        
        # Step 4: Generate visual assets
        task4 = progress.add_task("[magenta]Generating waveform & spectrogram...", total=100)
        try:
            waveform_png = generate_waveform_png(y, sr)
            spectrogram_png = generate_spectrogram_png(y, sr)
            
            wf_path = assets_dir / f"{vmo['sha256'][:8]}_waveform.png"
            sp_path = assets_dir / f"{vmo['sha256'][:8]}_spectrogram.png"
            with open(wf_path, "wb") as f:
                f.write(waveform_png)
            with open(sp_path, "wb") as f:
                f.write(spectrogram_png)
            vmo["assets"]["waveform_png"] = str(wf_path)
            vmo["assets"]["spectrogram_png"] = str(sp_path)
            progress.update(task4, completed=100)
        except Exception as e:
            console.print(f"[yellow]⚠️ Could not generate visuals: {e}[/]")
            progress.update(task4, completed=100)
    
    # Display analysis results in a beautiful table
    console.print()
    table = Table(title="📊 Audio Analysis Results", box=box.ROUNDED, show_header=True)
    table.add_column("Metric", style="cyan", no_wrap=True)
    table.add_column("Value", style="green")
    table.add_column("Status", style="yellow")
    
    analysis_data = vmo["analysis"]
    table.add_row("Duration", f"{vmo['duration_ms']/1000:.1f}s", "✅")
    table.add_row("Sample Rate", f"{vmo['audio']['sample_rate']} Hz", "✅")
    table.add_row("Bit Depth", f"{vmo['audio']['bit_depth']}-bit", "✅")
    table.add_row("Channels", str(vmo['audio']['channels']), "✅")
    table.add_row("BPM", f"{analysis_data['bpm']:.1f}", "🎵")
    table.add_row("Key", analysis_data['key'], "🎹")
    table.add_row("LUFS (Integrated)", f"{analysis_data['lufs_integrated']:.1f} LUFS", "📢")
    table.add_row("True Peak", f"{analysis_data['true_peak_dbtp']:.1f} dBTP", "📊")
    table.add_row("RMS", f"{analysis_data['rms_db']:.1f} dB", "📊")
    table.add_row("Dynamic Range", f"{analysis_data['dynamic_range']:.1f} dB", "📊")
    table.add_row("Stereo Correlation", f"{analysis_data['stereo_correlation']:.2f}", "🔊")
    table.add_row("Spectral Centroid", f"{analysis_data['spectral_centroid_mean']:.1f} Hz", "📈")
    table.add_row("Zero Crossing Rate", f"{analysis_data['zero_crossing_rate']:.4f}", "📈")
    
    console.print(table)
    
    # Show SHA-256
    console.print()
    console.print(f"[dim]🔐 SHA-256: {vmo['sha256']}[/dim]")
    
    # Show asset paths
    if vmo["assets"]["waveform_png"]:
        console.print(f"[dim]🖼️  Waveform: {vmo['assets']['waveform_png']}[/dim]")
        console.print(f"[dim]🖼️  Spectrogram: {vmo['assets']['spectrogram_png']}[/dim]")
    
    # Show metadata
    console.print(f"[dim]✍️  Author: {vmo['author']}[/dim]")
    if vmo["message"]:
        console.print(f"[dim]💬 Message: {vmo['message']}[/dim]")
    if vmo["parent_version"]:
        console.print(f"[dim]🔗 Parent: {vmo['parent_version']}[/dim]")
    console.print(f"[dim]🌿 Branch: {vmo['branch']}[/dim]")
    
    # Verbose output – full VMO JSON
    if verbose:
        console.print()
        console.rule("[bold cyan]Full VMO[/]")
        import orjson
        vmo_clean = convert_numpy_types(vmo)
        json_str = orjson.dumps(vmo_clean, option=orjson.OPT_INDENT_2).decode()
        syntax = Syntax(json_str, "json", theme="monokai", line_numbers=True)
        console.print(syntax)
    
    # Optionally commit to local DB
    if commit:
        db = get_db()
        proj = get_project(db, project_id)
        if not proj:
            init_project(db, project_id, f"Project {project_id}")
        version_tag = save_version(db, project_id, vmo)
        db.close()
        console.print()
        console.print(f"[green]✅ Committed as version [bold]{version_tag}[/bold] to project '{project_id}'[/]")
    
    # Save JSON if requested
    if output:
        import orjson
        vmo_clean = convert_numpy_types(vmo)
        with open(output, "wb") as f:
            f.write(orjson.dumps(vmo_clean, option=orjson.OPT_INDENT_2))
        console.print(f"[green]💾 VMO saved to {output}[/]")
    
    console.rule()