import signal
import time


def handler(signum, frame):
    pass


signal.signal(signal.SIGTERM, handler)

print("SIGTERM handler in place", flush=True)

time.sleep(999)
