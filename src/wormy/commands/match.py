import click
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

console = Console()

@click.command()
@click.argument("reference", type=click.Path(exists=True, path_type=Path))
@click.argument("target", type=click.Path(exists=True, path_type=Path))
@click.option("--output", "-o", required=True, help="Output WAV file")
@click.option("--bit-depth", default=24, help="Bit depth of output (16 or 24)")
def match(reference, target, output, bit_depth):
    """Match the sound of TARGET to REFERENCE."""
    console.rule("[bold cyan]🎯 Sound Match[/]")
    
    try:
        import matchering
    except ImportError:
        console.print("[red]matchering not installed. Run: pip install matchering[/]")
        return

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task("Matching audio...", total=None)
        try:
            matchering.match(
                target=str(target),
                reference=str(reference),
                output=str(output),
                bit_depth=int(bit_depth),
            )
        except Exception as e:
            console.print(f"[red]Error: {e}[/]")
            raise click.Abort()
        progress.update(task, completed=True)

    console.print(f"[green]✅ Mastered track saved to {output}[/]")
    console.rule()