"""Schemas for the agent-PR-replication benchmark output."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Language = Literal["python", "typescript", "javascript", "go", "rust"]
TaskKind = Literal["bug_fix", "feature", "refactor", "docs_test", "other"]


class TaskInput(BaseModel):
    """Everything the agent receives for one task."""

    repo: str = Field(..., description="Short slug, e.g. 'pydantic/pydantic-ai'.")
    repo_url: str
    base_sha: str = Field(
        ..., description="Commit the human PR was branched from. Agent works against this state."
    )
    issue_text: str = Field(
        default="",
        description="Linked issue body, or PR description if no linked issue.",
    )
    files_hint: list[str] = Field(
        default_factory=list,
        description="Files the human PR touched. Soft hint; agent may modify others.",
    )
    primary_language: Language
    task_kind: TaskKind
    instruction: str = Field(
        ..., description="Task statement handed to the agent as the natural-language prompt."
    )


class GroundTruth(BaseModel):
    """The merged-PR truth used by evaluators. Withheld from the agent."""

    pr_number: int
    pr_url: str
    merged_at: str = Field(..., description="ISO date (must be >= 2026-04-15 per v0.2 spec).")
    merge_sha: str
    merged_diff: str = Field(..., description="Unified diff actually merged.")
    pr_tests: list[str] = Field(
        default_factory=list,
        description=(
            "Pytest / vitest / go test node-ids added or modified by the PR, "
            "plus the existing tests that exercise the changed code."
        ),
    )
    test_command: str = Field(
        ...,
        description=(
            "Shell command run inside the Docker sandbox to invoke the test suite. "
            "Captured from the upstream repo's CI config."
        ),
    )
    author: str
    reviewers: list[str] = Field(default_factory=list)


class Task(BaseModel):
    task_id: str
    task_input: TaskInput
    ground_truth: GroundTruth


class RunResult(BaseModel):
    """One agent run's output for one task."""

    task_id: str
    adapter_id: str
    agent_diff: str
    tokens_in: int | None = None
    tokens_out: int | None = None
    cost_usd: float | None = None
    latency_ms: int | None = None
    test_pass_count: int | None = None
    test_total_count: int | None = None
    test_pass_rate: float | None = None
    ast_similarity_to_merged: float | None = None
    errors: list[dict] = Field(default_factory=list)
