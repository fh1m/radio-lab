from __future__ import annotations

import subprocess
from pathlib import Path
from queue import Queue
from threading import Event, Thread

from .dsp import iq_from_bytes, process_block
from .models import DeviceConfig, Frame
from .recorder import CaptureRecorder


TARGET_VENDOR = "0bda"
TARGET_PRODUCT = "2838"


def verify_target() -> str:
    """Make sure it's really an RTL-SDR we're about to open, whichever port it's in."""
    for f in Path("/sys/bus/usb/devices").glob("*/idVendor"):
        if (f.read_text().strip(), (f.parent / "idProduct").read_text().strip()) == (TARGET_VENDOR, TARGET_PRODUCT):
            return f"{TARGET_VENDOR}:{TARGET_PRODUCT} at {f.parent.name}"
    raise RuntimeError(f"no RTL-SDR ({TARGET_VENDOR}:{TARGET_PRODUCT}) is plugged in")


class CaptureWorker:
    def __init__(
        self,
        config: DeviceConfig,
        frames: Queue[Frame],
        stop: Event,
        record_path: Path | None = None,
    ):
        self.config = config
        self.frames = frames
        self.stop = stop
        self.record_path = record_path
        self.thread = Thread(target=self._run, name="rtl-capture", daemon=True)
        self.dropped = 0
        self.error: str | None = None

    def start(self) -> None:
        verify_target()
        self.thread.start()

    def join(self, timeout: float | None = None) -> None:
        self.thread.join(timeout)

    def _publish(self, frame: Frame) -> None:
        if self.frames.full():
            try:
                self.frames.get_nowait()
                self.dropped += 1
            except Exception:
                pass
        frame.metrics.dropped_blocks = self.dropped
        self.frames.put_nowait(frame)

    def _run(self) -> None:
        command = [
            "rtl_sdr",
            "-d",
            "0",
            "-f",
            str(self.config.center_hz),
            "-s",
            str(self.config.sample_rate),
            "-g",
            str(self.config.gain_db),
            "-",
        ]
        try:
            recorder = CaptureRecorder(self.record_path, self.config) if self.record_path else None
            process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                bufsize=0,
            )
            assert process.stdout is not None
            block_bytes = self.config.block_samples * 2
            while not self.stop.is_set():
                raw = process.stdout.read(block_bytes)
                if not raw:
                    break
                if recorder:
                    recorder.write(raw)
                samples = iq_from_bytes(raw)
                self._publish(process_block(samples, self.config, self.dropped))
            process.terminate()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=2)
            if recorder:
                recorder.close()
        except Exception as exc:
            self.error = str(exc)
