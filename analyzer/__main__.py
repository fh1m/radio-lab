from __future__ import annotations

import argparse
import curses
from pathlib import Path

from .occupancy import analyze_capture, write_report
from .ui import run


def main() -> None:
    parser = argparse.ArgumentParser(description="Receive-only RTL-SDR curses analyzer")
    parser.add_argument("--live", action="store_true", help="capture from the verified RTL-SDR")
    parser.add_argument("--replay", metavar="PATH", help="replay an existing unsigned IQ capture")
    parser.add_argument("--record", metavar="PATH", help="explicitly record live unsigned IQ plus metadata")
    parser.add_argument(
        "--occupancy",
        metavar="PATH",
        help="analyze a raw unsigned-IQ capture and print aggregate occupancy JSON",
    )
    parser.add_argument("--center-hz", type=int, default=100_000_000)
    parser.add_argument("--sample-rate", type=int, default=2_048_000)
    parser.add_argument("--fft-size", type=int, default=1024)
    parser.add_argument("--output", metavar="PATH", help="write occupancy JSON to this path")
    args = parser.parse_args()
    if args.occupancy:
        if args.live or args.replay or args.record:
            parser.error("--occupancy cannot be combined with live, replay, or record")
        report = analyze_capture(
            Path(args.occupancy),
            args.center_hz,
            args.sample_rate,
            args.fft_size,
        )
        write_report(report, Path(args.output) if args.output else None)
        return
    if args.live and args.replay:
        parser.error("--live and --replay are mutually exclusive")
    if args.record and not args.live:
        parser.error("--record requires --live")
    if args.record:
        confirmation = input(
            f"Recording receive data to {args.record}. Type RECORD to continue: "
        )
        if confirmation != "RECORD":
            parser.error("recording not confirmed")
    curses.wrapper(
        run,
        live=args.live,
        capture_path=args.replay,
        record_path=args.record,
    )


if __name__ == "__main__":
    main()
