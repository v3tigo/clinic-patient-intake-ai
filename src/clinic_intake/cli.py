"""CLI for batch clinical intake triage."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from clinic_intake.schemas import IntakeInput
from clinic_intake.triager import IntakeTriager


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run PHI-safe patient intake triage.")
    parser.add_argument("--input", default="samples/intake_batch.json")
    parser.add_argument("--output", default="output/triage_results.json")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    raw_items = json.loads(Path(args.input).read_text(encoding="utf-8"))
    triager = IntakeTriager.from_env(force_dry_run=args.dry_run)
    results = [triager.triage(IntakeInput.model_validate(item)).model_dump() for item in raw_items]

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Triaged {len(results)} intake records -> {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
