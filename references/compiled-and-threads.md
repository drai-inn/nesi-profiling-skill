# Compiled code and threads: VTune, callgrind, likwid

Build with `-g` (keep the optimisation level, e.g. `-O2 -g`). Without debug information a hotspot is a function name or `???`, not a source line.

```bash
OUT=/nesi/nobackup/<project>/<user>/profile-$SLURM_JOB_ID
mkdir -p "$OUT"
```

## VTune hotspots (milan only)

User-mode sampling: functions and source lines by CPU time, with OpenMP spin time separated. Fails on genoa nodes; hardware-event analyses refuse AMD CPUs.

```bash
#SBATCH --partition=milan
module purge
module load VTune/2025.6
vtune -collect hotspots -r "$OUT/vtune_hotspots" -- ./program <args>
```

- VTune creates `~/intel/swip`. If the job fails with `filesystem error: cannot create directories [/home/<user>/intel/swip]`, the person's `~/intel` is a broken symlink or not writable; fix that (remove the stale link) before profiling.
- `-collect threading` shows lock and wait time between threads.
- For Python, VTune shows interpreter internals (`_PyEval_EvalFrameDefault`), not Python lines: use py-spy or scalene.

## Valgrind callgrind (any partition)

Exact instruction counts per function and per source line. Runs the program 20 to 50 times slower, so use a small input; the proportions carry over, the times do not.

```bash
module purge
module load Valgrind/3.25.0-GCC-12.3.0
valgrind --tool=callgrind --callgrind-out-file="$OUT/callgrind.out" ./program <small args>
chmod g+r "$OUT/callgrind.out"
```

Callgrind writes its output `0600`. Without the `chmod` nobody else in the project, including you, can read it.

For an OpenMP program, run callgrind with `OMP_NUM_THREADS=1`: it serialises threads anyway.

## likwid-perfctr (milan; genoa not tested)

Hardware counters per core: runtime, CPI, FLOP rates. Shows whether every allocated core works and how hard.

```bash
module purge
module load likwid/5.5.2-GCC-15.2.0
likwid-perfctr -C 0-$((SLURM_CPUS_PER_TASK - 1)) -g FLOPS_DP -o "$OUT/likwid.txt" ./program <args>
```

Other groups: `likwid-perfctr -a` lists them (`MEM`, `L3`, `CLOCK`, ...). PAPI's module is too old for the Zen 3 counters.

## Threads against the request

The cheapest check needs no profiler: run the program under `/usr/bin/time -v` (`references/whole-job.md`) and compare "Percent of CPU this job got" with `--cpus-per-task` x 100.
