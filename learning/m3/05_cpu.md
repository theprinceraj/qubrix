# M3.3 — CPU limits: `--cpus` (threat a)

Session 19, 2026-12-22.

## How it works

`--cpus 0.5` sets a cgroup CPU quota: in every 100 ms period of **real (wall-clock) time**,
the container may run for at most 50 ms of CPU time. Once the quota is used, the kernel
scheduler stops scheduling it until the next period. That's **throttling**: no signal, no kill,
it just runs slower.

## Experiment: same work, with and without a quota

```bash
# A: no limit
docker run --rm python:3.12-slim python -c "
import time
t = time.monotonic()
n = 0
for i in range(30_000_000): n += i
print(f'{time.monotonic() - t:.1f}s', flush=True)
"; echo "exit: $?"

# B: same, with --cpus 0.5
docker run --rm --cpus 0.5 python:3.12-slim python -c "...same code..."; echo "exit: $?"
```

- **Result:** A `2.0s`, exit 0. B `3.9s`, exit 0.
- **Prediction:** both print a time ✔, both exit 0 ✔, B takes about double ✔.
  Wording fix: the quota is 50 ms of CPU **per 100 ms of real time**, not "per 100 ms of CPU time".

## Explain-back: `while True: pass` with only `--cpus 0.5`

- It never exits: throttling limits the CPU **rate** and never sends a signal.
- First reason given mentioned memory ✘: an empty loop doesn't allocate, so memory is irrelevant.

## Three layers for threat a

| Limit | Measures | `while True: pass` | `time.sleep(999)` |
|---|---|---|---|
| `--cpus 0.5` | CPU **rate** (per 100 ms) | slowed, never stopped | no effect |
| `RLIMIT_CPU` (M2.2) | **total** CPU seconds | soft limit → SIGXCPU (`-24`); hard limit → SIGKILL | no effect: sleeping uses no CPU |
| wall-clock timeout (M1/M2) | real time | killed | killed |

`kill -l 24` → `XCPU`.

## Why `--cpus` at all? The noisy neighbour

Without a quota, a submission with 8 busy threads can take all 8 cores. A correct submission
running at the same time gets only a small share of CPU, and its wall-clock timeout keeps
counting while it waits, so it fails unfairly. For a benchmark this means **results depend on
who else was running**: the same solution passes one run and fails the next, so pass rates
(and pass@k) become noise. `--cpus` caps each run's share, so timings are predictable.
