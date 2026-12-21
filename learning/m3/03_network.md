# 03 — Network isolation (M3.3, 2026-12-10) — threats d, e

## Experiment: outbound HTTP

```bash
docker run --rm python:3.12-slim python -c "import urllib.request; print(urllib.request.urlopen('http://example.com').status)"; echo "exit: $?"
docker run --rm --network none python:3.12-slim python -c "import urllib.request; print(urllib.request.urlopen('http://example.com').status)"; echo "exit: $?"
```

- **Default:** `200`, exit 0. **The network is open by default**, so threat d is open.
- **`--network none`:** `URLError` wrapping `socket.gaierror [Errno -3]`, exit 1.
- **Prediction:** skipped (forgot).
- **Lesson:** read chained tracebacks: DNS (`getaddrinfo`) fails first, before any connection.

## Experiment: direct IP (no DNS needed)

```bash
docker run --rm --network none python:3.12-slim python -c "import socket; socket.create_connection(('1.1.1.1', 80), timeout=5)"; echo "exit: $?"
```

- **Result:** `OSError: [Errno 101] Network is unreachable`, instant, exit 1.
- **Prediction:** fails ✔, instant ✔, exit 1 ✔; reason "no permissions" ✘.
- **Lesson:** there is no route at all (only `lo`), so no packet is sent. ENETUNREACH ≠ EACCES/EPERM.
  It's instant, unlike a firewall that drops packets and makes you wait for a timeout.

## Experiment: which interfaces exist?

```bash
docker run --rm python:3.12-slim python -c "import socket; print(socket.if_nameindex())"
docker run --rm --network none python:3.12-slim python -c "import socket; print(socket.if_nameindex())"
```

- **Default:** `lo` + `eth0`. **`--network none`:** only `lo`.
- **Prediction:** swapped between the two runs; mixed up interfaces with IP addresses.
- **Lesson:**
  - An *interface* (`lo`, `eth0`) is a network device; an *address* (`127.0.0.1`) is assigned to one.
  - `0.0.0.0` is the "bind to every interface" wildcard, not an interface.
  - `eth0` is a virtual cable (veth) to Docker's bridge, with NAT to the outside world.
  - `127.0.0.1` still works inside a `--network none` container, via the container's own `lo`
    (not the host's).
