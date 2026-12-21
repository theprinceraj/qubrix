# PROGRESS.md — Qubrix learning & build log

Maintained by the agent at the end of every meaningful session (see `AGENTS.md` §4 Step 8).
Attribution labels (`[SOLO]` `[GUIDED]` `[PAIRED]` `[AGENT]`) and skill levels (0–4) are defined in `AGENTS.md` §0.
**Rule:** skill levels only rise on evidence from the learner's own work. `[AGENT]` work never raises a level.

**Full history** (closed tasks, full ledger, mistakes table, detailed evidence, Sessions 0–18) is in `PROGRESS_ARCHIVE.md`, which is not loaded automatically.
**Keep this file short:** current state, the skill matrix, gaps, the last ~3 sessions and recent ledger rows. Move older entries to the end of the archive.

---

## Current status

| Field | Value |
|---|---|
| Current milestone | **M3 — Docker-isolated execution** (started 2026-12-07) |
| Active task | **M3.3** (in progress): network ✅, memory ✅, CPU ✅; next **Step 8 `--pids-limit`** (fork bomb) |
| Last session | 2026-12-22 |
| Open decisions | Weekly time budget unknown |

## Current assignment: M3.3 sandbox flags vs threats

Experiment notes for all of M3 (commands, predictions, results, lessons): `learning/m3/` (`README.md` has the threat table a–g).

**Network part, 2026-12-10** `[GUIDED]`: outbound `urlopen('http://example.com')` → `200`/exit 0 by default (threat d is open by default); with `--network none` → `socket.gaierror [Errno -3]` wrapped in `URLError`, exit 1 (no prediction written — forgot). Read the chained traceback with the agent: DNS (`getaddrinfo`) fails first. Direct IP `socket.create_connection(('1.1.1.1', 80))` → `OSError [Errno 101] Network is unreachable`, instant, exit 1: predicted fail ✔, instant ✔, exit 1 ✔, but the reason ("no permissions") was wrong → corrected: no route (only `lo`), no packet sent, so ENETUNREACH ≠ EACCES/EPERM, and instant ≠ firewall-drop hang. `socket.if_nameindex()` → `lo`+`eth0` by default vs only `lo` with `--network none`; predictions swapped between the runs and confused interfaces with IPs/`0.0.0.0` → corrected. Explain-back ✔: `127.0.0.1` still works inside the container via its own `lo`. Threats d/e → `--network none` ✔.

**Memory part, 2026-12-21** `[GUIDED]` (threat b): `bytearray(1024**3)` → no limit: `allocated`, exit 0 (predicted ✔); `--memory 256m --memory-swap 256m` → no output, exit 137. Predicted no output + signal ✔, but SIGTERM/143 via "Docker sends SIGTERM then SIGKILL" ✘ → corrected: the kernel OOM killer sends SIGKILL directly (no grace); `docker stop` is the SIGTERM path. Slips: wrote 127 + 15; thought Python cleans up on SIGTERM by default (it's `SIG_DFL`, no cleanup). Why `RLIMIT_AS` ≠ cgroup: first answer "Python enforces rlimit, kernel enforces cgroup" ✘ → corrected: both are kernel; `RLIMIT_AS` refuses the `mmap` *request* (error return → `MemoryError`), the cgroup refuses at *page touch* (no return value → OOM kill). Predicted `try/except MemoryError` would catch it ✘; ran it → 137, no output; explained it correctly (nothing raises). `docker inspect` `OOMKilled` true (OOM) vs false (`docker kill`), both exit 137: all 4 predicted ✔. Explained (after one prompt for the "why") that the exit code can't tell them apart, so the engine trusts `OOMKilled`. Agent added: the candidate can also `sys.exit(137)`.

**CPU part, 2026-12-22** `[GUIDED]` (threat a): same loop without/with `--cpus 0.5` → `2.0s` vs `3.9s`, both exit 0. All predicted ✔, including "about double" (wording fix: 50 ms CPU per 100 ms of *real* time). Explain-back: `while True: pass` under `--cpus` alone never exits ✔, but first reason blamed the missing memory limit ✘ → corrected: throttling limits the rate and never signals. Needed a reminder of M2.2; then found `SIGXCPU` via `kill -l 24` and explained `--cpus` (rate) vs `RLIMIT_CPU` (total) ✔. Noisy neighbour: answered "overwhelm the server", one prompt → "Y's run slows down and times out, unfair failure" ✔. Agent added: benchmark results then depend on co-scheduled jobs.

**Remaining in M3:** `--pids-limit` (fork bomb), total disk quota (threat c), a Dockerfile for the sandbox image, and moving `run_file` from a local `Popen` to `docker run` with all flags (Category A, learner implements).

---

## Product definition

> **CONFIRMED 2026-11-21 — a coding-agent benchmarking platform.**

Qubrix is a sandboxed code-execution and evaluation platform for benchmarking coding agents: you submit code (written by a human or an LLM) plus a set of tests; Qubrix runs it safely in isolation with time and memory limits, and reports which tests passed. On top of that it computes benchmark metrics (e.g. pass@k) to compare how well different AI models or coding agents solve programming problems.

## Milestone roadmap

Proposed by the agent on 2026-11-01 and followed since.

| # | Milestone | Main learning areas | Status |
|---|---|---|---|
| M0 | Project setup, baseline assessment, product scope | — | ✅ |
| F1 | Python foundations | Python | ✅ 2026-11-05 |
| F2 | Linux foundations in WSL Ubuntu | Linux | ✅ 2026-11-15 |
| F3 | Python for tooling (venv, type hints, pytest) | Python, testing | Folded into M1 |
| M1 | Local Python execution engine (`subprocess`, timeouts, output capture, exit codes) | Python, processes | ✅ 2026-11-21 |
| M2 | Resource limits & process termination (rlimits, process groups, SIGTERM → SIGKILL) | Linux, systems | ✅ 2026-12-07 |
| M3 | Docker-isolated execution (images, Dockerfile, sandbox flags, limits) + threat model | Docker, security | **In progress** |
| M4 | Test runner: run a solution against test cases, pass/fail per case | Pytest, testing | Not started |
| M5 | Job queue & worker architecture (async, concurrency, retries) | Async, workers, queues | Not started |
| M6 | API & persistence for submissions and results | API, DB (Category B) | Not started |
| M7 | Evaluation pipeline: datasets, LLM-generated code, pass@k | AI evaluation | Not started |
| M8 | Coding-agent benchmarking, observability, deployment | Benchmarks, infra | Not started |

## Environment

Windows 11 + WSL2 Ubuntu (default distro, user `theprinceraj`), Windows Python 3.14.7, Docker Desktop 29.2.1 with WSL integration, Git on branch `main`. Run Linux/Docker work from `/mnt/d/Codebases/qubrix` in Ubuntu.

---

## Skill matrix

Levels: `0 Not started` · `1 Introduced` · `2 Practised` · `3 Independent` · `4 Can defend`. Detailed evidence up to 2026-12-21 is in `PROGRESS_ARCHIVE.md`.

### 1. Python engineering
| Skill | Level | Key evidence · Gaps |
|---|---|---|
| Fundamentals & advanced concepts | 2 | F1: collections, functions as values, return vs print, tuple/dict returns, no block scope `[GUIDED]`. Gaps: dict unpacking gives keys; set vs dict literal |
| Type hints & clean code | 0 | — |
| Async programming | 0 | — |
| Processes, subprocesses & concurrency | 2 | M1–M2: `subprocess.run` → `Popen`, `start_new_session`, `killpg`, `communicate(timeout=)`, `-9` vs `137` `[GUIDED]`. Gaps: async/concurrency |
| Error handling & logging | 2 | F1: specific `except`, `raise ... from e`, detector raises / caller decides, `logging` levels rule `[GUIDED]`. Gaps: lazy `%s` logging |
| Packaging & dependency management | 0 | — |
| Testing & debugging | 2 | M1–M2: pytest tests with monotonic bounds, key-set asserts, startup-race guard; 13/13 suite `[GUIDED]`. Gaps: fixtures, parametrize, conftest; no solo debugging yet |

### 2. Linux & systems engineering
| Skill | Level | Key evidence · Gaps |
|---|---|---|
| Filesystem & permissions | 2 | F2: `ls -l`, octal/symbolic `chmod`, umask, `/mnt/d` = `777` `[GUIDED]`. Gaps: `u`/`o` mix-up recurs; needs the octal chart |
| Processes & signals | 2 | F2: `ps`, `kill`, 128 + N; `f2_ignore_term.py`; M2.3 SIGTERM handler, `SIG_IGN`/`SIG_DFL` are handler values; M3: OOM killer sends SIGKILL with no grace `[GUIDED]`. Gaps: `$?` per shell/last command |
| Streams (stdout/stderr) | 2 | F2 redirects; M1 pipe capture; `flush=True` lost on SIGKILL `[GUIDED]` |
| Memory & resource management | 2 | M2.2 rlimits (CPU/AS/FSIZE); M3.3 cgroup `--memory`: reserve vs touch, OOM kill, `OOMKilled`; `--cpus` throttling vs `RLIMIT_CPU` total `[GUIDED]`. Gaps: total disk quota |
| Networking & ports | 1 | M3.3: namespaces, interface vs IP, `0.0.0.0`, DNS → connect, ENETUNREACH. Ports/listening not practised |
| SSH | 0 | — |
| Shell commands & Bash scripting | 2 | F2: `args.sh`, `run.sh` (usage + exit 2, forwards status), quoting, `VAR=x cmd`, shebang `[GUIDED]`. Gaps: loops, pipes, functions |
| System-level debugging | 1 | SIGXFSZ disposition via `signal.getsignal`. Gaps: `strace`, `dmesg`, process trees |

### 3. Docker & infrastructure
| Skill | Level | Key evidence · Gaps |
|---|---|---|
| Images & containers | 1 | M3.1: image vs container from experiment; `--rm`, `ps -a`, `cp`, `rm`, `inspect` `[GUIDED]` |
| Dockerfiles | 0 | — |
| Volumes & networking | 1 | M3.2 `:ro` bind mount; M3.3 `--network none` `[GUIDED]` |
| Docker Compose | 0 | — |
| Container security | 1 | M3.2: root by default, `--user 65534:65534`, EROFS vs EACCES `[GUIDED]` |
| Resource restrictions | 1 | M3.3 `--memory`/`--memory-swap`, OOM → 137, `OOMKilled` vs `docker kill` (predicted 4/4); `--cpus 0.5` doubled runtime (predicted) `[GUIDED]`. Gaps: `--pids-limit`, disk |
| Execution isolation | 1 | M2.2 temp cwd; M3 `:ro`, `--user`, `--network none`. Docker not yet wired into the engine |

### 4. Code execution infrastructure
| Skill | Level | Key evidence · Gaps |
|---|---|---|
| Process creation & lifecycle | 2 | M2.1 process groups, orphan reproduced and fixed; M2.3 SIGTERM → grace → SIGKILL `[GUIDED]`. Gaps: PID namespace (M3) |
| Safe execution of untrusted code | 1 | F2 threat model a–g; M3 flags mapped to threats. Gaps: hidden tests, in-process tampering (M4) |
| Execution timeouts | 2 | M1.2 wall-clock timeout; M2.1 group kill; M2.3 grace + `forced_exit`; `timed_out` primary over exit code `[GUIDED]` |
| Resource limits | 2 | M2.2 rlimits via `preexec_fn`; M3.3 cgroup memory `[GUIDED]`. Gaps: per-problem limits (M4), PID limits |
| Output capture | 2 | M1 pipes, `str` normalization on timeout `[GUIDED]`. Gaps: large output |
| Worker architecture | 0 | — |
| Job queues | 0 | — |
| Failure handling | 1 | Candidate failure = result, escaped exception = engine failure; trust engine/Docker records (`timed_out`, `OOMKilled`). Gaps: retries, worker crash recovery (M5) |

### 5. Testing & AI evaluation
| Skill | Level | Key evidence · Gaps |
|---|---|---|
| Pytest | 2 | M1–M2 suite, 13 tests `[GUIDED]`. Gaps: fixtures, parametrize, conftest, markers |
| Test case generation | 0 | — |
| Functional correctness | 0 | — |
| Benchmark design | 0 | — |
| Evaluation datasets | 0 | — |
| LLM-generated code evaluation | 0 | — |
| Pass@k & related metrics | 0 | — |
| Coding-agent benchmarking | 0 | — |

---

## Remaining gaps / focus areas

*Updated 2026-12-22.*
- **Habits:** predictions are now usually written first (sometimes forgotten). Still answers "why" with the effect or a general rule; one prompt usually fixes it. Defaults to "permission denied" as the explanation for any failure (EROFS in M3.2, ENETUNREACH in M3.3).
- **Linux:** `u`/`o` confusion in `chmod`; `$?` is per shell and per last command.
- **Bash:** has written `args.sh` and `run.sh`; not yet loops, pipes or functions.
- **M3 leftovers:** `--pids-limit`, total disk quota (threat c), Dockerfile, wiring Docker into `run_file`.
- **M4 carry-over:** tests invisible to the submission (threat g), in-process tampering, per-problem limits.
- **Not started:** type hints, async, packaging, SSH, Compose, AI evaluation.

---

## Implementation ledger (recent)

Older rows: `PROGRESS_ARCHIVE.md`.

| Date | Item | Category (A/B/C) | Attribution | Notes |
|---|---|---|---|---|
| 2026-12-21 | `learning/m3/` notes: `README.md` (index + threat table), `01_containers.md` … `04_memory.md` | C | `[AGENT]` | Learner asked for one file per topic. Records the M3.1–M3.3 experiments, which the learner ran |
| 2026-12-21 | `AGENTS.md` condensed (386 → 69 lines), new §5 Working preferences; `PROGRESS.md` trimmed, history moved to `PROGRESS_ARCHIVE.md` | C | `[AGENT]` | Learner requested both cleanups |

---

## Session log (last 3)

Older sessions: `PROGRESS_ARCHIVE.md`.

### 2026-12-22 — Session 19: M3.3 CPU limits
- **Done:** Step 7 `--cpus` (see Current assignment); notes in `learning/m3/05_cpu.md`.
- **Predictions:** all written first; 4/4 outcomes right. Reasons: once mixed in memory for a CPU question; didn't remember M2.2 `RLIMIT_CPU` until shown the code.
- **Habit:** first "why" answer was the general effect; one prompt got the concrete mechanism.
- **Next:** Step 8 `--pids-limit` (fork bomb).

### 2026-12-21 — Session 18: M3.3 memory limits, docs cleanup
- **Milestone:** M3. Back after a 4-day break; needed a recap of M1–M3 and the threat list a–g (given as a table).
- **Done:** memory part of M3.3 (see Current assignment). Agent wrote the `learning/m3/` notes and cleaned up `AGENTS.md` and `PROGRESS.md` on request.
- **Predictions:** all written before running. Right 9 of 12; wrong: SIGTERM vs OOM SIGKILL, rlimit "enforced by Python", `try/except` catching an OOM kill.
- **Habit:** gave the "what" without the "why" once; one prompt fixed it.
- **Next:** Step 7 `--cpus` (assigned, predictions pending), then `--pids-limit`.

### 2026-12-10 — Session 17: M3.3 network isolation
- **Done:** recap of M3.1/M3.2 on request; network part of M3.3.
- **Predictions:** step 1 skipped (learner noticed); step 2: 3/3 outcomes right, reason wrong (permission vs no route); step 3: swapped runs; step 4 explain-back right.
- **Mistakes:** "permission denied" as the default explanation (second time after EROFS vs EACCES); interface vs IP confusion.
