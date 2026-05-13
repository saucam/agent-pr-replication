# agent-pr-replication

Reference implementation for the Agent Almanac **agent-PR-replication** benchmark — coding agents scored on real PRs merged into active OSS repos after every model's training cutoff.

Methodology v0.2 (frozen 2026-05-14). MIT licensed.

## What this benchmark answers

> Given the same input a human engineer had — issue text, repo state at the base commit, soft hint of which files the change touched — can a coding agent produce a diff that passes the same test suite the human PR was tested against?

Crucially, every task is freshly sampled from the **last four weeks** of merged PRs. Models can't have seen these tasks during training. The test suite, not pattern matching, is the judge.

## Install

```
pip install agent-pr-replication
```

## Discover candidate tasks

Walk GitHub's public PR feed and return PRs that meet the sampling criteria — merged after 2026-04-15, language in v1 set, 5–500 LOC, ships test changes, public, MIT/Apache-licensed:

```
agent-pr-replication discover --language python --target 4 --output tasks/python.json
```

Repeat for `typescript`, `javascript`, `go`, `rust`. Merge into `tasks/q3-2026.json`.

## Run one task (forthcoming)

```
agent-pr-replication run-one <task_id> --adapter aider --model claude-sonnet-4-6
```

Builds a Docker sandbox, applies the agent's diff, runs the upstream PR's test suite, writes the result JSON.

## Aggregate

```
agent-pr-replication aggregate ./runs/<run_id>
```

Produces per-model test-pass-rate CSVs + hypothesis-test JSON.

## Related

- Methodology: [`agentalmanac.com/methodology`](https://agentalmanac.com/methodology)
- Issue II report: [`agent-pr-replication-q3-2026`](https://github.com/saucam/agent-pr-replication-q3-2026)
- The other Agent Almanac packages: [`agent-uniformity`](https://github.com/saucam/agent-uniformity)
- ProgramBench (inspiration for contamination handling): [programbench.com](https://programbench.com/)

## License

MIT — see `LICENSE`.
