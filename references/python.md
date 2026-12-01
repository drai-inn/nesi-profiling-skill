# Python: py-spy, scalene, memray

All three need the program's own interpreter. With a module Python, load it and take its path; with a virtual environment, activate it first.

```bash
module purge
module load uv/0.10.3-GCC-12.3.0        # for py-spy; load it first (see below)
module load Python/3.14.4-foss-2026     # or the person's own Python module, or `source <venv>/bin/activate`
PY=$(command -v python3)
OUT=/nesi/nobackup/<project>/<user>/profile-$SLURM_JOB_ID
mkdir -p "$OUT"
```

**Load `uv` before the person's environment.** Both `uv` modules are built with GCC 12.3. Loaded after a module from a newer toolchain (`Python/3.14.4-foss-2026` is GCC 15.2), Lmod swaps the whole toolchain down to GCC 12.3, and compiled extensions then fail to load (`GLIBCXX_3.4.32' not found`, from scalene's own library). Loaded first, the toolchain stays as the person's module needs it.

**Pass `"$PY"` by absolute path when a profiler runs under `uvx`.** `uvx` puts its own tool environment first on `PATH`, so a bare `python3` there is uv's interpreter, without the person's packages: the program dies at its first import and py-spy reports one sample.

## py-spy (milan only)

A sampling profiler: no code change, low overhead, the whole program's Python stacks. Fails on genoa nodes (see SKILL.md).

```bash
#SBATCH --partition=milan
uvx py-spy record -f raw -o "$OUT/pyspy.raw" -- "$PY" script.py <args>
```

- `-f raw` writes collapsed stacks (`frame;frame;... count`), which the sandbox reads with `awk`. `-f speedscope` writes JSON. Skip the default SVG: it is for a browser.
- `--native` adds C frames (NumPy, compiled extensions).
- `--subprocesses` follows `multiprocessing` workers.
- `-r <rate>` sets samples per second (default 100); `-d <seconds>` stops early.
- It may end with `Error: No child process (os error 10)` after it has written the file: a race at the program's exit. The profile is there if the file is.
- To sample a job that is already running, from the same allocation: `srun --overlap --jobid <id> uvx py-spy dump --pid <pid>` (milan only).

## scalene (any partition)

Line-level CPU split (Python, native, system) and memory per line. Slower than py-spy and **needs memory headroom**: on a 23 MB program it peaked at 4.3 GB RSS; at `--mem=4G` that job sat idle and was killed for memory.

```bash
#SBATCH --mem=<the job's own + several GB>
"$PY" -m scalene run -o "$OUT/scalene.json" script.py <args>
```

- The `Python/3.14.4-foss-2026` module ships scalene 2.2.1. In a virtual environment, `pip install scalene` there.
- The command is `scalene run` (and `scalene view`). The older `scalene --cli ... script.py` form exits with a usage error.
- Its memory figures include its own instrumentation: the same program peaked at 23 MB under memray and reported 2.7 GB under scalene. Use scalene's memory columns to compare lines, and memray or `/usr/bin/time -v` for the program's real peak.

## memray (any partition)

Every allocation, with its stack: where memory peaks and which line allocates most.

memray runs inside the program's interpreter, so it must be installed into the program's own environment. Do not use `uvx memray run`: it runs the program on uv's interpreter instead.

```bash
"$PY" -m pip install --user memray      # or `pip install memray` in the person's venv
"$PY" -m memray run -o "$OUT/memray.bin" script.py <args>
"$PY" -m memray stats "$OUT/memray.bin" > "$OUT/memray-stats.txt"
```

The `.bin` file cannot be read in the sandbox (no memray there); the `memray stats` text is what you read. Write it in the job.

## Which one

- Where the time goes: py-spy on milan; scalene anywhere else.
- Python against native time on a line ("is this NumPy call or my loop?"): scalene.
- A memory peak or an OOM kill: memray (and `/usr/bin/time -v` for the true maximum RSS).
