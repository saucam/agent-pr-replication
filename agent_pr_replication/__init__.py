"""Reference implementation of the Agent Almanac agent-PR-replication benchmark.

Public API:
    discover.find_candidate_prs(...)
    schema.Task, TaskInput, GroundTruth, RunResult
    runner.run_one(task, adapter_id, output_dir)
    aggregate.aggregate(run_dir)
"""

__version__ = "0.1.0"

from agent_pr_replication import discover, schema

__all__ = ["__version__", "discover", "schema"]
