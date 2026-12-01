# GPU: Nsight Systems, Nsight Compute, nvidia-smi

Use the `CUDA/12.6.3` module's tools: `nsys` 2024.5.1 and `ncu` come with it. The GPU driver supports CUDA up to 13.0; a program built with a later CUDA fails before any profiling starts.

Tested on L4 GPUs (genoa). H100, A100 and RTX PRO 6000 were not tested.

```bash
OUT=/nesi/nobackup/<project>/<user>/profile-$SLURM_JOB_ID
mkdir -p "$OUT"
module purge
module load CUDA/12.6.3
```

## Nsight Systems: is the GPU busy?

A timeline of CUDA calls, kernels, copies and the host threads. The first question for any GPU job: is the GPU working, or waiting for the host?

```bash
nsys profile -o "$OUT/run" --force-overwrite true ./program <args>
nsys profile -o "$OUT/run" --force-overwrite true python3 train.py <args>
```

- `--trace=cuda,nvtx,osrt` is the default set; NVTX ranges in the person's code (`torch.cuda.nvtx.range`) label the timeline.
- Profile a short run: a few hundred training steps, not a whole epoch. The report grows with the number of events.

## Nsight Compute: why is a kernel slow?

Per-kernel throughput, occupancy and memory analysis. Each profiled kernel is replayed many times, so limit the count.

```bash
ncu --set basic -c 5 -o "$OUT/kernels" ./program <args>       # first 5 kernels
ncu --set basic -k <kernel name> -c 3 -o "$OUT/kernels" ./program <args>
```

Use it after nsys shows the GPU is busy and one kernel dominates. If nsys shows the GPU idle, ncu answers the wrong question.

## nvidia-smi dmon: a cheap utilisation trace

```bash
nvidia-smi dmon -s um -d 5 -f "$OUT/dmon.txt" &
DMON=$!
./program <args>
kill $DMON
```

`sm` and `mem` percentages every 5 s. Enough to show a GPU mostly idle across a long run. A run shorter than one interval leaves the file empty. The Slurm profile series also records `GPUUtilization` (`references/whole-job.md`).
