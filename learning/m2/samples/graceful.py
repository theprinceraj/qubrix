import signal
import sys
import time


def handler(signum, frame):
    print(f"Got SIGTERM (signal {signum})")
    sys.exit(0)


signal.signal(signal.SIGTERM, handler)

time.sleep(99)
