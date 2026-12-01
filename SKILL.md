---
name: nesi-profiling
description: Profile a researcher's application on NeSI's Mahuika cluster and recommend specific changes, with evidence. Covers choosing the profiler for the question (Python hotspots, compiled hotspots, threads, memory, a starved or slow GPU, I/O), which profilers work on which partition, wrapping the person's Slurm job script for each one, reading each profiler's output in the agent's sandbox, and the common findings with the numbers that show them. Use when a person asks why their job is slow, where their code spends its time or memory, whether their GPU is busy, or how to make their application faster on NeSI.
---

# Profiling an application on NeSI

The goal is a specific change the person can verify, backed by a number from a profile or a line of their source. "Use more cores", "try a bigger GPU" and "vectorise your code" without a measurement are the failure this skill exists to prevent.

For job sizing from Slurm accounting alone (`seff`, CPU and memory efficiency, OOM kills), use the job's accounting first: it often answers "is it CPU-, memory- or time-bound at all?" without a profile. The `nesi-hpc` skill's `debugging-efficiency.md` covers those tools.

## Workflow

1. **Ask what the question is**, and read the job script and the source it runs. Name the question: where the time goes, why memory peaks, whether the threads are used, whether the GPU is busy.
2. **Choose the tool** from the table below, on a partition where it works.
3. **Draft a profiling variant of the job script**: the person's script with the profiler wrapped around the main command, a smaller input if the tool is slow, output written under the project's nobackup directory, and the output made group-readable. You draft; the person submits.
4. **Read the output** in your sandbox once the job has finished (`references/reading-output.md`), and map the hotspot to a line of their source.
5. **Recommend** a change, citing the numbers. When the person asks you to make it, change a copy of their code in your own home directory, never their checkout; re-measure on a small input in the sandbox where you can, and show the before and after.

## Which tool answers which question

| Question | First tool | Then | Partition |
|---|---|---|---|
| Is it CPU-, memory- or I/O-bound at all? | `/usr/bin/time -v` | Slurm profile series (`--profile=task`) | any |
| Are the requested CPUs used? | `/usr/bin/time -v` (Percent of CPU) | likwid-perfctr per core | any (likwid tested on milan) |
| Where does Python spend its time? | py-spy | scalene | py-spy: **milan only**; scalene: any |
| Where does Python allocate memory? | memray | scalene | any |
| Where does compiled code spend its time? | VTune hotspots | Valgrind callgrind (small input) | VTune: **milan only**; callgrind: any |
| Is the GPU busy, or waiting on the host? | Nsight Systems (`nsys`) | `nvidia-smi dmon` | GPU nodes |
| Why is a GPU kernel slow? | Nsight Compute (`ncu`) | | GPU nodes |
| Many small reads or writes? | `strace -c` | Slurm profile series (Read/Write MB) | any |

Details, wrappers and caveats per tool: `references/python.md`, `references/compiled-and-threads.md`, `references/gpu.md`, `references/whole-job.md`.

## Partitions decide some of the tools

- **milan** nodes allow a process to inspect its children and siblings (`kernel.yama.ptrace_scope=0`). py-spy, austin, gdb attach and VTune's user-mode sampling work there.
- **genoa** nodes, CPU and GPU, run `ptrace_scope=2`. py-spy and VTune fail with "Permission Denied", **even when the profiler launches the program itself**. Use scalene, memray or callgrind there, or move the profiling run to milan. A GPU job cannot use py-spy, since the GPUs are on genoa nodes.
- `perf` is not installed on the compute nodes. Linaro MAP, Darshan, Score-P, TAU and HPCToolkit are not available. Do not draft a job for them.
- VTune's hardware-event analyses refuse AMD CPUs; only user-mode hotspots and threading work.
- GPU nodes run NVIDIA driver 580: CUDA up to 13.0. A program built with CUDA 13.1 or later fails to start. Use the `CUDA/12.6.3` module's `nsys` and `ncu`.
- Tested on L4 GPUs. H100, A100 and RTX PRO 6000 nodes were not tested; say so if the person's job runs there.

## Rules for the profiling job script

- Keep the person's `#SBATCH` lines; change `--partition` only when the tool needs milan, and say why.
- Add memory headroom for a profiler that needs it (scalene: several GB; see `references/python.md`).
- Write profiler output under `/nesi/nobackup/<project>/...`, in a directory named for the run, not in their source tree.
- End the script with `chmod -R g+rX <output dir>`: you can read only what the project group can read, and some profilers (callgrind) write `0600` files.
- Use a smaller input for tools with a large slowdown (callgrind 20 to 50 times, ncu per kernel), and say the timings are relative.
- Do not submit the job. Give the person the script and the `sbatch` line.

## Reading in the sandbox, in brief

`references/reading-output.md` has each tool's commands. The rules that bite every time:

- Use absolute paths: the sandbox's working directory is `/`.
- Never pipe `module load` (`module load X | tail`): the load happens in a subshell and is lost.
- The person's files are read-only to you. A reader that writes beside its input (nsys, VTune) needs its input exported or copied under `$HOME/prof/` first.
- Send progress bars to `/dev/null`; they fill the output cap.

## The evidence a recommendation needs

`references/findings.md` lists the common findings (thread counts against `--cpus-per-task`, Python loops, a starved GPU, small I/O, serial sections) and the numbers that show each. Every recommendation names its number and where it came from: "line 9 of `prog.py` takes 48% of samples (py-spy, 973 samples)", not "the loop is slow".
