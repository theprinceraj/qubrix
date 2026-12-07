import time
from pathlib import Path

from learning.m1.runner import run_file

MARKER = Path("/tmp/qubrix_orphan_marker")


def test_no_orphan_after_timeout():
    MARKER.unlink(missing_ok=True)
    result = run_file(Path(__file__).parent / "samples" / "spawner.py", timeout=1)
    assert result["timed_out"] == True
    time.sleep(3)
    assert not MARKER.exists()


def test_no_cpu_burn():
    result = run_file(Path(__file__).parent / "samples" / "cpu_burn.py")
    assert result["returncode"] == -24
    assert result["timed_out"] == False


def test_handle_memory_hog_safely():
    result = run_file(Path(__file__).parent / "samples" / "memory_hog.py")
    assert result["returncode"] == 1
    assert "MemoryError" in result["stderr"]


def test_handle_unauthorized_big_creation():
    result = run_file(Path(__file__).parent / "samples" / "big_file.py")
    assert result["returncode"] == 1
    assert "File too large" in result["stderr"]


def test_stubborn_needs_sigkill():
    start = time.monotonic()
    result = run_file(Path(__file__).parent / "samples" / "stubborn.py", timeout=2)
    elapsed = time.monotonic() - start

    assert "SIGTERM handler in place" in result["stdout"]

    assert result["timed_out"] == True
    assert result["forced_exit"] == True
    assert result["returncode"] == -9

    # intentionally kept separate so during errors tests show exactly which condition failed
    assert elapsed >= 2.5
    assert elapsed <= 3.5


def test_add_graceful_exit_on_sigterm():
    start = time.monotonic()
    result = run_file(Path(__file__).parent / "samples" / "graceful.py", timeout=2)
    elapsed = time.monotonic() - start
    assert result["timed_out"] == True
    assert result["forced_exit"] == False
    assert result["returncode"] == 0
    assert "Got SIGTERM" in result["stdout"]
    assert elapsed < 2.5
