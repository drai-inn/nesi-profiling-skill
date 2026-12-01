# AGENTS.md

## What this repo is

A skill that teaches an agent to profile a researcher's application on NeSI's Mahuika cluster and recommend changes backed by measurements. Its reader is an agent with a sandbox on a login node (rse-agent): it drafts profiling job scripts, the person submits them, and it reads the output in its sandbox.

- `SKILL.md`: the entry point, read when the skill loads. Keep it short: the workflow, the tool table, the partition rules.
- `references/`: loaded on demand. One file per tool family, plus `reading-output.md` (commands for the sandbox) and `findings.md` (the evidence for each common finding).
- `src/nesi_profiling_skill/`: the `skill_dir()` factory behind the `rse_agent.skills.nesi` entry point.
- `tests/`: the installed package is discovered and every `references/...` link resolves.

## Every fact is measured

The module names, partition limits and commands here were run on Mahuika: profiling jobs on milan and genoa (CPU and L4 GPU) and the readers in rse-agent's sandbox (Rocky Linux 9, NeSI's module tree bound read-only, no network). The probe record is in rse-agent's `.planning/2026-11-28-application-profiling/findings.md` and, for the partition matrix, `.planning/2026-11-24-workload-efficiency/findings.md`.

A change that adds a tool, a module version or a command runs it on Mahuika first. Write what was not tested as not tested (H100, A100 and RTX PRO 6000 GPUs; likwid on genoa).

Facts that change with the cluster, to re-check when NeSI announces changes: `kernel.yama.ptrace_scope` per partition, the GPU driver's CUDA ceiling, the module versions named in the wrappers, and `perf` on compute nodes.

## Writing

- Plain, direct British English. No em or en dashes as sentence breaks.
- A wrapper is a block the agent can paste into a job script; a reader is a command the agent runs in its sandbox, with absolute paths.
- Keep findings tied to numbers. A finding without a measurement that shows it does not belong in `findings.md`.

## Commands

```
uv run --no-editable --group test pytest   # an editable install has no SKILL.md (force-include applies to the wheel)
```
