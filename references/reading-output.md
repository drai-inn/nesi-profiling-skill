# Reading profiler output in the sandbox

Every command here runs in the agent's sandbox, against output the person's job wrote under the project tree.

- **Absolute paths.** The working directory is `/`.
- **Load modules on their own line.** `module load X | tail` runs the load in a subshell and loses it.
- **Read-only input.** Derived files go under `$HOME/prof/` (`mkdir -p $HOME/prof`).
- **Quiet the progress bars** (`>/dev/null`), and cut wide tables down before printing them.
- **Can't read a file?** Check its mode and the project group: profilers that write `0600` (callgrind) need a `chmod g+r` in the job.

Throughout, `R` is the person's output directory.

## Plain text: read directly

- `/usr/bin/time -v`: `grep -E 'Percent of CPU|Elapsed|Maximum resident|context switches' $R/time.txt`
- `strace -c`: `head -20 $R/strace.txt`
- likwid: `grep -E 'Runtime \(RDTSC\)|CPI|MFLOP/s' $R/likwid.txt`
- `nvidia-smi dmon`: the file as is.
- memray: `$R/memray-stats.txt` (the `.bin` itself cannot be read here). The "Top 5 largest allocating locations" lines are `function:file:line -> size`.

## py-spy raw stacks

Collapsed stacks, one per line, count last. Self time by innermost frame:

```bash
awk '{n=$NF; $NF=""; k=split($0,f,";"); s[f[k]]+=n; t+=n} END {for (x in s) printf "%5.1f%% %s\n", 100*s[x]/t, x}' $R/pyspy.raw | sort -rn | head -15
```

Frames read `function (file:line)`, with the file path as the program saw it (often relative to the job's working directory). For inclusive time of a function, count the lines that contain it anywhere in the stack.

## scalene JSON

Read the JSON, not the CLI view (which keeps ANSI codes and prints every line of the file).

```bash
module load Python/3.14.4-foss-2026
python3 - $R/scalene.json <<'EOF'
import json, sys
d = json.load(open(sys.argv[1]))
print(f"elapsed {d['elapsed_time_sec']:.1f} s, peak {d['max_footprint_mb']:.0f} MB")
for path, f in d["files"].items():
    for l in f["lines"]:
        cpu = l["n_cpu_percent_python"] + l["n_cpu_percent_c"] + l["n_sys_percent"]
        if cpu >= 2 or l["n_peak_mb"] >= 50:
            print(f"{path}:{l['lineno']}  py {l['n_cpu_percent_python']:.0f}%  native {l['n_cpu_percent_c']:.0f}%  sys {l['n_sys_percent']:.0f}%  peak {l['n_peak_mb']:.0f} MB  | {l['line'].strip()}")
EOF
```

Each line record carries its source text (`line`), so the hotspot can be quoted without opening the file.

## VTune

`vtune -report` needs to write into the result directory, so copy it first (a few MB).

```bash
module load VTune/2025.6
cp -r $R/vtune_hotspots $HOME/prof/
vtune -report hotspots -r $HOME/prof/vtune_hotspots -format csv -csv-delimiter comma 2>/dev/null | grep -v '^vtune:' | head -15
vtune -report hotspots -r $HOME/prof/vtune_hotspots -group-by source-line -format csv -csv-delimiter comma 2>/dev/null | grep -v '^vtune:' | head -15
```

The second form gives `file,line,CPU time`: the line to quote.

## callgrind

`callgrind_annotate` is a perl script; load Perl with Valgrind.

```bash
module load Valgrind/3.25.0-GCC-12.3.0 Perl/5.40.3-GCC-12.3.0
callgrind_annotate $R/callgrind.out | head -30
callgrind_annotate --auto=yes $R/callgrind.out | grep -B3 -A12 '<a function name from the summary>'
```

`--auto=yes` annotates every source line with its instruction count and share, if the source is readable at the path it was compiled from. `???` frames are libraries without debug information.

## Nsight Systems

`nsys stats` writes an SQLite file next to the report, which fails on a read-only tree. Export it to `$HOME/prof/` first.

```bash
module load CUDA/12.6.3
nsys export --type sqlite --force-overwrite true -o $HOME/prof/run.sqlite $R/run.nsys-rep >/dev/null
nsys stats -q --report cuda_gpu_kern_sum,cuda_gpu_mem_time_sum,cuda_api_sum $HOME/prof/run.sqlite
nsys analyze -q -r gpu_time_util $HOME/prof/run.sqlite
nsys analyze -q -r gpu_gaps:gap=10 $HOME/prof/run.sqlite | tail -15
```

- `gpu_time_util` gives the share of time the GPU was in use over each low-utilisation region: the starved-GPU number.
- `gpu_gaps` defaults to gaps over 500 ms and misses a data loader that stalls the GPU for tens of milliseconds per batch; `gap=10` lists those.
- Compare kernel time (`cuda_gpu_kern_sum`) with copy time (`cuda_gpu_mem_time_sum`) and the API time in `cudaMemcpy` or `cudaDeviceSynchronize`.

## Nsight Compute

Reads in place.

```bash
module load CUDA/12.6.3
ncu --import $R/kernels.ncu-rep --page details | head -80
```

"GPU Speed Of Light Throughput" says whether a kernel is memory- or compute-bound (DRAM against SM throughput %); "Occupancy" and "Launch Statistics" follow.
