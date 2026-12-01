# nesi-profiling-skill

An agent skill for profiling applications on NeSI's Mahuika cluster (operated by REANNZ): which profiler answers which question, which partitions it works on, how to wrap a Slurm job script for it, how to read its output, and the common findings with the measurements that show them.

Written for [rse-agent](https://github.com/drai-inn/rse-agent), which discovers it through the `rse_agent.skills.nesi` entry point. The skill itself is plain Markdown (`SKILL.md` and `references/`) and works with any agent that reads skills.

```
pip install git+https://github.com/drai-inn/nesi-profiling-skill@<commit>
```

Maintenance notes are in [`AGENTS.md`](AGENTS.md).
