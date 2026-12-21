# 01 — Image vs container (M3.1, 2026-12-07)

## Experiment: a file doesn't survive between runs

```bash
docker run --rm python:3.12-slim sh -c "echo hi > /tmp/note.txt; cat /tmp/note.txt"
docker run --rm python:3.12-slim cat /tmp/note.txt   # No such file or directory
```

- **Result:** the file exists in the first container, not in the second.
- **Lesson:** each `docker run` creates a new container from the image. Writes go into that container's
  writable layer; the image never changes.

## Experiment: without `--rm` the container stays around

```bash
docker run --name first python:3.12-slim sh -c "echo hi > /tmp/note.txt"
docker ps -a                          # 'first' is listed as Exited
docker cp first:/tmp/note.txt .       # the file is still in its layer
docker rm first                       # clean up
```

- **Lesson:** a stopped container keeps its layer until `docker rm`. You found 30 leftover containers
  in `docker ps -a`, which is why Qubrix uses `--rm`.

## Exit codes

| Code | Meaning |
|---|---|
| 0–127 | the program exited by itself with that code |
| 128 + N | killed by signal N |
| 137 | 128 + 9 → SIGKILL (`docker kill`, OOM killer, SIGKILL after `docker stop` grace) |
| 143 | 128 + 15 → SIGTERM (`docker stop` and the program died to it) |

- **Your prediction:** swapped 137 and 143 at first, then derived both from 128 + signal.
- `docker stop` = SIGTERM → wait 10 s → SIGKILL, the same pattern as M2.3.
