


"""Per-process resource and executable security metadata collector."""

import csv
import io
import json
import heapq
import os
import subprocess
import time

import psutil


_SIGNATURE_SCRIPT = r"""
$ErrorActionPreference = 'SilentlyContinue'
$paths = [Console]::In.ReadToEnd() | ConvertFrom-Json

$result = foreach ($path in $paths) {
    $signature = Get-AuthenticodeSignature -LiteralPath $path
    $publisher = $null

    if ($signature.SignerCertificate) {
        $publisher = $signature.SignerCertificate.GetNameInfo(
            [System.Security.Cryptography.X509Certificates.X509NameType]::SimpleName,
            $false
        )
    }

    [PSCustomObject]@{
        path = $path
        status = [string]$signature.Status
        publisher = $publisher
    }
}

ConvertTo-Json -InputObject @($result) -Compress
"""


class ProcessCollector:
    """Collect process resource statistics and executable signature metadata."""

    def __init__(
        self,
        top_n=6,
        max_signature_batch=12,
        signature_timeout=8,
        signature_cache_limit=2048,
        gpu_cache_ttl=3.0,
    ):
        self.top_n = max(1, int(top_n))
        self.max_signature_batch = max(1, int(max_signature_batch))
        self.signature_timeout = max(1, int(signature_timeout))
        self.signature_cache_limit = max(32, int(signature_cache_limit))
        self.gpu_cache_ttl = max(0.5, float(gpu_cache_ttl))
        self._previous = {}
        self._network_previous = None
        self._cpu_count = max(1, psutil.cpu_count() or 1)
        self._signature_cache = {}
        self._gpu_cache = None
        self._gpu_cache_time = 0.0
        self.last_collection_stats = {}

    @staticmethod
    def _creation_flags():
        return getattr(subprocess, "CREATE_NO_WINDOW", 0)

    @staticmethod
    def _run_nvidia_smi(*args):
        try:
            result = subprocess.run(
                ["nvidia-smi", *args],
                capture_output=True,
                text=True,
                timeout=2,
                creationflags=ProcessCollector._creation_flags(),
                check=True,
            )
            return result.stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return None

    @staticmethod
    def _assess_process(process):
        """Assign a cautious heuristic risk level; this is not malware detection."""

        path = process.get("exe_path")
        signature = process.get("signature_status", "Unknown")
        name = (process.get("name") or "").lower()

        reasons = []
        score = 0

        if not path:
            return "Unverified", ["Executable path unavailable"]

        normalized = os.path.normcase(os.path.abspath(path))
        windows_dir = os.path.normcase(
            os.path.abspath(os.environ.get("WINDIR", r"C:\\Windows"))
        )
        system32 = os.path.normcase(os.path.join(windows_dir, "System32"))
        syswow64 = os.path.normcase(os.path.join(windows_dir, "SysWOW64"))

        def inside(path_value, directory):
            try:
                return os.path.commonpath([path_value, directory]) == directory
            except (ValueError, OSError):
                return False

        critical_system_processes = {
            "svchost.exe",
            "lsass.exe",
            "csrss.exe",
            "winlogon.exe",
            "services.exe",
            "smss.exe",
            "wininit.exe",
            "spoolsv.exe",
        }

        if name in critical_system_processes and not (
            inside(normalized, system32) or inside(normalized, syswow64)
        ):
            score += 2
            reasons.append(
                "System process name running outside Windows system folders"
            )

        # Writable-location signals are grouped so nested folders (for example,
        # TEMP inside the user profile) cannot be counted twice.
        writable_dirs = [
            os.environ.get("TEMP"),
            os.environ.get("TMP"),
            os.environ.get("APPDATA"),
        ]
        in_writable_location = any(
            directory
            and inside(
                normalized,
                os.path.normcase(os.path.abspath(directory)),
            )
            for directory in writable_dirs
        )

        if in_writable_location:
            score += 1
            reasons.append(
                "Executable running from a temporary or user-writable directory"
            )

        if signature in {"HashMismatch", "NotTrusted", "UnknownError"}:
            score += 2
            reasons.append(
                f"Digital signature verification issue: {signature}"
            )
        elif signature == "NotSigned":
            reasons.append(
                "Executable has no digital signature; this alone is not proof of malware"
            )
        elif signature in {"Unavailable", "Unknown", "Pending"}:
            reasons.append("Signature verification unavailable")

        if score >= 2:
            return "Suspicious", reasons

        if score == 1 or signature != "Valid":
            return "Unverified", reasons or ["Insufficient verification data"]

        return "Normal", ["No obvious warning indicators"]

    def _collect_gpu(self):
        now = time.monotonic()
        if self._gpu_cache is not None and now - self._gpu_cache_time < self.gpu_cache_ttl:
            cached = self._gpu_cache
            return {
                **cached,
                "processes": dict(cached.get("processes", {})),
            }

        gpu = {
            "available": False,
            "utilization": None,
            "memory_used_mb": None,
            "memory_total_mb": None,
            "processes": {},
        }

        output = self._run_nvidia_smi(
            "--query-gpu=utilization.gpu,memory.used,memory.total",
            "--format=csv,noheader,nounits",
        )

        if output:
            try:
                row = next(csv.reader(io.StringIO(output)))
                gpu["utilization"] = float(row[0].strip())
                gpu["memory_used_mb"] = float(row[1].strip())
                gpu["memory_total_mb"] = float(row[2].strip())
                gpu["available"] = True
            except (ValueError, IndexError, StopIteration):
                pass

        output = self._run_nvidia_smi(
            "--query-compute-apps=pid,used_memory",
            "--format=csv,noheader,nounits",
        )

        if output:
            for row in csv.reader(io.StringIO(output)):
                try:
                    gpu["processes"][int(row[0].strip())] = float(
                        row[1].strip()
                    )
                except (ValueError, IndexError):
                    continue

        self._gpu_cache = {
            **gpu,
            "processes": dict(gpu.get("processes", {})),
        }
        self._gpu_cache_time = now
        return gpu

    def _collect_signatures(self, paths):
        """Verify uncached executable signatures in one PowerShell call."""

        pending = {}

        # Bound expensive PowerShell work per sample. Remaining paths stay Pending
        # and are picked up in later samples, keeping collection latency bounded.
        for path in sorted({item for item in paths if item}):

            normalized = os.path.normcase(os.path.abspath(path))

            try:
                stat = os.stat(path)
                fingerprint = (stat.st_size, stat.st_mtime_ns)
            except OSError:
                self._cache_signature(normalized, {
                    "fingerprint": None,
                    "status": "Unavailable",
                    "publisher": None,
                })
                continue

            cached = self._signature_cache.get(normalized)

            if cached and cached["fingerprint"] == fingerprint:
                continue

            pending[normalized] = {
                "path": path,
                "fingerprint": fingerprint,
            }
            if len(pending) >= self.max_signature_batch:
                break

        if not pending:
            return

        try:
            result = subprocess.run(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-NonInteractive",
                    "-Command",
                    _SIGNATURE_SCRIPT,
                ],
                input=json.dumps(
                    [item["path"] for item in pending.values()]
                ),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=self.signature_timeout,
                creationflags=self._creation_flags(),
                check=True,
            )

            output = json.loads(result.stdout.strip() or "[]")

            if isinstance(output, dict):
                output = [output]

            returned = {
                os.path.normcase(os.path.abspath(item["path"])): item
                for item in output
                if item.get("path")
            }

            for normalized, info in pending.items():
                item = returned.get(normalized, {})
                self._cache_signature(normalized, {
                    "fingerprint": info["fingerprint"],
                    "status": item.get("status") or "Unknown",
                    "publisher": item.get("publisher"),
                })

        except (
            OSError,
            subprocess.SubprocessError,
            json.JSONDecodeError,
        ):
            for normalized, info in pending.items():
                self._cache_signature(normalized, {
                    "fingerprint": info["fingerprint"],
                    "status": "Unavailable",
                    "publisher": None,
                })

    def _cache_signature(self, normalized, entry):
        """Insert a signature result and bound memory use with FIFO eviction."""
        self._signature_cache.pop(normalized, None)
        self._signature_cache[normalized] = entry
        while len(self._signature_cache) > self.signature_cache_limit:
            self._signature_cache.pop(next(iter(self._signature_cache)))

    def _signature_info(self, path):
        if not path:
            return "Unavailable", None

        normalized = os.path.normcase(os.path.abspath(path))
        cached = self._signature_cache.get(normalized, {})

        return (
            cached.get("status", "Pending"),
            cached.get("publisher"),
        )

    def _collect_network(self, now):
        try:
            counters = psutil.net_io_counters()
            current = {
                "time": now,
                "received": counters.bytes_recv,
                "sent": counters.bytes_sent,
            }
        except (psutil.Error, OSError):
            self._network_previous = None
            return {
                "download_bytes_sec": None,
                "upload_bytes_sec": None,
            }

        result = {
            "download_bytes_sec": None,
            "upload_bytes_sec": None,
        }

        previous = self._network_previous

        if previous:
            elapsed = now - previous["time"]

            if elapsed > 0:
                result["download_bytes_sec"] = max(
                    0,
                    (current["received"] - previous["received"]) / elapsed,
                )
                result["upload_bytes_sec"] = max(
                    0,
                    (current["sent"] - previous["sent"]) / elapsed,
                )

        self._network_previous = current
        return result

    def collect(self):
        now = time.perf_counter()

        try:
            total_memory = psutil.virtual_memory().total
        except (psutil.Error, OSError):
            total_memory = 0

        current = {}
        processes = []

        for proc in psutil.process_iter():
            try:
                pid = proc.pid

                if pid == 0:
                    continue

                # oneshot() lets psutil reuse a single OS process query for
                # multiple properties on platforms where the backend supports it.
                with proc.oneshot():
                    name = proc.name() or "Unknown"
                    created = proc.create_time()
                    key = (pid, created)

                    try:
                        exe_path = proc.exe() or None
                    except (
                        psutil.AccessDenied,
                        psutil.NoSuchProcess,
                        psutil.ZombieProcess,
                        OSError,
                    ):
                        exe_path = None

                    cpu_times = proc.cpu_times()
                    cpu_seconds = cpu_times.user + cpu_times.system
                    memory_bytes = proc.memory_info().rss

                    try:
                        io = proc.io_counters()
                        read_bytes = io.read_bytes
                        write_bytes = io.write_bytes
                    except (
                        psutil.AccessDenied,
                        psutil.NoSuchProcess,
                        NotImplementedError,
                        AttributeError,
                        OSError,
                    ):
                        read_bytes = None
                        write_bytes = None

                previous = self._previous.get(key)

                cpu_percent = None
                read_rate = None
                write_rate = None

                if previous:
                    elapsed = now - previous["time"]

                    if elapsed > 0:
                        cpu_percent = max(
                            0.0,
                            (cpu_seconds - previous["cpu"])
                            / elapsed
                            / self._cpu_count
                            * 100,
                        )

                        if (
                            read_bytes is not None
                            and previous["read"] is not None
                        ):
                            read_rate = max(
                                0,
                                (read_bytes - previous["read"]) / elapsed,
                            )

                        if (
                            write_bytes is not None
                            and previous["write"] is not None
                        ):
                            write_rate = max(
                                0,
                                (write_bytes - previous["write"]) / elapsed,
                            )

                current[key] = {
                    "time": now,
                    "cpu": cpu_seconds,
                    "read": read_bytes,
                    "write": write_bytes,
                }

                disk_rate = None
                if read_rate is not None or write_rate is not None:
                    disk_rate = (read_rate or 0) + (write_rate or 0)

                processes.append({
                    "pid": pid,
                    "name": name,
                    "exe_path": exe_path,
                    "signature_status": "Pending",
                    "publisher": None,
                    "cpu_percent": cpu_percent,
                    "memory_bytes": memory_bytes,
                    "memory_mb": memory_bytes / (1024 * 1024),
                    "memory_percent": (
                        memory_bytes / total_memory * 100
                        if total_memory else None
                    ),
                    "read_bytes_sec": read_rate,
                    "write_bytes_sec": write_rate,
                    "disk_bytes_sec": disk_rate,
                })

            except (
                psutil.NoSuchProcess,
                psutil.AccessDenied,
                psutil.ZombieProcess,
                ProcessLookupError,
                OSError,
            ):
                continue

        self._previous = current

        self._collect_signatures(
            process["exe_path"] for process in processes
        )

        # Resolve signature metadata before calculating the risk assessment.
        for process in processes:
            status, publisher = self._signature_info(process["exe_path"])
            process["signature_status"] = status
            process["publisher"] = publisher

            risk_level, risk_reasons = self._assess_process(process)
            process["risk_level"] = risk_level
            process["risk_reasons"] = risk_reasons

        def top_by(field):
            available = (
                item for item in processes
                if item[field] is not None
            )
            return heapq.nlargest(
                self.top_n,
                available,
                key=lambda item: item[field],
            )

        gpu = self._collect_gpu()

        for process in processes:
            process["gpu_percent"] = None
            process["gpu_memory_mb"] = gpu["processes"].get(
                process["pid"]
            )

        elapsed_ms = (time.perf_counter() - now) * 1000
        self.last_collection_stats = {
            "duration_ms": round(elapsed_ms, 2),
            "process_count": len(processes),
            "signature_cache_entries": len(self._signature_cache),
            "signature_batch_limit": self.max_signature_batch,
        }

        return {
            "timestamp": time.time(),
            "process_count": len(processes),
            "processes": processes,
            "top_cpu": top_by("cpu_percent"),
            "top_memory": top_by("memory_bytes"),
            "top_disk": top_by("disk_bytes_sec"),
            "network": self._collect_network(now),
            "gpu": gpu,
            "collection_stats": dict(self.last_collection_stats),
        }

    def reset(self):
        """Clear previous samples."""
        self._previous.clear()
        self._network_previous = None
        self._gpu_cache = None
        self._gpu_cache_time = 0.0
        self.last_collection_stats = {}
