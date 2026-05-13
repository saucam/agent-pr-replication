"""CLI: agent-pr-replication discover | run-one | aggregate."""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from pathlib import Path

import click

from agent_pr_replication import __version__
from agent_pr_replication.discover import find_candidate_prs
from agent_pr_replication.schema import Language


@click.group()
@click.version_option(__version__, prog_name="agent-pr-replication")
def main() -> None:
    """Agent PR-replication benchmark CLI."""


@main.command("discover")
@click.option("--language", "language", required=True,
              type=click.Choice(["python", "typescript", "javascript", "go", "rust"]))
@click.option("--target", default=5, show_default=True,
              help="Number of qualifying candidates to collect.")
@click.option("--max-audit", default=60, show_default=True,
              help="Max PRs to inspect before giving up.")
@click.option("--output", "output_path", type=click.Path(path_type=Path), default=None,
              help="Write JSON to this path (default: stdout).")
def discover_cmd(
    language: Language,
    target: int,
    max_audit: int,
    output_path: Path | None,
) -> None:
    """Find candidate PRs that meet the v0.2 sampling criteria."""
    click.echo(f"[discover] language={language} target={target} max_audit={max_audit}",
               err=True)
    cands = find_candidate_prs(language=language, target=target, max_audit=max_audit)
    payload = [asdict(c) for c in cands]
    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        click.echo(f"[discover] wrote {len(cands)} candidates -> {output_path}", err=True)
    else:
        sys.stdout.write(json.dumps(payload, indent=2))
    click.echo(f"[discover] found {len(cands)} qualifying PRs", err=True)


if __name__ == "__main__":
    main()
