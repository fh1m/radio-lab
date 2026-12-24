from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from .models import DeviceConfig


class CaptureRecorder:
    def __init__(self, path: Path, config: DeviceConfig):
        self.path = path
        self.meta_path = path.with_suffix(path.suffix + ".json")
        self.file = path.open("wb")
        self.config = config
        self.bytes_written = 0

    def write(self, raw: bytes) -> None:
        self.file.write(raw)
        self.bytes_written += len(raw)

    def close(self) -> None:
        self.file.close()
        self.meta_path.write_text(
            json.dumps(
                {
                    "created_utc": datetime.now(timezone.utc).isoformat(),
                    "center_hz": self.config.center_hz,
                    "sample_rate": self.config.sample_rate,
                    "gain_db": self.config.gain_db,
                    "ppm": self.config.ppm,
                    "format": "unsigned interleaved I/Q uint8",
                    "bytes": self.bytes_written,
                    "privacy": "receive-only capture; inspect before sharing",
                },
                indent=2,
            )
            + "\n"
        )
