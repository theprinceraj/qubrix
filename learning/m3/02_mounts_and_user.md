# 02 — Read-only mounts and non-root user (M3.2, 2026-12-07) — threat f

## Experiment: run a host file from a read-only bind mount

```bash
docker run --rm -v "$PWD/learning/m1/samples:/code:ro" python:3.12-slim python /code/three.py; echo "exit: $?"
```

- **Prediction:** `exit: 3` ✔ (written before running).
- **Lesson:** `-v host:container:ro` shows a host folder inside the container, read-only.
  `docker run` passes the exit code through.

## Experiment: write attack on the `:ro` mount

```bash
docker run --rm -v "$PWD/learning/m1/samples:/code:ro" python:3.12-slim \
  python -c "open('/code/evil.txt', 'w').write('x')"; echo "exit: $?"
```

- **Result:** `OSError: [Errno 30] Read-only file system`, exit 1, no file on the host.
- **Prediction:** exit 1 + no file ✔; guessed "permission error" ✘.
- **Lesson:** Errno 30 (EROFS) = the *mount* is read-only, and that holds even for root.
  Errno 13 (EACCES) = file permissions say no. They're different mechanisms.

## Experiment: who am I inside the container?

```bash
docker run --rm python:3.12-slim id                          # uid=0(root)
docker run --rm --user 65534:65534 python:3.12-slim id       # uid=65534(nobody)
```

- **Prediction:** non-root by default ✘. **Containers run as root by default.**

## Experiment: root vs nobody writing to a system path

```bash
docker run --rm python:3.12-slim touch /etc/evil; echo "exit: $?"                       # exit 0
docker run --rm --user 65534:65534 python:3.12-slim touch /etc/evil; echo "exit: $?"    # Permission denied, exit 1
```

- **Prediction:** both right, with the reason.
- **Note:** that `/etc` belongs to the container (image + writable layer), not to the host.
- **Lesson:** `:ro` protects mounted host files; `--user` stops writes to system paths and keeps
  the other defences in force (root could change them).
