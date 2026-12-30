

"""CSV history persistence and cooling-health calculations."""
import csv, os, statistics, time, tempfile
from ..constants import HISTORY_FILE, HISTORY_KEEP_DAYS, HEALTH_MIN_DAYS, log_error
def read_history():
    rows = []
    try:
        with open(HISTORY_FILE, newline="", encoding="utf-8") as f:
            r = csv.reader(f)
            next(r, None)
            for row in r:
                try:
                    ts = float(row[0])
                    vals = [float(x) if x != "" else None for x in row[1:5]]
                    rows.append((ts, *vals))
                except Exception:
                    continue
    except FileNotFoundError:
        return rows
    except (OSError, UnicodeError, csv.Error):
        log_error("Unable to read temperature history.")
    return rows

def append_history(ts, cpu_t, cpu_load, gpu_t, gpu_load):
    new = not os.path.exists(HISTORY_FILE)
    try:
        with open(HISTORY_FILE, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["ts", "cpu_temp", "cpu_load", "gpu_temp", "gpu_load"])
            fmt = lambda v: "" if v is None else f"{v:.1f}"
            w.writerow([int(ts), fmt(cpu_t), fmt(cpu_load), fmt(gpu_t), fmt(gpu_load)])
    except (OSError, csv.Error, TypeError, ValueError):
        log_error("Unable to append temperature history.")
        return False
    return True

def prune_history(now=None):
    now = now or time.time()
    limit = now - HISTORY_KEEP_DAYS * 86400
    try:
        with open(HISTORY_FILE, newline="", encoding="utf-8") as f:
            lines = f.read().splitlines()
    except FileNotFoundError:
        return
    except (OSError, UnicodeError):
        log_error("Unable to read history for pruning.")
        return
    if not lines:
        return
    keep = [lines[0]]
    for ln in lines[1:]:
        try:
            if float(ln.split(",")[0]) >= limit:
                keep.append(ln)
        except Exception:
            continue
    if len(keep) != len(lines):
        directory = os.path.dirname(HISTORY_FILE) or "."
        temp_path = None
        try:
            fd, temp_path = tempfile.mkstemp(prefix=".history-", suffix=".tmp", dir=directory)
            with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
                f.write("\n".join(keep) + "\n")
                f.flush()
                os.fsync(f.fileno())
            os.replace(temp_path, HISTORY_FILE)
            temp_path = None
        except OSError:
            log_error("Unable to atomically prune temperature history.")
        finally:
            if temp_path:
                try:
                    os.remove(temp_path)
                except OSError:
                    pass

def clear_history():
    try:
        os.remove(HISTORY_FILE)
        return True
    except FileNotFoundError:
        return True
    except OSError:
        log_error("Unable to clear temperature history.")
        return False

def history_stats(rows):
    if not rows:
        return 0, 0
    return len(rows), int((rows[-1][0] - rows[0][0]) / 86400)

def health_part(rows, ti, li, lo, hi):
    if not rows:
        return {"status": "collecting", "progress": 0.0}
    t0, t1 = rows[0][0], rows[-1][0]
    span_days = (t1 - t0) / 86400
    if span_days < HEALTH_MIN_DAYS:
        return {"status": "collecting", "progress": max(0.0, span_days / HEALTH_MIN_DAYS)}
    pts = [(r[0], r[ti]) for r in rows
           if r[ti] is not None and r[li] is not None and lo <= r[li] <= hi and r[ti] > 0]
    base = [t for ts, t in pts if ts <= t0 + 3 * 86400]
    rec = [t for ts, t in pts if ts >= t1 - 3 * 86400]
    if len(base) < 30 or len(rec) < 30:
        return {"status": "nodata"}
    b, r_ = statistics.median(base), statistics.median(rec)
    delta = r_ - b
    score = int(max(0, min(100, round(100 - max(0.0, delta - 2.0) * 8))))
    return {"status": "ok", "score": score, "delta": delta, "base": b, "rec": r_}

def compute_health(rows):
    return {
        "cpu": health_part(rows, 1, 2, 30, 70),
        "gpu": health_part(rows, 3, 4, 40, 90),
    }



def summarize_history(rows):
    """Return sample count, time span and temperature statistics for CPU/GPU."""
    summary = {"samples": len(rows), "span_seconds": 0.0, "cpu": None, "gpu": None}
    if rows:
        summary["span_seconds"] = max(0.0, float(rows[-1][0]) - float(rows[0][0]))
    for key, index in (("cpu", 1), ("gpu", 3)):
        values = []
        for row in rows:
            try:
                value_index = index if len(row) > index else (2 if key == "gpu" else 1)
                value = row[value_index]
                if value is not None:
                    value = float(value)
                    if value == value and abs(value) != float("inf"):
                        values.append(value)
            except (IndexError, TypeError, ValueError, OverflowError):
                continue
        if values:
            summary[key] = {
                "minimum": min(values),
                "maximum": max(values),
                "average": statistics.fmean(values),
                "latest": values[-1],
            }
    return summary


def downsample_history(rows, max_points=1200):
    """Bucket history into chronological averages, preserving missing-value gaps."""
    if max_points < 2 or len(rows) <= max_points:
        return list(rows)
    bucket_size = (len(rows) + max_points - 1) // max_points
    output = []
    for offset in range(0, len(rows), bucket_size):
        bucket = rows[offset:offset + bucket_size]
        if not bucket:
            continue
        ts = sum(float(row[0]) for row in bucket) / len(bucket)
        values = []
        for index in (1, 3):
            present = []
            for row in bucket:
                try:
                    value_index = index if len(row) > index else (2 if index == 3 else 1)
                    value = row[value_index]
                    if value is not None:
                        present.append(float(value))
                except (IndexError, TypeError, ValueError, OverflowError):
                    continue
            values.append(statistics.fmean(present) if present else None)
        output.append((ts, values[0], values[1]))
    return output
