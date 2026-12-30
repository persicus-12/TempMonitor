"""Shared application state containers; mutable objects are shared by services."""
import queue, threading
from collections import deque
stop_event = threading.Event()
state_lock = threading.Lock()


# state = {"data": None}
# new
state = {
    "data": None,
    "process": None,
}

hist = deque(maxlen=2000)
icons = []
ui_q = queue.Queue()
