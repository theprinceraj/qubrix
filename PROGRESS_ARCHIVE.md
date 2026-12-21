# PROGRESS_ARCHIVE.md — Qubrix full history (snapshot 2026-12-21)

**Not loaded automatically.** This is the complete `PROGRESS.md` as it stood on 2026-12-21, before it was trimmed.
It holds every closed task, the full implementation ledger, the mistakes table, the detailed skill-matrix evidence and all session logs (Sessions 0–18).
Current state lives in `PROGRESS.md`. When `PROGRESS.md` grows again, move its old sessions and ledger rows to the end of this file.

Originally maintained by the agent at the end of every meaningful session (see `AGENTS.md` §4 Step 8).
Attribution labels (`[SOLO]` `[GUIDED]` `[PAIRED]` `[AGENT]`) and skill levels (0–4) are defined in `AGENTS.md` §0.
**Rule:** skill levels only rise on evidence from the learner's own work. `[AGENT]` work never raises a level.

---

## Current status

| Field | Value |
|---|---|
| Current milestone | **M3 — Docker-isolated execution** (started 2026-12-07). M2 ✅ 2026-12-07 (started 2026-11-21). M1 ✅ 2026-11-21, F1 ✅ 2026-11-05, F2 ✅ 2026-11-15, F3 folded into M1 |
| Active task | **M3.3** (in progress) — network ✅, memory ✅; next: **Step 7 `--cpus`** (throttles, doesn't kill → wall-clock timeout still needed), then `--pids-limit` |
| Parallel task | none. Ubuntu installed and set as default WSL distro (verified) |
| Last session | 2026-12-21 |
| Open decisions | Product definition ✅ confirmed 2026-11-21: benchmark coding agents. Weekly time budget still unknown |

## Current assignment

**Pace change 2026-11-15 (learner request: "increase speed"):** one combined task per step instead of many micro-steps; one prediction block per task (not per command); shorter explanations; F2 closes with this task, F3 (venv, type hints, pytest) is folded into M1 just-in-time. Next after `run.sh`: **M1 — Python runner with `subprocess`**.

**M2.1 ✅ 2026-11-21** `[GUIDED]`: `run_file` rewritten with `Popen` + `start_new_session=True` + `os.killpg(p.pid, SIGKILL)` on timeout, second `communicate()` to drain/reap and recover partial output; `ProcessLookupError` ignored. `learning/m2/samples/spawner.py` + `test_no_orphan_after_timeout` reproduce the orphan (marker written after the parent is killed) and pass after the fix. Full suite 8/8 green (6.77s). Review fixes: `obj` leftover, normal path returned `p.stdout`/`p.stderr` (closed pipe objects) instead of `out`/`err`, timeout branch used `e.stdout` instead of the second `communicate()` output. Understanding: `p.pid` is the PGID because `setsid()` makes the child a session leader; `getpgid(p.pid)` is riskier (live lookup fails if the direct child exited; PID-reuse race). Follow-up answered correctly, including the `start_new_session=True` condition.

**M2.2 ✅ 2026-11-21** `[GUIDED]`: rlimits via `preexec_fn` — `RLIMIT_CPU` (soft 1s / hard 2s), `RLIMIT_AS` 256 MB, `RLIMIT_FSIZE` 1 MB; each run gets a fresh `TemporaryDirectory` as `cwd`, so partial files are auto-cleaned. Samples `cpu_burn.py`, `memory_hog.py`, `big_file.py`; tests assert `-24` (`SIGXCPU`), exit 1 + `MemoryError`, exit 1 + `File too large`. Full suite 11/11 (9.20s). Prediction correction: FSIZE is not `-25` because CPython ignores `SIGXFSZ` (`getsignal == 1`); `write` returns `EFBIG` → `OSError` → exit 1. `SIGXCPU` is default, so `-24`. `preexec_fn` caveat: not thread-safe. Limits are hardcoded; per-problem config in M4. Temp cwd isolates relative writes only; absolute paths and total disk are still open (M3).

**M2.3 assignment 2026-11-21:** replace the immediate SIGKILL on timeout with SIGTERM → grace (e.g. 0.5s) → SIGKILL. On timeout: `os.killpg(p.pid, SIGTERM)`, then `p.communicate(timeout=grace)`; if it exits, keep `timed_out=True`; if `TimeoutExpired`, `os.killpg(SIGKILL)` and `p.communicate()` again. Samples: `graceful.py` (catches SIGTERM, writes a line, exits 0) and `stubborn.py` (ignores SIGTERM, loops). Tests: graceful output captured, `timed_out=True`, elapsed < timeout+grace+slack; stubborn killed after grace, `timed_out=True`, record that SIGKILL was needed. Decide the result fields (`killed`/`signal`/`termination`) and justify. Predictions first: what happens when a timed-out child exits 0 during grace, and what `p.communicate(timeout=grace)` raises when SIGTERM is ignored.

**M3.3 progress 2026-12-10** `[GUIDED]` (network part): outbound `urlopen('http://example.com')` → `200`/exit 0 by default (threat d is open by default); with `--network none` → `socket.gaierror [Errno -3]` wrapped in `URLError`, exit 1 (no prediction written — forgot). Read the chained traceback with the agent: DNS (`getaddrinfo`) fails first. Direct IP `socket.create_connection(('1.1.1.1', 80))` → `OSError [Errno 101] Network is unreachable`, instant, exit 1: predicted fail ✔, instant ✔, exit 1 ✔, but the reason ("no permissions") was wrong → corrected: no route (only `lo`), no packet sent, so ENETUNREACH ≠ EACCES/EPERM, and instant ≠ firewall-drop hang. `socket.if_nameindex()` → `lo`+`eth0` by default vs only `lo` with `--network none`; predictions swapped between the runs (learner confirmed the mix-up) and confused interfaces with IPs/`0.0.0.0` → corrected (interface vs address, `0.0.0.0` = bind wildcard, `eth0` = veth to the Docker bridge + NAT). Explain-back ✔: `127.0.0.1` still works inside the container via `lo`; agent added that the container's `lo` is not the host's. Threats d/e → `--network none` ✔.

**M3.3 progress 2026-12-21** `[GUIDED]` (memory part, threat b): `bytearray(1024**3)` → no limit: `allocated`, exit 0 (predicted ✔); `--memory 256m --memory-swap 256m` → no output, exit 137. Predicted no output + signal ✔, but SIGTERM/143 via "Docker sends SIGTERM then SIGKILL" ✘ → corrected: the kernel OOM killer sends SIGKILL directly (no grace); `docker stop` is the SIGTERM path. Slips: wrote 127 + 15; thought Python cleans up on SIGTERM by default (it's `SIG_DFL`, no cleanup). Why `RLIMIT_AS` ≠ cgroup: first answer "Python enforces rlimit, kernel enforces cgroup" ✘ → corrected: both are kernel; `RLIMIT_AS` refuses the `mmap` *request* (error return → `MemoryError`), the cgroup refuses at *page touch* (no return value → OOM kill). Predicted `try/except MemoryError` would catch it ✘; ran it → 137, no output; explained it correctly (nothing raises). Step 6: `docker inspect` `OOMKilled` true (OOM) vs false (`docker kill`), both exit 137. All 4 predicted right. Explained (with one prompt for the "why") that the exit code can't tell them apart, so the engine trusts `OOMKilled`. Agent added: the candidate can also `sys.exit(137)`.

**M3.2 ✅ 2026-12-07** `[GUIDED]`: ran `three.py` from a read-only bind mount (`-v "$PWD/learning/m1/samples:/code:ro"`), predicted `exit: 3` with the reason (written first ✔); `docker run` passes the container's exit code through. Write attack on the `:ro` mount → `OSError: [Errno 30] Read-only file system`, exit 1, no file on the host (learner predicted exit 1 + no file; guessed "permission error", corrected to EROFS vs EACCES). `id` → container runs as **root** by default (learner guessed non-root ✘). `--user 65534:65534` → `nobody`; `touch /etc/evil` → `Permission denied` (predicted with the right reason) vs root → exit 0 (predicted). Correction: that `/etc` is the container's (image + writable layer), not the host's. Takeaway: `:ro` holds even against root; `--user` stops writes to system paths.

**M3.1 ✅ 2026-12-07** `[GUIDED]`: Docker Desktop WSL integration enabled. Ran `python:3.12-slim` twice: a file written in one container is missing in the next. Learner explained it in their own words (each `docker run` = a new container from the same image). Agent added: writes go into that container's writable layer, and the image never changes. Without `--rm`, a stopped `first` container kept its layer; `docker cp` got the file back; `docker rm` cleaned up. Their own `docker ps -a` showed 30 leftover containers → Qubrix uses `--rm`. Exit codes: swapped 137/143 at first (a guess), then derived both from 128 + signal number (9 = SIGKILL, 15 = SIGTERM) and linked 143 to a clean SIGTERM shutdown. Agent linked `docker stop` (SIGTERM, 10s, SIGKILL) to M2.3. Habit: ran the commands before writing a prediction 3× this session.

**M2.3 progress 2026-12-07** `[GUIDED]`: `runner.py` sends SIGTERM → `communicate(timeout=grace)` → SIGKILL + `forced_exit=True` on `TimeoutExpired`; `ENGINE_GRACE` 5 → 0.5 after review; `forced_exit` now on both return paths (key-set test updated). Samples `stubborn.py` (no-op SIGTERM handler + `time.sleep(999)`) and `graceful.py` (handler prints, `sys.exit(0)`, `time.sleep(99)`). Tests `test_stubborn_needs_sigkill` (forced, 2.5–3.5s) and `test_add_graceful_exit_on_sigterm` (not forced, `"Got SIGTERM"` in stdout, <2.5s). Full suite 13/13 (13.01s). Fixed along the way: `signal.signal(signal.SIG_IGN, handler)` put a handler on signal 1 (SIGHUP), not SIGTERM; busy loops let `RLIMIT_CPU` (SIGXCPU) kill the samples before the timeout logic ran → switched to `sleep`; agent found a startup race (Python from `/mnt/d` takes ~0.6s to start, so an early SIGTERM arrives before the handler exists → -15) → tests use `timeout=2`. **Result fields decided (same session):** timeout path returns the real `p.returncode` instead of the `124` sentinel (supersedes M1.2); `timed_out` is primary because the candidate chooses its exit code and the engine records `timed_out`. Learner explained it: a grader reading only `returncode == 0` would wrongly pass a timed-out graceful run. Tests pin `-9` (stubborn) and `0` (graceful). **Startup race closed:** `stubborn.py` prints `"SIGTERM handler in place"` right after `signal.signal(...)`, and the test asserts it, so a SIGTERM that arrives too early fails loudly instead of flakily. The first version had no `flush=True`; the test caught it (empty stdout: the pipe buffer was lost on SIGKILL). Learner fixed it and recalled the M1 `flush` lesson (slightly imprecise: "wait for program to end" → buffer is written when full, on flush, or on *normal* exit, which SIGKILL skips). 13/13. **M2.3 ✅.** Learner was overwhelmed by a 4-issue review; switched to one step per message, which worked.

**M1.3 ✅ 2026-11-21** `[GUIDED]`: `test_missing_file` in `learning/m1/test_runner.py` — missing path returns a normal result dict (exact key set, `timed_out=False`, `returncode=2`, empty stdout, filename + `No such file or directory` in stderr); `runner.py` unchanged (no pre-check). Predictions: expected a raised exception (`ValueError`) and returncode 1; actual: no exception, the child Python exits 2 with its own CLI message. Follow-up: `check=True` → `CalledProcessError`; `FileNotFoundError` needs a missing *executable*. Suite 7/7 green (2.67s). Mistake: ran the experiment by hardcoding `"missing.py"` in `runner.py`, breaking all tests; restored. Also noticed `test_badbytes_does_not_crash_engine` passed while the engine ran the wrong file (weak assertion).

**Timeout boundedness test ✅ 2026-11-21** `[GUIDED]`: `test_loop_is_bounded` in `learning/m1/test_runner.py` measures `time.monotonic()` around `run_file(loop.py, timeout=1)` and asserts `timed_out`, `"started"` in stdout, `elapsed < 2`. Full suite 6/6 green (9.03s); loop case: `timed_out=True`, stdout `"started\n"`, elapsed 1.04s. Learner's answer on `time.monotonic()` vs `time.time()` was correct (no epoch reference, immune to clock updates); Python docs confirmed: "a clock that cannot go backwards ... not affected by system clock updates".

**M1.2 ✅ 2026-11-16** `[GUIDED]`: `run_file(path, timeout)` in `learning/m1/runner.py` catches only `subprocess.TimeoutExpired`, returns `returncode/stdout/stderr/timed_out`. Samples added: `learning/m1/samples/loop.py` (`print("started", flush=True); while True: pass`) and `learning/m1/samples/sleep.py`. Timeout path normalizes output to `str` (decodes bytes, empty stream → `""`) so partial stdout (`"started\n"`) is preserved and types match normal runs. `returncode` on timeout set to `124` (engine sentinel, conventional) with `timed_out` as the primary signal. `__main__` runs 5 cases (`crash, ok, three, loop, sleep`) with `timeout=2`; `time` ~4.3s real. Learner implemented; agent reviewed (spec gaps: extra missing-file pre-check, bytes/None on timeout, consistency). Understanding check: broad `except` can hide engine bugs; checking only `returncode==124` can misclassify a program that exits 124. Minor open point: prediction 1 overstated "SIGKILL right away" without a precise doc quote for `subprocess.run` timeout behavior.

**M1.1 ✅ 2026-11-16** `[GUIDED]`: `learning/m1/runner.py` `run_file(path)` → dict `returncode`/`stdout`/`stderr` via `subprocess.run([sys.executable, path], capture_output=True, text=True, check=False)`. Needed the task split into two steps and a clarification that inherited stdout/stderr went straight to the terminal. Predictions (0/3/1, traceback in stderr) all right. First version built the dict in the caller; moved it into `run_file` after the interface argument. Ran the `check=True` experiment (loop dies at `crash.py`, other files never run). "Why" took two prompts: first a general rule ("useful if we want the engine to fail"), then "our engine failed because it didn't check other codes" (the consequence). Agent revealed the rule: the candidate's failure is a result, not an engine error (hint level 5).

**F2 closed 2026-11-15** with `~/f2/run.sh` `[GUIDED]`: usage on stderr + exit 2, `python3 "$1"`, `status=$?`, prints and forwards the status. Predictions for crash (1) and three (3) written before running, both right.

## Assignment history (F1, closed 2026-11-05)

**F1.3 — Exceptions** (Category A, learner implements).
- Pre-check done by experiment in `learning/f1_break.py`. Learner classified: `"inputs"` typo / `"input": 5` / missing `"expected"` are the test's fault; `div` by 0 is the function's fault. Reads tracebacks bottom-up with guidance.
- **F1.3a ✅ 2026-11-02:** `try` wraps only `func(a, b)`. Prints `Test 1: ERROR - ZeroDivisionError: division by zero`, then `continue`, so later tests still run. Needed hint level 4 for `type(e).__name__` / `{e}`. Nit: uses `e.__str__()` where `{e}` is idiomatic.
- **F1.3b ✅ 2026-11-02:** a second `try` reads `input` and `expected` *before* calling `func`, and prints `BAD TEST - <Type>: <msg>`, then `continue`. Renamed `res` to `expected` (one variable, one meaning). Learned that Python has no block scope (compared it to JS `var` vs `let`). Experiment without `continue` showed a broken test graded with leftover values from the previous test, which gave a false PASS (`2/2 passed`). Learner explained it in their own words: the failed assignment never happened, so the old values stayed.
- **F1.3c ✅ 2026-11-04:** `run_tests` counts passes/fails/errors/bad_tests separately and returns a dict. Test data now hits every status (missing key, misspelled key, 3 inputs, string instead of list, crashing `"hello" + 5`). First caller unpacked `.values()` positionally, which threw away the dict's safety; learner explained that reordering keys would silently swap counts ("worse for code that judges code") and switched to key access. Added `assert sum(result.values()) == total`. Learner explained why summing the dict covers future statuses automatically. Deliberate-break test of the assert: learner says it was done; **agent did not see the output**.
- **F1 logging ✅ 2026-11-05** `[GUIDED]`: `logging` replaces `print` in `f1_loop.py` and `f1_functions.py`. Level rule the learner set: INFO = nothing to fix (LOADED, PASS, FAIL, candidate crash); WARNING = run carried on, something looks off (sort signature skip); ERROR = someone must fix the dataset (BAD TEST, broken.json). Learner first put BAD TEST at WARNING, then reversed it after the "does someone need to fix the dataset?" test. Learner's explanation of `__name__` was partly right: it's a string, and loggers without dots are children of the root logger, which `basicConfig` configures. Learner found the per-case lines still used `print` and moved them to the logger. Still open (not required): lazy `%s` formatting in logger calls.
- **F1 control flow ✅ 2026-11-05** `[SOLO]` (prediction without hints; `for`/`else` after `break`, `while`). **F1 data types ✅ 2026-11-05** (after one wrong prediction, `len({1,1,2})` = 2; duplicate dict keys overwrite silently, and a duplicate key inside one test case would go unnoticed by the loader).
- **F1.5b ✅ 2026-11-04** `[GUIDED]`: dataset-to-function mapping derived from the file name (`add_tests.json` → `add`). Chose derivation for this project; explicit mapping (JSON) reserved for outside callers. Learner's checks, in order: name in module → function type → exactly two parameters (via `inspect.signature`), each with a `SKIPPED` line and `continue`. Totals accumulate from `run_tests` results only; cases of skipped files are not counted. Learner found the `getattr`-before-check bug themselves in the process (twice). Limit noted: names split on the first `_`, so `run_tests` can never be reached from a dataset file. `sort_tests.json` kept as a deliberate fixture.
- **F1.5a ✅ 2026-11-04** `[GUIDED]`: `learning/f1_loop.py` loops over `data/*.json` with `Path.glob`, calls `load_tests`, catches the loader's documented exceptions in the loop and prints `SKIPPED <file>: <msg>` / `LOADED <file>: n cases`. Learner's reasoning: the loop owns the skip-or-stop policy; the loader only reports. Learner noticed glob order is alphabetical on Windows and that it doesn't matter since each line names its file. Added `if __name__ == "__main__":` guard in `f1_functions.py` so importing doesn't run the suites. First attempt had `"main"` (missing underscores): the guard silently never fired. Caught by the agent and fixed by the learner. Kept `broken.json` as a deliberate fixture and multiply's inline list as a second, comparable style.
- **F1.4 ✅ 2026-11-04** `[GUIDED]`: `load_tests(path)` loads JSON via `with open(..., encoding="utf-8")` and `json.load`. Path built from `Path(__file__).parent` so it works from any folder. Three failure modes: missing file → `FileNotFoundError` with path; invalid JSON → `ValueError` naming the file, chained `from e` (decoder message has line/column but no filename); wrong shape → `TypeError`. Learner's design: loader raises, caller's loop decides; initially wrapped with a broad `except Exception` + `isinstance`, corrected to specific `except` clauses. Learner's explain-back on the wrapping: the constructor signature is a side issue, the real reason is the missing filename. Fixture-restore error in agent's test harness was caught and fixed (fixture re-synced from git).
- **F1.3d ✅ 2026-11-04:** empty suite raises `ValueError("This test dataset is empty")` at the top of `run_tests`. Learner chose raise-inside over a caller warning; when challenged with "file #37 of 50 is empty", argued that the caller's loop should handle the exception. That's the right principle: the detector reports, the caller sets the policy. Pasted the exact traceback this time. Nit: `if total < 1` → `if not tests` (left as is). Explain-back closed 2026-11-05: validate before the loop because the check guards against wasted setup work (containers, resources in M1–M3) and against an empty dataset that signals a wrong path or broken export, which must not show as a clean run.

**F1.2 — Functions: a reusable `run_tests(func, tests)`** (Category A, learner implements)
- File: `learning/f1_functions.py` (new; keep F1.1 file as a record).
- `run_tests(func, tests)` runs every case, prints the per-case PASS/FAIL line, **returns** the pass count. The caller prints the summary.
- `run_tests` must not mention `add` anywhere. Prove reuse: add `multiply(a, b)` with its own 3 tests (one wrong) and run both through the same `run_tests`.
- snake_case names (PEP 8). No AI-written code. Docs: tutorial "Defining Functions" https://docs.python.org/3/tutorial/controlflow.html#defining-functions
- Pre-check questions: (1) `run_tests(add, tests)` vs `run_tests(add(), tests)`; (2) what does a function without `return` return?
- Acceptance: both suites run, output correct, summaries correct; learner can explain why returning beats printing inside `run_tests`.
- **Status 2026-11-02: ✅ closed.** Code correct. snake_case rename done. Explain-back is good: return lets the caller save to a DB, send to a client or build a report. Learner said a tuple is simpler but a dict is safer against positional mistakes when the return shape changes. Correctly predicted `run_tests(add, [])` → `(0, 0)`. File layout is now definitions, then data, then script code.

**F1.1 — Lists vs dictionaries** ✅ closed 2026-11-02
- File: `learning/f1_collections.py`, run with `python learning/f1_collections.py`
- Store 3 test cases for an `add(a, b)` function as a **list of dicts**, each with keys `"input"` (a list of two numbers) and `"expected"`.
- Write `add(a, b)`. Loop over the test cases, call `add` with each input, print `PASS` or `FAIL` per case, then print a summary like `2/3 passed`.
- Make one test case deliberately wrong so you see a FAIL.
- No AI-written code. Docs: <https://docs.python.org/3/tutorial/datastructures.html> (sections 5.1 and 5.5).
- Acceptance: runs without errors; output shows per-case results and correct summary; learner can explain why each test case is a dict and the collection of them is a list.
- **Status 2026-11-02:** base task done and working (`2/3 passed`).
- **F1.1b follow-up (✅ closed 2026-11-02, see Session 2):** for each case, print its number, input, expected and actual value (`case 2: FAIL input=[4, 3] expected=9 got=7`). Call `add` only once per case. Docs: `enumerate`, https://docs.python.org/3/library/functions.html#enumerate. Also answer the explain-back questions: (a) a test dict is missing `"expected"`; (b) `"input": [1, 2, 3]`.

---

## Environment (checked 2026-11-01)

| Tool | Status |
|---|---|
| Windows Python | 3.14.7 installed |
| Docker | Docker Desktop 29.2.1 installed |
| Git | 2.53.0 installed; project is a git repo (branch `main`) |
| WSL2 | WSL 2.6.3. **Ubuntu installed 2026-11-02** (user `theprinceraj`). Set as default by learner (verified with `wsl -l -v`) |

---

## Product definition

> **CONFIRMED 2026-11-21 — learner chose to build a coding-agent benchmarking platform.**

Qubrix is a sandboxed code-execution and evaluation platform for benchmarking coding agents: you submit code (written by a human or an LLM) plus a set of tests; Qubrix runs it safely in isolation with time and memory limits, and reports which tests passed. On top of that it computes benchmark metrics (e.g. pass@k) to compare how well different AI models or coding agents solve programming problems.

---

## Milestone roadmap

> **DRAFT — proposed by the agent, not yet agreed.** Revised 2026-11-01 after baseline: foundations track added before M1.

| # | Milestone | Main learning areas | Status |
|---|---|---|---|
| M0 | Project setup, baseline assessment, product scope | — | Mostly done |
| F1 | Python foundations: data types, collections, functions, control flow, files, exceptions — all applied to tiny Qubrix-flavoured exercises | Python | **Finished 2026-11-05** |
| F2 | Linux foundations in WSL Ubuntu: shell, filesystem, permissions, processes | Linux | **✅ 2026-11-15** |
| F3 | Python for tooling: modules, virtual envs, type hints, first pytest tests | Python, testing | Folded into M1 ✅ |
| M1 | Local Python execution engine (`subprocess`, timeouts, output capture, exit codes) | Python, processes, signals | **✅ 2026-11-21** |
| M2 | Resource limits & process termination on Linux (rlimits, process groups, kill semantics) | Linux, systems | **✅ 2026-12-07** |
| M3 | Docker-isolated execution (images vs containers, Dockerfile, sandbox flags, no-network, limits) + threat model | Docker, security | **In progress** (2026-12-07) |
| M4 | Test runner: execute a solution against test cases, report pass/fail per case | Pytest, testing | Not started |
| M5 | Job queue & worker architecture (async, concurrency, failure handling, retries) | Async, workers, queues | Not started |
| M6 | API & persistence for submissions and results | API, DB (Category B) | Not started |
| M7 | Evaluation pipeline: datasets, LLM-generated code, pass@k | AI evaluation | Not started |
| M8 | Coding-agent benchmarking, observability, deployment | Benchmarks, infra | Not started |

---

## Skill matrix

Levels: `0 Not started` · `1 Introduced` · `2 Practised` · `3 Independent` · `4 Can defend`
Baseline set 2026-11-01 from learner self-report (Session 1).

### 1. Python engineering
| Skill | Level | Evidence |
|---|---|---|
| Fundamentals & advanced concepts | 2 | 2026-11-02: F1.2 functions as values, return vs print, tuple return `[GUIDED]`. Gaps: set vs dict literal, dict unpacking gives keys, `None` (thought "void"). Earlier: wrote F1.1 (list of dicts, loop, counter, f-string) `[GUIDED]`; correctly answered list/dict indexing (`tests[1]["expected"]`) and explained why named keys beat positional lists; not yet practised in code |
| Type hints & clean code | 0 | Self-report |
| Async programming | 0 | Self-report |
| Processes, subprocesses & concurrency | 2 | 2026-11-21 `[GUIDED]`: M2.1 replaced `subprocess.run` with `Popen`, `start_new_session=True`, `communicate(timeout=...)`, `os.killpg(p.pid, SIGKILL)`, and a second `communicate()` to drain/reap; explained `-9` vs `137` and session leader → `PID == PGID`. 2026-11-16: `subprocess.run` basics; 2026-11-21: `FileNotFoundError` vs `CalledProcessError` after an initial `ValueError` guess. Gaps: async/concurrency; rlimits (M2.2). |
| Error handling & logging | 2 | 2026-11-04: F1.3c `[GUIDED]`: invariant check with `assert` (not yet seen to fire); knows `python -O` strips asserts (told, not practised). 2026-11-02: F1.3a/b `[GUIDED]`: `try`/`except Exception as e`, `continue`, formatting `type(e).__name__` / `{e}`, telling test errors apart from function errors, why a failed assignment leaves old values behind. 2026-11-05 `[GUIDED]`: `logging` replaces `print`; learner set the INFO/WARNING/ERROR rule (see F1 logging in Assignment history). Open: lazy `%s` formatting |
| Packaging & dependency management | 0 | Self-report |
| Testing & debugging | 2 | 2026-11-21 `[GUIDED]`: M1.3 wrote `test_missing_file`, debugged a prediction-vs-actual failure (`returncode 2`, Python CLI message), and added a key-shape assertion; suite 7/7 green. Learned that a weak assertion (`timed_out == False` only) can pass while the engine runs the wrong file. M2.1: after changing shared `runner.py`, ran only `learning/m2` and missed two M1 regressions; full suite is mandatory (agent ran it). M2.2: corrected the FSIZE prediction (`-25` → exit 1 + `EFBIG`); 11/11 green. Gaps: fixtures, parametrize, conftest; no solo debugging session yet |

### 2. Linux & systems engineering
| Skill | Level | Evidence |
|---|---|---|
| Filesystem & permissions | 2 | 2026-11-12 `[GUIDED]`: on a real Linux FS, predicted `644` → no exec → Permission denied before running; saw `/mnt/d` makes every file `777` and that `mv` keeps the mode. Octal vs symbolic `chmod` (octal overwrites all 9 bits). Mixed up `o` (other) with owner again; fixed it after seeing the output. Still needs the chart. 2026-11-05: explained `/mnt/d` as a Windows drive bridge, not a copy; Windows-mounted files show as `777` (not a real isolation boundary). Read `ls -l` and octal modes; `chmod 640` applied and explained (`[GUIDED]`, learner predicted most of it). Umask worked out with hints (`0022`→`644`, `077`→`600`). Gap: `chmod` of `other` at digit level was first described loosely; not yet practised solo |
| Processes & signals | 2 | 2026-11-15: predicted Ctrl+C → SIGINT → 130 with the 128 + 2 reasoning, no hint. 2026-11-07 `[GUIDED]`: found PIDs with `ps -ef`, killed `sleep` with `kill` and `kill -9`, read `$?`. Derived 128 + signal number with a subtraction hint and correctly predicted 137. Classified 0, 1, 137, 143 correctly after being told the below/above 128 rule. 2026-11-21: `Popen.returncode == -9` for SIGKILL vs shell `137`; `killpg` targets the whole group; session leader `PID == PGID`. Gaps: `$?` is per shell and per last command; catching or ignoring SIGTERM not practised; rlimits (M2.2). |
| Streams (stdout/stderr) | 2 | 2026-11-05 `[GUIDED]`: needed three hints and a concrete `ls` demo to separate stdout from stderr; the terminal is the default destination, not a stream. Predicted and verified `out.txt` / `err.txt` contents |
| Memory & resource management | 2 | 2026-11-21 `[GUIDED]`: M2.2 rlimits via `preexec_fn` — `RLIMIT_CPU` (soft/hard), `RLIMIT_AS` 256 MB, `RLIMIT_FSIZE` 1 MB; observed `SIGXCPU` (-24), `MemoryError` (exit 1), `EFBIG`/`File too large` (exit 1, SIGXFSZ ignored by CPython). Understands CPU vs wall-clock, AS vs RSS, per-file vs total disk. Gaps: cgroups, total disk quota, OOM killer |
| Networking & ports | 1 | 2026-12-10: network namespaces, interfaces (`lo`, `eth0`) vs IP addresses, `0.0.0.0` as a bind wildcard, DNS → connect order, ENETUNREACH vs timeout (told + observed in M3.3). Ports/listening not practised |
| SSH | 0 | Self-report |
| Shell commands & Bash scripting | 2 | 2026-11-15 `[GUIDED]`: wrote first script (`~/f2/args.sh`) using `$0`, `$1`, `$#`; predicted all 4 cases correctly beforehand, including `"hello world"` → 1 argument. `chmod u+x` correct (no u/o mix-up). Used `bash -x` (agent-suggested). Gap: why `#!/usr/bin/env` alone loops forever needed a full reveal; `env` runs its argument as a command (learned by experiment). 2026-11-12: shebang, `./` vs `bash`, variables, no spaces around `=`, single vs double quotes (one wrong prediction), `VAR=x cmd` expands before the command runs (explained with a hint). Ran an agent-given 2-line script; has not written a script yet |
| System-level debugging | 1 | 2026-11-21: diagnosed `RLIMIT_FSIZE` returning exit 1 instead of `-25` — CPython ignores `SIGXFSZ`, `write` returns `EFBIG`, `OSError`; verified with `signal.getsignal`. Still to practise: `strace`, `dmesg`, `ps` trees, resource inspection |

### 3. Docker & infrastructure
| Skill | Level | Evidence |
|---|---|---|
| Images & containers | 1 | 2026-12-07 `[GUIDED]`: explained image vs container from an experiment (a file disappears between runs); used `--rm`, `--name`, `ps -a`, `cp`, `rm`. Writable-layer detail told by agent. Earlier: had run prebuilt containers |
| Dockerfiles | 0 | Never written one |
| Volumes & networking | 1 | 2026-12-10 `[GUIDED]`: `--network none` blocks DNS (`gaierror -3`) and direct IP (`ENETUNREACH`); saw `lo`+`eth0` vs `lo` only; explained that loopback still works inside the container. Interface vs IP was new. 2026-12-07 `[GUIDED]`: read-only bind mount `-v host:container:ro`; write attack refused |
| Docker Compose | 0 | Self-report |
| Container security | 1 | 2026-12-07 `[GUIDED]`: saw that containers run as root by default; used `--user 65534:65534` and a `:ro` bind mount, and told Errno 30 (read-only mount, holds even for root) apart from Errno 13 (file permissions) by experiment |
| Resource restrictions | 0 | Self-report |
| Execution isolation | 1 | 2026-11-21: M2.2 runs each child in a fresh `TemporaryDirectory` as `cwd`, so relative writes are contained and cleaned up. Not a security boundary: absolute paths still escape, and `RLIMIT_FSIZE` is per file, not a total quota (M3 container) |

### 4. Code execution infrastructure
| Skill | Level | Evidence |
|---|---|---|
| Process creation & lifecycle | 2 | 2026-11-21 `[GUIDED]`: M2.1 `Popen` + `start_new_session=True` + `os.killpg` on timeout; the child becomes session/group leader, the whole tree is killed, and the second `communicate()` reaps and recovers partial output. Reproduced an orphaned grandchild first (marker survived). Gaps: SIGTERM→grace→SIGKILL, PID-namespace escape (M3) |
| Safe execution of untrusted code | 1 | 2026-11-12: threat model exercise. Listed 5 threats unprompted (CPU, RAM, disk, outbound network, LAN), found result tampering with a hint, mapped threats to defences, and found the network gap. Explained that non-root protects the other defences. 2026-11-21: process-group kill closes the orphan-child hole; rlimits bound CPU/RAM/file size; a grandchild can still `setsid()` to escape and absolute paths/total disk remain open, so the real boundary is the container/PID namespace (M3). Gaps: hidden vs read-only tests, in-process tampering (told, not yet practised) |
| Execution timeouts | 2 | 2026-11-16 `[GUIDED]`: M1.2 added wall-clock `timeout` to `run_file`, caught only `TimeoutExpired`, preserved partial stdout as `str`, returned `timed_out` + sentinel `returncode=124`, verified bounded run (~2×timeout). Explained flush/buffering and `""` vs `None` for captured-empty streams; knows `timed_out` is primary (exit code 124 could be produced by candidate). 2026-11-21: M2.1 timeout now kills the whole process group, not just the direct child; orphan regression test green. Gap: no grace period/SIGTERM sequence yet |
| Resource limits | 2 | 2026-11-21 `[GUIDED]`: M2.2 set `RLIMIT_CPU/AS/FSIZE` in the child via `preexec_fn`; mapped outcomes to `returncode`/stderr; fresh temp cwd isolates relative file writes. Gaps: cgroups, PID limits, total disk quota, per-problem limits (M4) |
| Output capture | 2 | 2026-11-16 `[GUIDED]`: M1.1/M1.2 capture stdout/stderr via pipes (`capture_output=True, text=True`) into result dict; normalized `TimeoutExpired` payloads (bytes/None → `str`) to keep interface consistent. Gap: encoding/errors, large output handling |
| Worker architecture | 0 | Self-report |
| Job queues | 0 | Self-report |
| Failure handling | 1 | 2026-11-21: M1.3 attribution rule — a missing/bad candidate input returns a result dict (candidate outcome); an escaped exception is an engine failure. Keeps the run alive and preserves one record per submission for pass@k. M2.1: `ProcessLookupError` handled when the process group is already gone. M2.2: rlimit outcomes (`-24`, exit 1 + `MemoryError`/`EFBIG`) recorded as results. Gap: retries, worker crash recovery (M5) |

### 5. Testing & AI evaluation
| Skill | Level | Evidence |
|---|---|---|
| Pytest | 2 | 2026-11-21 `[GUIDED]`: wrote several pytest test functions with asserts (test_crash, test_exitcode, test_ok, test_runner incl. `test_loop_is_bounded` with a monotonic elapsed bound); ran suite 6/6 green (9.03s). M1.3 added `test_missing_file` + key-shape assertion (7/7 green). M2.2 added CPU/memory/FSIZE tests (11/11). Gaps: fixtures, parametrize, conftest, markers, `-v` reading. |
| Test case generation | 0 | Self-report |
| Functional correctness | 0 | Self-report |
| Benchmark design | 0 | Self-report |
| Evaluation datasets | 0 | Self-report |
| LLM-generated code evaluation | 0 | Self-report |
| Pass@k & related metrics | 0 | Self-report |
| Coding-agent benchmarking | 0 | Self-report |

---

## Implementation ledger

| Date | Item | Category (A/B/C) | Attribution | Notes |
|---|---|---|---|---|
| 2026-11-01 | `AGENTS.md`, `PROGRESS.md`, `CLAUDE.md` | C | `[AGENT]` | Working agreement and progress tracker set up |
| 2026-12-21 | `learning/m3/` notes: `README.md` (index + threat table), `01_containers.md` … `04_memory.md` | C | `[AGENT]` | Learner asked for one file per topic. Records the commands, predictions, results and lessons of M3.1–M3.3; the experiments themselves were run by the learner |
| 2026-11-21 | `learning/m1/test_runner.py` — M1.3 `test_missing_file` + key-shape assertion | A | `[GUIDED]` | Missing path returns a normal dict: `returncode=2`, stderr from the child Python; `runner.py` unchanged. Predictions first; two wrong (exception, returncode 1), corrected by experiment. Agent pointed out the in-place experiment that broke the suite |
| 2026-11-21 | `learning/m1/runner.py` — M2.1 `Popen` + `start_new_session` + `killpg`; `learning/m2/` spawner + orphan test | A | `[GUIDED]` | Reproduced an orphaned grandchild (marker survived), then killed the group; second `communicate()` reaps and preserves partial stdout. Migration leftovers `obj` and `p.stdout`/`p.stderr` fixed after review; full suite 8/8 |
| 2026-12-07 | `learning/m1/runner.py` — M2.3 SIGTERM → grace → SIGKILL, `forced_exit`; `learning/m2/samples/graceful.py`, `stubborn.py` + 2 tests | A | `[GUIDED]` | Learner wrote runner change, samples and tests; agent reviewed and diagnosed the SIGXCPU interference and the startup race. 13/13 |
| 2026-11-21 | `learning/m1/runner.py` — M2.2 rlimits via `preexec_fn`; `learning/m2/` CPU/memory/FSIZE samples + tests | A | `[GUIDED]` | `RLIMIT_CPU (1,2)`, `RLIMIT_AS` 256 MB, `RLIMIT_FSIZE` 1 MB; fresh `TemporaryDirectory` cwd auto-cleans partial files. Outcomes: `-24`, exit 1 + `MemoryError`, exit 1 + `File too large`. Full suite 11/11 |
| 2026-11-16 | `learning/m1/runner.py` — M1.1 `run_file(path)` with `subprocess.run`, returns dict | A | `[GUIDED]` | Sample files copied by agent (Category C). Learner wrote all runner code; hints: split into 2 steps, where the output went, interface boundary |
| 2026-11-15 | `~/f2/run.sh` (WSL home, not in repo) — runs a .py file, prints and forwards its exit status, usage error on no args | A | `[GUIDED]` | Arg check correct first try. Shebang relative-path bug (`#!usr/bin/bash`, `#!~/bin/bash`) fixed by learner after hint. First version used `exec python3 "$@"` from Google; learner explained why `exec` can't print the status and chose `"$1"` over `"$@"` |
| 2026-11-15 | `~/f2/args.sh` (WSL home, not in repo) — prints `$0`, `$1`, `$#` | A | `[GUIDED]` | Script by learner. First shebang `#!/usr/bin/env` (no interpreter) caused an exec loop; learner fixed it by comparing with the working `hello.sh` |
| 2026-11-07 | `learning/f2/f2_ignore_term.py` — catches SIGTERM with a handler, then sleeps | A | `[GUIDED]` | Agent named the APIs and pointed to docs. Learner chose a custom handler over the suggested `SIG_IGN`. Survived `kill`, died to `kill -9` with status 137 |
| 2026-11-02 | `learning/f1_collections.py` — F1.1 add() test loop | A | `[GUIDED]` | Correct on first try. Only hint given: index `input` by position. Used `len(tests)` instead of hard-coding 3 |
| 2026-11-04 | `learning/f1_functions.py` — F1.3d raise `ValueError` on empty suite | A | `[GUIDED]` | Correct first try given the constraints (top of function, pick a concrete exception type) |
| 2026-11-04 | `learning/f1_functions.py` — F1.3c per-status counts, dict return, total invariant assert | A | `[GUIDED]` | Counting + test data correct first try. Needed a thought-experiment prompt to see the `.values()` unpacking flaw; `sum()` after a docs pointer |
| 2026-11-02 | `learning/f1_functions.py` — F1.3b validate test data first, BAD TEST status | A | `[GUIDED]` | Correct on first attempt, given the constraint "read both fields before calling func" and the hint "second try + variable" |
| 2026-11-02 | `learning/f1_functions.py` — F1.3a catch function exceptions as ERROR, continue run | A | `[GUIDED]` | Hint level 4 for formatting the exception. First defended `div` against 0 instead of simulating buggy submitted code |
| 2026-11-02 | `learning/f1_functions.py` — F1.2 reusable `run_tests(func, tests)` + `multiply` suite | A | `[GUIDED]` | Hints needed for the set/dict return bug and for the unused `func`. Learner chose the tuple return |

---

## Mistakes corrected

| Date | Area | Mistake | How it was fixed | Hint level needed (1–5) |
|---|---|---|---|---|
| 2026-12-07 | Signals | `signal.signal(signal.SIG_IGN, handler)`: treated `SIG_IGN` as a signal; it's a handler value (`1`), so the handler went on SIGHUP and SIGTERM still killed the sample | Read the `signal.signal` signature; changed to `signal.SIGTERM` | 3 |
| 2026-12-07 | Interface | `forced_exit` only on the timeout path, so `result["forced_exit"]` raised `KeyError` on normal runs | Predicted from the two `return`s, ran it, added the key to both paths + key-set test | 3 |
| 2026-12-07 | Testing | Comment claimed the elapsed bounds were "kept separate" while one `assert ... and ...` combined them | Split into two asserts | 1 |
| 2026-11-21 | Debugging | Ran a subprocess experiment by editing the shared `runner.py` (`[sys.executable, "missing.py"]`), so all 7 tests exercised the wrong command; a weak test still passed | Restored `[sys.executable, path]`; experiments belong in a scratch script or `python3 -c`. Agent pointed at the diff | 1 |
| 2026-11-21 | API migration | Left `obj` and `p.stdout`/`p.stderr` from `subprocess.run`; normal path returned closed file objects | Mapped `returncode`→`p.returncode`, `stdout`→`out`, `stderr`→`err`; full suite caught `ValueError: I/O operation on closed file` | 1 |
| 2026-11-21 | Testing | Ran only `learning/m2` after changing shared `runner.py`, so two M1 regressions were missed | Agent ran the full suite; rule: shared engine change → full suite | 1 |
| 2026-11-21 | Resource limits | Expected `RLIMIT_FSIZE` to kill with `-25`; CPython ignores `SIGXFSZ`, so `write` returns `EFBIG` and Python exits 1 | Explained signal disposition + exec re-initialization; test now asserts exit 1 + `File too large`; optional `SIG_DFL` experiment shows `-25` | 2 |
| 2026-11-02 | Python / enumerate | Treated an `enumerate` item as the dict and indexed it with `test[i]["input"]`, which gave `TypeError: 'int' object is not subscriptable` | Debugged it with `print(test, type(test))` and switched to `test[1]`. Mental model still wrong: thought the tuple held two test dicts | 3 (pointed to unpacking docs) |
| 2026-11-02 | Python / types | Returned `{total, passes}` (a set, so unordered and duplicates collapse), which printed `3/2 passed`. Then returned `{total: total, passes: passes}` (unquoted keys, so the values became keys), which gave `ValueError` when all tests passed | Ran the experiments, saw the error, switched to a tuple return. Still thought dict unpacking gives values (it gives keys) | 3 |
| 2026-11-04 | Design | Returned a dict, then unpacked it with `a, b, ... = result.values()`, which depends on key order again and would silently swap counts | Thought experiment ("what if someone reorders the keys?"); learner explained the silent swap and switched to `result["passes"]` | 2 |
| 2026-11-04 | Precision | Said a missed counter makes `total` too big; actually `total` is `len(tests)` and the counter sum falls short | Corrected by agent | 1 |
| 2026-11-02 | Python / exceptions | Printed `e.__doc__` (the generic class docstring), then tried random dunders. One `except` block crashed with `AttributeError`, which killed the run anyway | Hints: a method reference vs a call (`__str__` vs `{e}`), and the name lives on the class (`type(e).__name__`). Learned that the error handler itself must not fail | 4 |
| 2026-11-02 | Tooling | Zed Ctrl+Shift+R reran the old `f1_collections.py`, so the output didn't match the code | Learner noticed it themselves; now runs from the terminal | 1 |
| 2026-11-15 | Bash / shebang | `#!/usr/bin/env` with no interpreter: the kernel runs `env ./args.sh`, `env` runs `./args.sh` again, forever, with no output. Then `#!/usr/bash` → `bad interpreter` | Fix found by learner (compared with `hello.sh`). The explanation of the loop needed a full reveal; learner still reads `args.sh` as the thing that runs `echo`, not bash | 5 |
| 2026-11-02 | Design | Kept a manual `i` counter while also using `enumerate`, which duplicates the counter | Learner removed manual `i` and used `for i, test in enumerate(tests, 1)` | 2 |

---

## Remaining gaps / focus areas

*Updated 2026-11-21.*
- **Habit:** skips requested predictions and written explanations, or answers "idk" without trying. Answers "why" with a general rule instead of the concrete case. Ran an experiment by editing production code (M1.3). Keep asking for a prediction before every command, a mechanism in every explanation, and experiments in scratch files.
- **Linux:** owner/other (`u`/`o`) confusion recurred twice (sessions 6, 8); right in session 9. Needs the octal chart for `chmod`. `$?` is per shell and per last command.
- **Bash:** has written one script (`args.sh`). Not yet: `$?` inside a script, `if`, argument checks, pipes.
- **M2 focus:** SIGTERM→grace→SIGKILL, per-problem limits, total disk quota/cgroups, PID-namespace escape (M3).
- **Threat model leftovers for M3:** wall-clock vs CPU limit, total disk quota, tests invisible to the submission, in-process tampering.
- **Not started:** Docker, type hints, async, AI evaluation; pytest and subprocess now practised with guidance.
- **Product purpose:** ✅ confirmed 2026-11-21 — Qubrix benchmarks coding agents.

---

## Session log

### 2026-12-21 — Session 18: M3.3 memory limits
- **Milestone:** M3. Back after a 4-day break; needed a recap of M1–M3 and the threat list a–g (given as a table).
- **Done:** memory part of M3.3 (see M3.3 progress 2026-12-21).
- **Predictions:** all written before running (good). Right 9 of 12; wrong: SIGTERM vs OOM SIGKILL, rlimit "enforced by Python", `try/except` catching an OOM kill.
- **Habit:** gave the "what" without the "why" once; one prompt fixed it.
- **Next:** `--cpus` (throttling vs killing), then `--pids-limit`.

### 2026-12-10 — Session 17: M3.3 network isolation
- **Milestone:** M3.
- **Done:** recap of M3.1/M3.2 on request; network part of M3.3 (see M3.3 progress in Current assignment).
- **Predictions:** step 1 skipped (learner noticed and said so); step 2: 3/3 outcomes right, reason wrong (permission vs no route); step 3: swapped runs; step 4 explain-back right.
- **Mistakes:** "permission denied" as the default explanation for any failure (second time after EROFS vs EACCES in M3.2) → watch for it; interface vs IP confusion.
- **Next:** Step 5 `--memory` (assigned, not yet run), then `--cpus`, `--pids-limit`.

### 2026-12-07 — Session 16 (cont.): M3.1–M3.2 Docker basics
- **Milestone:** M2 closed → M3 started.
- **Done:** see M3.1 / M3.2 in Current assignment. Docker Desktop WSL integration enabled.
- **Predictions:** written before running from M3.2 on (after reminders); 5 of 7 right. Wrong: 137/143 swapped (then derived both correctly), container user guessed non-root.
- **Learner state:** called themselves "dumb" twice when unsure; one step per message keeps them moving. Point out what they got right.
- **Next:** M3.3 `--network none` + resource flags against the threat list.

### 2026-12-07 — Session 16: M2.3 graceful termination
- **Milestone:** M2.
- **Implemented:** see M2.3 progress in Current assignment. 13/13 green.
- **Concepts:** `signal.signal(signum, handler)` argument order; `SIG_IGN`/`SIG_DFL` are handler values; CPU-burning loop vs `sleep` under `RLIMIT_CPU`; race between interpreter startup and signal delivery; PEP 475 (`sleep` resumes after a handler that returns); consistent result keys on every path (`KeyError` demo).
- **Learner state:** said "i am so overwhelmed… i am so dumb" after a review with 4 issues + side question + 4-step task. Agent cut to one step per message; learner then finished 4 steps in a row, all correct. Predictions: right that the old `stubborn.py` dies on SIGTERM; read the two `return`s correctly but expected `print(r["key"])` to print the whole dict.
- **Result fields:** real `returncode` on timeout, `timed_out` primary (learner explained why). 13/13.
- **Startup race:** "ready" line + `flush=True` (test caught the missing flush). M2.3 closed, 13/13.
- **Next:** close M2 (remaining items belong to M3 containers / M4 per-problem limits) and start M3 Docker.

### 2026-11-21 — Session 15: M2.2 rlimits
- **Milestone:** M2.
- **Implemented:** `preexec_fn` sets `RLIMIT_CPU (1,2)`, `RLIMIT_AS` 256 MB, `RLIMIT_FSIZE` 1 MB; each run gets a fresh `TemporaryDirectory` as `cwd`, so the partial file from a SIGXFSZ/EFBIG kill is auto-cleaned. Samples `cpu_burn.py`, `memory_hog.py`, `big_file.py`; tests assert `-24`, exit 1 + `MemoryError`, exit 1 + `File too large`. Full suite 11/11 (9.20s).
- **Concepts:** soft vs hard rlimits; `preexec_fn` runs after fork/before exec; CPU time vs wall-clock; `RLIMIT_AS` (virtual address space) vs RSS; `RLIMIT_FSIZE` per-file vs total disk; `returncode < 0` = signal death.
- **Prediction correction:** FSIZE is exit 1, not `-25`, because CPython ignores `SIGXFSZ` (`signal.getsignal == 1`); the kernel's `write` returns `EFBIG` → `OSError`. `SIGXCPU` is default, so CPU burn is `-24`. `restore_signals=True` resets before exec, but the new Python interpreter re-ignores `SIGXFSZ` at startup.
- **Review:** temp-cwd approach accepted as better than manual cleanup; `Path.resolve(path)` nit (`Path(path).resolve()` for `str` support); `preexec_fn` not thread-safe; hardcoded limits to become per-problem in M4.
- **Next:** M2.3 SIGTERM → grace → SIGKILL.

### 2026-11-21 — Session 14: M2.1 process groups & orphan kill
- **Milestone:** M2.
- **Implemented:** `learning/m1/runner.py` rewritten with `Popen` + `start_new_session=True` + `os.killpg(p.pid, SIGKILL)` on timeout, second `communicate()` to drain/reap and recover partial output; `ProcessLookupError` ignored. `learning/m2/samples/spawner.py` + `test_no_orphan_after_timeout` reproduce the orphan (marker written after the parent is killed) and pass after the fix. Full suite 8/8 green (6.77s).
- **Predictions:** orphan survives ✅; `Popen.returncode` for SIGKILL is `-9` (learner said 9 ✘; shell `137` = 128+9); `start_new_session` prevents killing the engine's group ✅.
- **Review fixes:** normal path returned `p.stdout`/`p.stderr` (closed pipe objects) instead of `out`/`err`; `obj` leftover; timeout branch used `e.stdout` instead of the second `communicate()` output. Full suite caught the closed-file failure after only `learning/m2` was run.
- **Understanding:** `p.pid` is the PGID because `setsid()` makes the child a session leader; `getpgid(p.pid)` is riskier (lookup fails if the direct child exited; PID-reuse race). Follow-up answered correctly, including the `start_new_session=True` condition.
- **Next:** M2.2 rlimits.

### 2026-11-21 — Session 13: M1.3 missing-file contract; M1 closed
- **Milestone:** M1 → closed; M2 started.
- **Product decision:** learner confirmed Qubrix benchmarks coding agents (draft definition accepted).
- **Implemented:** `test_missing_file` `[GUIDED]` in `learning/m1/test_runner.py` — exact key set, `timed_out=False`, `returncode=2`, empty stdout, filename + `No such file or directory` in stderr. `runner.py` unchanged (no pre-check). Suite 7/7 green (2.67s).
- **Predictions:** learner expected a raised exception (`ValueError`) and returncode 1; actual: no exception (the executable is `sys.executable`), the child Python exits 2 with its own CLI message. Follow-up: `check=True` → `CalledProcessError`; `FileNotFoundError` only for a missing executable. Both follow-up predictions correct.
- **Mistake:** ran the experiment by editing `runner.py` in place (`[sys.executable, "missing.py"]`), breaking all 7 tests; restored. Also noticed a weak test (`timed_out == False` only) passed while the engine ran the wrong file.
- **Next:** M2.1 process groups/orphaned grandchildren (`Popen`, `start_new_session=True`, `os.killpg`).

### 2026-11-21 — Session 12: timeout boundedness test
- **Milestone:** M1
- **Implemented:** `test_loop_is_bounded` `[GUIDED]` in `learning/m1/test_runner.py` — monotonic elapsed bound, `timed_out`, partial stdout. Suite 6/6 green (9.03s); loop case 1.04s.
- **Concepts:** `time.monotonic()` vs `time.time()` (no epoch, non-decreasing, immune to system clock updates → only differences are meaningful); bounding a timeout promise with a test (2× timeout slack).
- **Checked:** learner's monotonic answer correct; pytest output pasted.
- **Found unrecorded:** test_crash/test_exitcode/test_ok, badbytes samples + tests, runner `errors="backslashreplace"` (from a prior unrecorded session; attribution to confirm with learner).
- **Next:** M1.3 missing-file behavior as a candidate result (`test_missing_file`), predictions first.

### 2026-11-16 — Session 11: M1.2 timeouts
- **Milestone:** M1
- **Implemented:** M1.2 `learning/m1/runner.py` `run_file(path, timeout)` `[GUIDED]` — catches only `TimeoutExpired`, adds `timed_out`, preserves partial stdout as `str`, normalizes empty timeout streams to `""`, `returncode=124` sentinel; `loop.py`/`sleep.py` samples; 5-case run in ~4.3s for `timeout=2`.
- **Concepts:** wall-clock timeout via `subprocess.run(timeout=...)`, `TimeoutExpired` payload/typing, pipe buffering and `flush=True`, consistent result interface (`""` vs `None` for captured-empty), `timed_out` as primary signal vs conventional timeout return code.
- **Predictions/checks:** learner predicted timeout → kill+`TimeoutExpired`, `timed_out=True`, partial stdout, `returncode=124` (reasonable; kill mechanism stated imprecisely). Understanding check passed: avoid broad `except` to not hide engine bugs; `returncode==124` alone can misclassify a candidate that exits 124.
- **Review fixes:** removed extra missing-file pre-check/`timeout.py` case, decoded bytes and normalized `None`→`""` on timeout path.
- **Next:** assign M1.3 (e.g. observe/report missing/unrunnable file via normal path as candidate result, or add basic tests/type hints) with predictions before coding.

### 2026-11-01 — Session 0: Setup
- **Implemented:** `AGENTS.md`, `PROGRESS.md`, `CLAUDE.md` `[AGENT]`

### 2026-11-01 — Session 1: Baseline assessment
- **Milestone:** M0 → F1
- **Findings:** beginner across all areas (see skill matrix). Has WSL2 + Docker Desktop + Python 3.14 on Windows, no Linux distro.
- **Decisions:** added foundations track F1–F3 before M1 (agent-proposed, draft).
- **Concepts introduced:** lists vs dicts (explanation given, not yet practised).
- **Next learning task:** F1.1 lists vs dictionaries; install Ubuntu in WSL.

### 2026-11-02 — Session 2: F1.1 concept check
- **Milestone:** F1
- **Concept check (lists vs dicts):** both answers correct. Learner explained that positional lists hide meaning and are more bug-prone. Agent added: positional data also breaks when fields are added or reordered.
- **Issue:** `wsl --install` failed with `-sh: wsl: not found`. Learner ran it inside a Linux shell, not Windows PowerShell. Explained that `wsl.exe` is a Windows program, and how to tell shells apart by their prompt.
- **Implemented:** F1.1 `learning/f1_collections.py` `[GUIDED]`. It worked first time, with output `PASS / FAIL / PASS / 2/3 passed`.
- **Review:** correct and clean. Weakness: a bare `FAIL` doesn't say which case failed or what `add` actually returned, and an evaluator has to report that. This became the F1.1b follow-up.
- **F1.1b:** done. Uses tuple unpacking with `enumerate(tests, 1)`, has no duplicate counter, calls `add` once, and the FAIL line reports input, expected and actual values.
- **Explain-back:** (1) `test[0]`: roughly right, but the wording was loose ("index of the tuple"); clarified that it's the count from `enumerate`. (a) Predicted JS-style `undefined`; it was actually `KeyError` on the right line. Learner noticed that Python fails loudly where JS stays silent. (b) Correctly predicted FAIL, but couldn't yet say why it's dangerous. Given a guiding question, still pending.
- **Ubuntu:** installed and running, user `theprinceraj`. Learner is at the `/mnt/d/...` prompt.
- **Bonus:** switched to `a, b = test["input"]`. With a 3-element input, this raises `ValueError: too many values to unpack`. Learner's own conclusion: "this version throws and the older one failed wrongly". That's the key evaluator insight: a malformed test must error, not be misjudged as a solution failure (or as a false PASS). Tests restored.
- **Habit to build:** learner paraphrased an error ("can't spread") instead of copying it. Asked them to always copy exact error text.
- **F1.1 closed.**
- **Next:** F1.2 functions: refactor the loop into a reusable `run_tests(func, tests)`. After that, F1.3 exceptions: one broken test shouldn't crash the whole run.

### 2026-11-02 — Session 3: F1.2 functions
- **Milestone:** F1
- **Pre-check:** (1) correct on `add` vs `add()`. Agent added that `add()` fails before `run_tests` is even called. (2) Said "void". Corrected: Python returns `None`, a real object.
- **Implemented:** F1.2 `learning/f1_functions.py` `[GUIDED]`. It took three iterations. First return was the set `{total, passes}`, which printed `3/2 passed`. Second was the dict `{total: total, ...}` with unquoted keys, which raised `ValueError` when every test passed. Final version is a tuple. Also fixed the hard-coded `add` so `func` is used.
- **Tooling:** Zed Ctrl+Shift+R reran the old file. Learner spotted this and now runs scripts from the terminal. Introduced `sys.executable` / `sys.version` for finding which interpreter ran.
- **Key insight:** the dict bug only showed up when every test passed. Evaluators need edge-case tests: all pass, all fail, an empty suite.
- **Explain-back:** good on return-vs-print and the tuple-vs-dict trade-off. Correctly predicted the empty suite returns `(0, 0)`.
- **Next:** F1.3 exceptions: a malformed test or a crashing function gets reported as ERROR, separate from FAIL, and the run carries on.

### 2026-11-02 — Session 3 (cont.): F1.3a/b exceptions
- **Learner request:** one task at a time. Big multi-part assignments overwhelmed them.
- **Pre-check by experiment:** broke `run_tests` in four ways and classified each one as the test's fault or the function's fault. Taught reading tracebacks bottom-up.
- **F1.3a** `[GUIDED]`: function exceptions now report ERROR and the run continues. At first the learner guarded `div` against 0, so the agent explained that the submitted code isn't ours to fix. Struggled with formatting the exception (tried `__doc__` and random dunders), which needed hint level 4. Found by accident that an `except` block that crashes defeats the safety net.
- **F1.3b** `[GUIDED]`: BAD TEST status, test validated before the function runs. Learned that Python has no block scope. The experiment showed how a missing `continue` grades a test with stale inputs and gives a false PASS. Learner reached the insight themselves ("it held values of previous test because this test didn't allot it the new values").
- **Habit gaps:** skipped a requested prediction before running. Gives half-answers to "why" questions, so prompt for the mechanism, not just the effect.
- **Next:** F1.3c counts per status in the summary.

### 2026-11-04 — Session 4: F1.3c per-status counts
- **Milestone:** F1
- **Implemented:** F1.3c `[GUIDED]` (see Current assignment).
- **Concepts:** why an evaluator must separate FAIL/ERROR/BAD TEST (a broken benchmark must not count against the model); invariants and `assert`; `-O` strips asserts, so production guards use `if ...: raise`; `sum()`; don't keep commented-out code.
- **Explain-back:** good on the silent count swap and on why summing the dict covers new statuses.
- **Habit gaps:** skipped the requested "break it on purpose and paste the output" step (said it was done earlier). Ask for failure output of every new guard. Wording about which number goes wrong was imprecise at first.
- **Leftovers in code:** commented-out loop and redundant `, 0` in `sum()`; learner told to remove them.
- **F1.3d** `[GUIDED]`: empty suite raises `ValueError`. Defended the design: the detector raises, the caller's loop decides whether to skip or stop. This links ahead to worker/queue retry policy (M5).
- **Next:** answer "why validate before the loop", then git init, then F1.4 files: load test cases from a JSON file (connects to the "empty file" scenario).

### 2026-11-05 — Session 5: F1 wrap-up
- **Milestone:** F1 → closed.
- **Explain-back (F1.3d):** question 1 was initially answered with a wrong premise (`None`). The function's `return` sits outside the loop, so without the guard an empty suite returns all zeros and the `assert` passes. Learner saw the guard fire (`ValueError`) and then reasoned correctly that an empty dataset can mean a wrong path, so a silent zero result is a false green.
- **Habit gaps:** asked for a concrete reproduction before answering a "what happens" question; the learner needed the task number explained (F1.3c) before engaging with the references.
- **Leftovers (learner decision):** commented-out "Old version" block in `run_tests` and the redundant `, 0` in `sum()` kept as-is at learner's request. Recorded here so it is not treated as an oversight later.
- **Closed:** F1 finished. Next milestone F2 (Linux in WSL Ubuntu).

### 2026-11-05 — Session 6: F2 concept check (Linux foundations)
- **Milestone:** F2 started. No code written; all Category A checks were learner answers.
- **Concepts covered:** `/mnt/d` as a Windows drive bridge; stdout vs stderr with `>` and `2>`; `ls -l` permission strings and octal (`r`=4, `w`=2, `x`=1); `chmod 640`; `umask` as a mask of rights to remove (`0022`→`644`, `077`→`600`); SIGTERM vs SIGKILL; root bypasses file permissions, so untrusted code must not run as root; layered defence (non-root, restricted mounts, resource limits).
- **Results:** learner got stream behaviour and octal decoding after hints; the `/mnt/d` permission trap (`777`) was explained, and the learner accepted it.
- **Learner misconceptions corrected:**
  - Read "logging" as a separate stream in a shell redirect; it's Python's default destination for stderr.
  - Treated `umask 077` as "does nothing" and tried subtracting digits (`6-7 = -1`). Fixed by working with rights (remove r/w/x), not subtraction.
  - Gave the default mode without showing the `umask` calculation; needed the table.
  - Claimed a chmod changed the "group" when it only changed "other" (corrected).
- **Habit gaps:** answers guessed or skipped (`"no idea"`) before attempting predictions; expects to be told answers rather than reasoning from the hint. Keep requiring a prediction before each command.
- **Open for next session:** practise processes (`ps`, `kill`, `kill -9` on a running script, `$?` exit codes) with a prediction first; then the root/mount/isolation threat model for M3.

### 2026-11-07 — Session 7: F2 exit statuses after signals
- **Milestone:** F2. Terminal experiments only, no project code written.
- **Concepts covered:** PID and parent PID in `ps -ef`; `grep` matching itself; `kill` (SIGTERM) gives `Terminated` and 143; `kill -9` (SIGKILL) gives `Killed` and 137; rule of 128 + signal number; the shell prints the death message, not the process; `$?` belongs to the last command in that shell.
- **Results:** predicted 137 before seeing it, after the agent reduced the rule to a subtraction. First two prediction prompts answered "no idea". Filled in the status table once the below/above 128 rule was given.
- **Mistakes corrected:** ran `$?` without `echo` (`0: command not found`, `137: command not found`; the second time was after the explanation, so not yet a habit); read SIGKILL's number 9 as the `$?` result; ran `echo $?` in Terminal B and got `kill`'s own 0.
- **Agent correction:** the first table task assumed the below/above 128 rule without having taught it; the learner said so and the agent explained it. Told that above 128 is a convention, since a program can exit with 137 by itself (not yet tested; revisit with `subprocess` in M1).
- **Explain-back:** treating every non-zero status as "failed its tests" would falsely fail a correct solution killed by a worker restart. Correct on the effect; the learner has not yet said what the evaluator should do instead.
- **Who sent the signal:** learner said a timeout kill and an infrastructure kill must score differently, and that the engine should track who sent the signal. Agent added: the parent can't learn the sender, so the engine records its own kill (`timed_out`), and "the code is correct" overclaims for an outside kill (the OOM killer can be caused by the code), so that result is an infrastructure error.
- **`f2_ignore_term.py`** `[GUIDED]`: predicted handler message on `kill`, and SIGKILL bypassing the handler. First predicted 143 for `kill -9`, then corrected it to 137 using 128 + 9 without a further hint. First run killed PID 326, the parent shell (PPID column), not the program: bash ignored SIGTERM and died to SIGKILL. Rerun used the right PID and matched the predictions. Skipped the second `ps` check; survival shown by the `IGNORED signal 15` line and by `kill -9` still reaching the process.
- **Told, not observed:** the first run's program most likely died from SIGHUP when its terminal closed.
- **Explain-back (timeout design):** SIGTERM alone lets a handler hold resources; immediate SIGKILL denies the program a chance to save state; picked SIGTERM, grace period, then SIGKILL, with sound reasoning. Precision fix: `f2_ignore_term.py` would end by itself after 300 s, so "never ends" only applies to a program that loops. Agent added: the grace period gives untrusted code extra run time, so it must be short and bounded.
- **Explain-back (exit 0 in grace period):** learner reported "time limit exceeded" and said the exit status alone is not reliable, without a hint. Agent added: the status is chosen by untrusted code, so the engine's own `timed_out` record is checked first, and in M4 exit 0 must not count as passing tests.
- **Signals topic closed for F2.** Not yet practised: child processes outliving a killed parent (M2), Python `subprocess` return codes (M1).
- **Next:** threat model for M3: list what a submission could do when run as a normal user with no sandbox.

### 2026-11-12 — Session 8: F2 threat model
- **Milestone:** F2. Thinking exercise only, no code.
- **Learner's threat list (unprompted):** runs forever, eats RAM, fills disk (marked accidental), outbound network/DoS, attacking LAN/other devices. **Missed until hinted:** damage to existing files and result tampering. With the hint "what file decides whether it passed", the learner named result manipulation.
- **Agent added:** `/mnt/d` = real Windows D: drive (`777`), so `rmtree` hits real files; in-process grading (F1 `run_tests`) lets the candidate change `tests` in memory, which is why M1 uses a separate process; real LLM agents have edited tests instead of fixing code.
- **Defence mapping (threats a–g vs non-root / restricted mounts / resource limits):** a–c resource limits ✔; f restricted mounts ✔; g "restricted file visibility" (partly right). For d/e the learner named a **fourth defence (network restrictions)** instead of answering "none of the three". Right conclusion, though the question wasn't answered as asked. **Skipped the question about non-root.**
- **Agent corrections:** a CPU-time limit doesn't stop `time.sleep` forever, so a wall-clock timeout is needed too; a file-size limit ≠ a total disk quota; mounting tests read-only still lets the submission *read* expected values; in-process tampering isn't stopped by mounts.
- **Habit gap:** "who gets hurt" given as one blanket answer, not per item.
- **Non-root:** first answer was "can't edit system files" (correct but shallow; agent added `/etc/shadow`, a backdoor admin account). After a level-3 hint (a normal user can lower a hard rlimit but never raise it; mounts and network rules need root), the learner concluded that root makes the other defences "toothless" because it can change them, and that non-root keeps the process inside the sandbox's defined limits. Correct principle. Skipped the requested one-line-per-defence answer again.
- **Agent added:** defence in depth: each layer protects another one, so non-root is what keeps limits, mounts and network rules in force. In Docker, root inside the container is still dangerous (M3: `--user`).
- **Threat model topic closed for F2.** Carry into M3: map each Docker flag to a threat a–g; tests invisible to the submission; wall-clock timeout + CPU limit; total disk quota.
- **Next:** Bash basics (variables, pipes, `$?` in a script, a first small script). Shell scripting is the last F2 area still at 0.

### 2026-11-12 — Session 8 (cont.): Bash basics, part 1
- **Pre-check:** `lang = python` → error ✔ (reason vague; agent explained that the first word is the command); `echo 'Result: $lang'` predicted `Result: python` ✘ (single quotes are literal; confirmed by experiment); `./hello.sh` without chmod → Permission denied (right for a Linux filesystem, wrong on `/mnt/d`).
- **Discovered by accident:** wrote `lang=python echo "Result: $lang"` on one line and got `Result:`. With the hint "expansion happens before the command runs", the learner explained that `lang` was unset at expansion time. Agent added: `VAR=x cmd` sets the variable only in that command's environment (links to `subprocess` `env=` in M1).
- **hello.sh on `/mnt/d`:** created as `-rwxrwxrwx`, so it ran without `chmod`. **Skipped the requested prediction** (again) and the `chmod` steps; created the file in the repo root instead of `learning/f2/`.
- **Moved to `~`:** `mv` across filesystems kept `777` (now real, so world-writable; agent explained the risk). Forgot the octal chart; given r=4/w=2/x=1 again. Then predicted `644` → `rw-r--r--` and `Permission denied` **before running** ✔ (reason was missing the "owner has no x" mechanism).
- **chmod mistakes:** `rwxr-xr-x` → `755` ✔. "Execute for owner only" answered `chmod 755` ✘, then self-corrected to `744` (right only from 644; agent showed `664` → `744` silently drops group write, which is why symbolic mode exists). Symbolic attempt `chmod o+x` gave `-rw-rw-r-x`: **`o` read as owner** (same owner/other confusion as session 6). The prediction vs. output diff exposed it. Fixed with `chmod o-x` + `chmod u+x` → `-rwxrw-r--` ✔. Bonus (`chmod o-x,u+x` in one command) not tried.
- **Next:** Bash part 2: script arguments (`$1`), `$?` inside a script, a tiny runner script `run.sh <file.py>` that reports the exit status.

### 2026-11-15 — Session 9: Bash part 2, script arguments
- **Milestone:** F2.
- **Concepts covered:** `$0`, `$1`, `$#`; word splitting happens before the script starts, so quotes group words; a missing argument is an empty string, not an error; the kernel's shebang rule (`#!/interp` → `/interp script args`); `env CMD` runs CMD (looked up in `PATH`); `bash -x` traces commands; Ctrl+C = SIGINT → 130.
- **Results:** predicted all four `args.sh` cases before running, all correct. Predicted 130 for Ctrl+C with the reason. Symbolic `chmod u+x` right first time.
- **Bug found:** shebang `#!/usr/bin/env` with nothing after it hung silently (an exec loop). `bash -x` ran it fine because bash treats line 1 as a comment. A second try with `#!/usr/bash` gave `bad interpreter`. Learner fixed it by diffing against the working `hello.sh`.
- **Agent error:** hinted that a silent hang "usually waits for something". That's wrong here (busy loop). Corrected in the next turn; the planned `top` check was never run.
- **Explain-back:** the loop chain needed hint level 5 (revealed). The learner answered with general rules instead of concrete commands, and then named `./args.sh` as the thing that runs `echo`. **Open gap:** a script is a text file that an interpreter (bash) reads; in the broken loop bash never started.
- **Habit gaps:** again skipped requested predictions (the `env` experiments) and the written chain; said "idk" without trying.
- **`#!/bin/cat` experiment ✅:** learner predicted "prints the whole file" ✔. Changed `cat` → `bash` (got `Hello`) and explained: bash interprets the file, cat only prints it. **Shebang gap closed.** (Needed a prompt to give the "why".)
- **Next:** Task 2 `run.sh <file.py>` (assigned): runs `python3 "$1"`, prints `exit status: <n>`; test with `ok.py`, `crash.py`, `three.py` (`sys.exit(3)`) and no argument, predictions first.

### 2026-11-15 — Session 10: run.sh, F2 closed, pace change
- **Pace change (learner request):** bigger combined tasks, one prediction block per task, shorter explanations; F3 folded into M1.
- **run.sh** `[GUIDED]`: see ledger. Concepts: `exec` replaces the process (learner explained it); `"$@"` vs `"$1"` → argument injection (`-c` example, agent-given); kernel doesn't expand `~` in shebangs; `.` isn't in `PATH` (`run.sh: command not found`).
- **Habit:** predictions skipped at first, then written before the crash/three runs (both right). Didn't paste `echo $?` after the final version's runs.
- **Next:** M1.1 `run_file(path)` with `subprocess.run`.

### 2026-12-07 — Session 16 (cont.): M3.1–M3.2 Docker basics
- **Milestone:** M2 closed → M3 started. Docker Desktop WSL integration enabled.
- **Done:** M3.1 image vs container, `--rm`, 137/143; M3.2 `:ro` mount, root by default, `--user`.
- **Predictions:** written before running from M3.2 on (after reminders); 5 of 7 right.
- **Learner state:** called themselves "dumb" twice when unsure; one step per message keeps them moving.
