from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nova.cli.export import export_bundle


if __name__ == "__main__":
    raise SystemExit(export_bundle())

