# M3 — Docker-isolated execution: experiment notes

M3 experiments are terminal commands, not code, so this folder records them:
the command, your prediction, the actual result and the lesson.
Run everything from the repo root in WSL Ubuntu (`/mnt/d/Codebases/qubrix`).

| File | Topic | Threats |
|---|---|---|
| [01_containers.md](01_containers.md) | Image vs container, `--rm`, exit codes | — |
| [02_mounts_and_user.md](02_mounts_and_user.md) | Read-only mount `:ro`, `--user` | f |
| [03_network.md](03_network.md) | `--network none` | d, e |
| [04_memory.md](04_memory.md) | `--memory`, OOM killer, `OOMKilled` | b |
| [05_cpu.md](05_cpu.md) | `--cpus` throttling vs `RLIMIT_CPU` vs timeout, noisy neighbour | a |

## Threat list (from the F2 threat model)

| | Threat | Defence | Status |
|---|---|---|---|
| a | Runs forever / burns CPU | wall-clock timeout + CPU limit | ✅ timeout (M1/M2), `RLIMIT_CPU` (M2), `--cpus` |
| b | Eats all RAM | memory limit | ✅ `--memory` |
| c | Fills the disk | file-size / disk limit | partly (M2 `RLIMIT_FSIZE`) |
| d | Attacks the internet | no network | ✅ `--network none` |
| e | Attacks the LAN | no network | ✅ `--network none` |
| f | Damages host files | read-only mounts, non-root | ✅ `:ro`, `--user` |
| g | Tampers with results / tests | tests hidden from the submission | M4 |

## Rules learned so far

- Every `docker run` is a fresh container from the same image; use `--rm`.
- `docker run` passes the container's exit code through. 128 + N means signal N killed it (137 = SIGKILL, 143 = SIGTERM).
- Trust what the engine or Docker records (`timed_out`, `OOMKilled`), not the exit code. The candidate chooses its exit code.
