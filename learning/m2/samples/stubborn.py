import signal
import time


def handler(signum, frame):
    pass


signal.signal(signal.SIGTERM, handler)

time.sleep(999)
