#!/usr/bin/env python3
"""Wormy CLI – Audio Version Control & Collaboration."""

import click
from rich.console import Console
from rich.panel import Panel
from rich import box

from wormy.commands.match import match

from .commands import (
    parse, clone, pull, push, comment, comments,
    edit, replicate, status, login, group,
    export_template, plugin, chain   # chain is the command group
)

console = Console()

@click.group()
@click.version_option()
def cli():
    """🎛️  Wormy – AudioVault Protocol CLI
    
    Parse, clone, pull, push, comment, edit, replicate,
    and collaborate on audio versions.
    """
    console.print(Panel.fit(
        "[bold cyan]Wormy[/] – [green]AudioVault[/] CLI",
        border_style="blue",
        box=box.HEAVY,
    ))

# Register all commands
cli.add_command(parse.parse)
cli.add_command(clone.clone)
cli.add_command(pull.pull)
cli.add_command(push.push)
cli.add_command(comment.comment)
cli.add_command(comments.comments)
cli.add_command(edit.edit)
cli.add_command(replicate.replicate)
cli.add_command(status.status)
cli.add_command(login.login)
cli.add_command(group.group)
cli.add_command(export_template.export_template)
cli.add_command(plugin.plugin)
cli.add_command(chain.chain)   # ✅ correct
cli.add_command(match)

if __name__ == "__main__":
    cli()