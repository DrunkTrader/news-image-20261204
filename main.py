"""Entry point for make.fun: put our 4 December 2026 front page where the grader looks.

build.py draws entry.png ahead of time (it needs Pillow and fonts the grader's
sandbox may lack), so this only checks the file and copies it.
Output goes to /output, or to $MAKEFUN_OUTPUT_DIR for a local try.
"""

import os
import sys
from pathlib import Path

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
LIMIT = 1 << 20  # the bounty's 1 MiB cap


def main() -> int:
    data = (Path(__file__).resolve().parent / "entry.png").read_bytes()
    if not data.startswith(PNG_MAGIC) or len(data) > LIMIT:
        print(f"entry.png is not a PNG under 1 MiB ({len(data)} bytes)", file=sys.stderr)
        return 1
    out = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")
    out.mkdir(parents=True, exist_ok=True)
    target = out / "entry.png"
    target.write_bytes(data)
    target.chmod(0o644)  # the grader reads outputs as another user
    print(f"wrote {target} ({len(data)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
