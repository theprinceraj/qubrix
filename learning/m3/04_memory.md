# 04 — Memory limits (M3.3, 2026-12-21) — threat b

## Experiment: allocate 1 GB with and without a limit

```bash
# A: no limit
docker run --rm python:3.12-slim python -c "b = bytearray(1024**3); print('allocated', flush=True)"; echo "exit: $?"

# B: 256 MB, swap disabled (--memory-swap = RAM + swap in total)
docker run --rm --memory 256m --memory-swap 256m python:3.12-slim python -c "b = bytearray(1024**3); print('allocated', flush=True)"; echo "exit: $?"
```

- **A:** `allocated`, exit 0. Predicted ✔✔✔.
- **B:** no output, exit 137. Predicted no output ✔ and signal ✔, but SIGTERM/143 ✘.
- **Lesson:** the kernel's **OOM killer** sends **SIGKILL** directly: no warning, no grace period.
  (SIGTERM → grace → SIGKILL is `docker stop`, a different path.)

## Why `RLIMIT_AS` (M2.2) and `--memory` end differently

`bytearray(1024**3)` does two things: it **reserves** 1 GB (`mmap`), then **touches** every page (writes zeros).

| | Limit says no at | How | Result |
|---|---|---|---|
| `RLIMIT_AS` (M2.2) | the reservation | `mmap` returns `ENOMEM` → Python raises `MemoryError` | traceback, exit 1 |
| `--memory` (cgroup) | a page touch | a memory write has no return value → OOM killer | SIGKILL, exit 137 |

Both limits are enforced by the **kernel**. Python doesn't enforce either one.
`RLIMIT_AS` refuses a *request*, which the program can handle. The cgroup refuses *use*, which it can't.

## Experiment: can the candidate catch it?

```bash
docker run --rm --memory 256m --memory-swap 256m python:3.12-slim python -c "
try:
    b = bytearray(1024**3)
except MemoryError:
    print('caught it', flush=True)
"; echo "exit: $?"
```

- **Result:** no output, exit 137. **Prediction:** "caught it" ✘.
- **Lesson:** nothing ever raises an exception. SIGKILL can't be caught by `try`/`except` or a handler.

## Experiment: who killed it? `OOMKilled`

```bash
# C: OOM
docker run --name oomtest --memory 256m --memory-swap 256m python:3.12-slim python -c "b = bytearray(1024**3)"; echo "exit: $?"
docker inspect --format 'OOMKilled={{.State.OOMKilled}} ExitCode={{.State.ExitCode}}' oomtest

# D: killed by us
docker run -d --name killtest python:3.12-slim sleep 100
docker kill killtest
docker inspect --format 'OOMKilled={{.State.OOMKilled}} ExitCode={{.State.ExitCode}}' killtest

docker rm oomtest killtest
```

- **C:** `OOMKilled=true ExitCode=137`. **D:** `OOMKilled=false ExitCode=137`. All 4 predicted ✔.
- **Lesson:** the exit code is the same for both (and a candidate can even `sys.exit(137)`).
  The engine must use **`OOMKilled`**, which Docker records outside the container, to report
  "memory limit exceeded".
- Side note: bash `echo "\n"` prints a literal `\n`; use `echo -e`.
