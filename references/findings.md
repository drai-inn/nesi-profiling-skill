# Common findings and the evidence for each

Each finding names the measurement that shows it. The examples are from probe jobs on Mahuika (December 2026).

## Threads not matching `--cpus-per-task`

- **Signal:** `/usr/bin/time -v` "Percent of CPU" near 100% with several CPUs requested; likwid shows one busy core.
- **Example:** `--cpus-per-task=4`, `OMP_NUM_THREADS=1`: 98% CPU, 0.96 s. With `OMP_NUM_THREADS=4`: 227%, 0.44 s.
- **Causes:** `OMP_NUM_THREADS` unset or hard-coded; a BLAS (OpenBLAS, MKL) defaulting to one thread or to every core on the node; a Python pool sized by `os.cpu_count()` (the node's count, not the allocation's).
- **Change:** `export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK` (and `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS` as needed); size pools from `SLURM_CPUS_PER_TASK`. Or request fewer CPUs if the code cannot use them.

## A serial section inside a parallel job

- **Signal:** a parallel run's CPU percentage well under `--cpus-per-task` x 100 even with the thread count right; one function outside the parallel region high in VTune or callgrind.
- **Example:** 227% of a possible 400%; callgrind puts the serial `rand()` initialisation at 66% of instructions, on its source line.
- **Change:** parallelise or vectorise that section, or move it out of the timed loop. Amdahl's law sets the ceiling: say what speed-up is possible from the serial share.

## A Python loop that should be NumPy

- **Signal:** py-spy or scalene puts most samples on a Python-level loop body; scalene shows the time as "Python" rather than "native".
- **Example:** `out.append((i * 0.5) ** 2)` in a `for` loop: 48% of py-spy samples on that line, 69% on the loop; scalene 45% Python + 21% native on it.
- **Change:** the array form (`(np.arange(n) * 0.5) ** 2`), or a library call for hand-written maths. Show the rewritten lines and, where the input is small enough, time both in the sandbox.

## A GPU starved by its host

- **Signal:** `nsys analyze -r gpu_time_util` reports the GPU in use for a small share of the run; `gpu_gaps:gap=10` lists a regular gap per batch; kernel time is small against copy time and host time.
- **Example:** GPU in use 3.2% over 1.55 s; 39 gaps of ~37.5 ms, one per batch; kernels 0.89 ms in total against 48.9 ms of host-to-device copies.
- **Change:** prepare the next batch while the GPU works (a `DataLoader` with `num_workers` and `pin_memory=True`, asynchronous copies on a stream), move preprocessing to the GPU, or larger batches. A bigger GPU does not help a GPU that is idle.

## Many small I/O operations

- **Signal:** `strace -c` shows tens of thousands of `read`/`write`/`openat`/`stat` calls; the Slurm profile series shows low CPU with steady small reads.
- **Change:** fewer, larger reads (read a file once, not per record); combine many small files into one archive or HDF5; put temporary files on the node's local disk (`--gres=ssd`, `$TMPDIR`) rather than `/nesi/nobackup`.

## Memory peaks

- **Signal:** memray's "Peak memory usage" and its top allocating locations; scalene's per-line peak; `/usr/bin/time -v` maximum RSS against `--mem`.
- **Example:** memray: `load:prog.py:9 -> 4.784GB` allocated over the run, 11921 allocations, peak 23.3 MB: churn, not a large peak.
- **Change:** depends on the line: stream instead of loading whole, release references, use a smaller dtype. Distinguish total allocated (churn, costs time) from the peak (costs memory).

## What to say when the evidence is thin

If a profile shows no dominant hotspot, or the run was too short to sample well (fewer than a few hundred samples), say so and suggest a longer or larger profiling run rather than a guess.
