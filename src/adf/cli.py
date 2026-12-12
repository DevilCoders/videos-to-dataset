"""User and automation entry point. All extraction and policy live in the shared core."""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
import sys
from importlib.metadata import version
from pathlib import Path

import click
from rich.console import Console
from rich.progress import BarColumn, Progress, TextColumn, TimeElapsedColumn
from rich.table import Table
from rich.text import Text

from . import bundle
from .engine import discover, pipeline
from .engine import ingest as process
from .models import Problem, canonical
from .store import Project
from .worker import CAPABILITIES

PATH = click.Path(path_type=Path)
ID = click.IntRange(min=1)
STATUS = ["approved", "pending", "rejected"]
OUT = Console(highlight=False, markup=False)
ERR = Console(stderr=True, highlight=False, markup=False)


def safe(value):
    return "".join(c if c.isprintable() else " " for c in str(value))


class Factory(click.Group):
    def format_help(self, ctx, formatter):
        formatter.write(
            click.style(
                " ◈  AI DATASET FACTORY    /    adf " + version("ai-dataset-factory"),
                fg="bright_green",
                bold=True,
            )
            + "\n\n"
        )
        super().format_help(ctx, formatter)

    def format_commands(self, ctx, formatter):
        with formatter.section("Commands"):
            formatter.write_dl(
                [
                    (click.style(key, fg="bright_green"), cmd.get_short_help_str(76))
                    for key, cmd in sorted(self.commands.items())
                ]
            )


@click.group(
    cls=Factory,
    context_settings={"help_option_names": ["-h", "--help"]},
    epilog="Example: adf ingest course/  ·  adf search  ·  adf inspect 1  ·  adf stats",
)
@click.version_option(package_name="ai-dataset-factory")
@click.option(
    "--project",
    "-p",
    type=PATH,
    envvar="ADF_PROJECT",
    default=".adf",
    show_default=True,
    help="Local project directory.",
)
@click.option(
    "--json", "machine", is_flag=True, help="Write JSON to stdout. Diagnostics go to stderr."
)
@click.pass_context
def cli(ctx, project, machine):
    """Engineer local, evidence-linked datasets. Only ingest authorized sources."""
    ctx.obj = (project, machine)


def project():
    return Project(click.get_current_context().obj[0])


def show(value):
    if click.get_current_context().obj[1]:
        click.echo(canonical(value))
        return
    table = Table(
        header_style="bold bright_green",
        border_style="green",
        show_lines=False,
        title="◈  AI DATASET FACTORY",
        title_style="bold bright_green",
        title_justify="left",
    )
    if isinstance(value, list):
        if not value:
            OUT.print("No matches.")
            return
        columns = list(value[0])
        if not OUT.is_terminal:
            table.expand = True
        for key in columns:
            table.add_column(key.upper(), overflow="fold")
        for row in value:
            table.add_row(*(Text(safe(row[k])) for k in columns))
    else:
        table.add_column("FIELD", style="cyan", no_wrap=True)
        table.add_column("VALUE")
        for key, v in value.items():
            text = (
                json.dumps(v, ensure_ascii=False, indent=2)
                if isinstance(v, (dict, list))
                else str(v)
            )
            table.add_row(key, Text("\n".join(safe(part) for part in text.split("\n"))))
    OUT.print(table)


@cli.command()
def init():
    """Initialize a project or check an existing one."""
    with project() as p:
        show({"project": str(p.root), "schema": p.db.execute("PRAGMA user_version").fetchone()[0]})


@cli.command()
def doctor():
    """Report installed adapters, versions and OCR availability."""
    show(
        {"pipeline": json.loads(pipeline()), "tesseract": shutil.which("tesseract"), **CAPABILITIES}
    )


@cli.command()
@click.argument("paths", type=PATH, nargs=-1, required=True)
def scan(paths):
    """List regular inputs in natural order without extracting."""
    root = click.get_current_context().obj[0].resolve()
    show([{"path": str(f), "bytes": f.stat().st_size} for f in discover(paths, root)])


@cli.command()
@click.argument("paths", type=PATH, nargs=-1, required=True)
@click.option("--password", is_flag=True, help="Prompt privately for a PDF batch password.")
@click.option(
    "--password-stdin", is_flag=True, help="Read one PDF batch password line from a pipe."
)
@click.option(
    "--force", is_flag=True, help="Re-extract unchanged files and reset their reviews and rights."
)
@click.option(
    "--audio-track",
    type=click.IntRange(1, 65535),
    help="One-based audio stream. Changing tracks resets review and rights.",
)
def ingest(paths, password, password_stdin, force, audio_track):
    """Extract files or folders. Repeat to resume and retry failed files."""
    if password and password_stdin:
        raise Problem("choose-one-password-input")
    secret = None
    if password:
        if not sys.stdin.isatty():
            raise Problem("password-needs-terminal")
        secret = click.prompt("PDF password", hide_input=True, err=True)
    if password_stdin:
        if sys.stdin.isatty():
            raise Problem("password-stdin-needs-pipe")
        secret = sys.stdin.readline(4097).rstrip("\r\n")
    if secret is not None and (not secret or "\0" in secret or len(secret) > 4095):
        raise Problem("invalid-password-input")
    quiet = click.get_current_context().obj[1] or not ERR.is_terminal
    with (
        project() as p,
        Progress(
            TextColumn("{task.description}", markup=False),
            BarColumn(complete_style="green"),
            "{task.completed}/{task.total}",
            TimeElapsedColumn(),
            console=ERR,
            disable=quiet,
        ) as bar,
    ):
        task = bar.add_task("Discovering", total=None)
        result = process(
            p,
            paths,
            password=secret,
            force=force,
            audio_track=audio_track,
            progress=lambda i, n, name: bar.update(
                task, completed=i, total=n, description=safe(name)[:45] or "Finished"
            ),
        )
    show(result)
    if result["state"] == "cancelled":
        raise click.exceptions.Exit(130)
    if result["errors"]:
        raise click.exceptions.Exit(3)


def paged(func):
    return click.option("--limit", type=click.IntRange(1, 1000), default=100)(
        click.option("--offset", type=click.IntRange(min=0), default=0)(func)
    )


@cli.command()
@paged
@click.argument("query", required=False, default="")
def sources(**filters):
    """Browse paths, source IDs, training rights and extraction blockers."""
    with project() as p:
        rows = p.sources(**filters)
    show(
        rows
        if click.get_current_context().obj[1]
        else [{k: r[k] for k in ("id", "path", "status", "rights", "records")} for r in rows]
    )


@cli.command()
@paged
@click.argument("query", required=False, default="")
@click.option("--state", type=click.Choice(STATUS + ["blocked"]))
@click.option("--source", type=ID)
@click.option("--label")
@click.option("--cluster", help="Exact clean SHA-256 from dedup.")
def search(**filters):
    """Search clean payloads, including pending and rejected evidence."""
    with project() as p:
        rows = p.records(**{k: v for k, v in filters.items() if v is not None})
    show(
        rows
        if click.get_current_context().obj[1]
        else [
            {k: r[k] for k in ("id", "source", "kind", "state", "quality", "excerpt")} for r in rows
        ]
    )


@cli.command()
@click.argument("record", type=ID)
@click.option("--source", is_flag=True, help="Interpret ID as a source instead.")
def inspect(record, source):
    """Show raw and clean evidence, location, labels and audit trail."""
    with project() as p:
        row = p.one("SELECT * FROM sources WHERE id=?", record) if source else p.detail(record)
        if source:
            for field in ("metadata", "warnings", "pipeline"):
                row[field] = json.loads(row[field])
        show(row)


@cli.command()
@click.argument("record", type=ID)
@click.argument("state", type=click.Choice(STATUS))
def review(record, state):
    """Approve only after checking accuracy, privacy and unrestricted suitability."""
    with project() as p:
        p.decide(record, state)
        show({"record": record, "state": state})


@cli.command()
@click.argument("source", type=ID)
@click.argument("status", type=click.Choice(["granted", "unknown", "denied"]))
def rights(source, status):
    """Record verified training permission separately from extraction access."""
    with project() as p:
        p.rights(source, status)
        show({"source": source, "rights": status})


@cli.command()
@click.argument("record", type=ID)
@click.argument("mode", type=click.Choice(["verbatim", "balanced"]))
def cleanup(record, mode):
    """Restore raw text or reapply cleanup. Resets review to pending."""
    with project() as p:
        p.cleanup(record, mode)
        show({"record": record, "mode": mode, "state": "pending"})


@cli.command()
@paged
@click.argument("source", type=ID)
@click.option(
    "--at-ms",
    type=click.IntRange(0, 2**63 - 1),
    help="Last sampled state plus active cues and speech.",
)
@click.option("--track", type=ID, help="Limit to one video region track.")
def timeline(source, **filters):
    """Order video observations and matching sidecar cues by timestamp."""
    with project() as p:
        show(p.timeline(source, **filters))


@cli.command()
@click.argument("record", type=ID)
@click.argument("label")
@click.option("--remove", is_flag=True)
def tag(record, label, remove):
    """Add or remove a knowledge label, e.g. science/math."""
    with project() as p:
        p.label(record, label, remove)
        show({"record": record, "labels": p.detail(record)["labels"]})


@cli.command()
def stats():
    """Show project totals, duplicate counts and review status."""
    with project() as p:
        show(p.stats())


@cli.command()
def coverage():
    """Summarize records, sources and approvals by label."""
    with project() as p:
        show(p.coverage())


@cli.command()
@paged
def dedup(**filters):
    """Inspect duplicate clusters without deleting evidence."""
    with project() as p:
        show(p.clusters(**filters))


@cli.command()
@paged
@click.argument("table", type=click.Choice(["jobs", "exports", "events"]), default="jobs")
def history(table, **filters):
    """Inspect persistent jobs, exports or audit events."""
    with project() as p:
        show(p.history(table, **filters))


@cli.command()
@click.option("--label", default="")
@click.option("--minimum", type=click.IntRange(0, 100), default=0)
def compose(**filters):
    """Preview approved examples, sources and missing training rights."""
    with project() as p:
        show(bundle.compose(p, **filters))


@cli.command()
@click.option("--holdout", type=PATH, help="Local JSONL with one text field per benchmark row.")
@click.option("--label", default="")
@click.option("--minimum", type=click.IntRange(0, 100), default=0)
def audit(**filters):
    """Check selected text for variants and benchmark overlap before export."""
    with project() as p:
        result = bundle.audit(p, **filters)
        show(result)
        if result["holdout_hits"]:
            raise click.exceptions.Exit(4)


@cli.command()
@click.argument("destination", type=PATH)
@click.option("--holdout", type=PATH, help="Reject exact and near matches to this benchmark JSONL.")
@click.option("--label", default="")
@click.option(
    "--minimum", type=click.IntRange(0, 100), default=0, help="Minimum heuristic quality."
)
@click.option("--shard-size", type=click.IntRange(1, 1000000), default=10000)
def export(destination, **filters):
    """Validate and publish approved records to a new directory."""
    with project() as p:
        show(bundle.export(p, destination, **filters))


@cli.command()
@click.argument("folder", type=PATH)
@click.option("--holdout", type=PATH, help="Original benchmark JSONL if used at export.")
def validate(folder, holdout):
    """Check bundle hashes, schema, rights assertions and split consistency."""
    show(bundle.validate(folder, holdout=holdout))


@cli.command()
def desktop():
    """Launch the native desktop on this project (desktop extra)."""
    try:
        from .desktop import launch
    except ImportError:
        raise Problem("install-desktop-extra") from None
    launch(click.get_current_context().obj[0])


def main():
    machine = "--json" in sys.argv
    try:
        code = cli.main(
            standalone_mode=False, color="NO_COLOR" not in os.environ and sys.stdout.isatty()
        )
        return code or 0
    except (Problem, OSError, sqlite3.Error, click.ClickException, click.Abort) as exc:
        code = (
            2
            if isinstance(exc, click.ClickException)
            else 130
            if isinstance(exc, click.Abort)
            else 1
        )
        reason = str(exc) if isinstance(exc, Problem) else type(exc).__name__
        if machine:
            click.echo(canonical({"error": reason, "exit": code}), err=True)
        elif isinstance(exc, click.ClickException):
            exc.show()
        else:
            click.echo("adf: " + reason, err=True)
        return code
