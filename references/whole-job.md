# The whole job: time, strace, the Slurm profile series

Start here when it is not yet clear whether a job is CPU-, memory-, I/O- or GPU-bound.

```bash
OUT=/nesi/nobackup/<project>/<user>/profile-$SLURM_JOB_ID
mkdir -p "$OUT"
```

## /usr/bin/time -v

```bash
/usr/bin/time -v -o "$OUT/time.txt" ./program <args>
```

- "Percent of CPU this job got": against `--cpus-per-task` x 100. 98% with 4 CPUs requested means one core works and three idle.
- "Maximum resident set size (kbytes)": the true peak, unlike Slurm's accounting, which samples every 30 s and misses short spikes.
- "Elapsed (wall clock) time", "Voluntary context switches" (high: waiting on I/O or locks).
- Use `/usr/bin/time`, not the shell's `time` keyword, which has no `-v`.

## strace -c

```bash
strace -c -f -o "$OUT/strace.txt" ./program <args>
```

A table of system calls by count and time. Many `read`/`write`/`openat`/`newfstatat` calls of small size point at small I/O on the parallel filesystem. `strace` slows a syscall-heavy program a lot; profile a short run.

Darshan is not available on NeSI; `strace -c` and the profile series are the I/O tools.

## The Slurm profile series

```bash
#SBATCH --profile=task
```

Slurm then records, every 30 s per task: `CPUUtilization`, `RSS`, `ReadMB`, `WriteMB`, `GPUUtilization`, `GPUMemMB`. It shows phases a single total hides: a loading phase at low CPU, memory climbing until an OOM kill, a GPU idle for the first ten minutes.

Reading it:

- If you have a `job_profile` tool, call it with the job id.
- Otherwise ask the person to run, on a login node, `profile_data <jobid>` (csv) or `profile_plot <jobid>` (a three-panel image). Both call a NeSI service and cannot run in your sandbox.
