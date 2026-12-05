"""Configuration for one invoice worker and its private companion process."""
from dataclasses import dataclass
import os
from pathlib import Path

LOOPBACK = "127.0.0.1"


@dataclass(frozen=True)
class Config:
    snapshot: Path
    port: int

    @classmethod
    def from_env(cls):
        path = os.environ.get("FOSTER_SNAPSHOT_DIR", "")
        port = os.environ.get("FOSTER_MODEL_PORT", "")
        if not path or not Path(path).is_absolute():
            raise ValueError("FOSTER_SNAPSHOT_DIR must name an absolute read-only snapshot directory.")
        if not port.isascii() or not port.isdigit() or len(port) > 5 or not 1 <= int(port) <= 65535:
            raise ValueError("FOSTER_MODEL_PORT must be a TCP port from 1 to 65535.")
        return cls(Path(path), int(port))
