"""CLI entry point for running DA_1 DMS live, on video replay, or in smoke-test mode."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import List, Optional

from dms.config import load_config
from dms.pipeline import DMSPipeline, run_smoke_test


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="DA_1 Offline Edge Driver Monitoring System (DMS)")
    parser.add_argument("--config", default="configs/dev_pc.yaml", help="Path to YAML config file.")
    parser.add_argument("--video", default=None, help="Optional video file path for offline replay.")
    parser.add_argument("--no-gui", action="store_true", help="Run headless without OpenCV GUI window.")
    parser.add_argument("--max-frames", type=int, default=None, help="Stop after N frames.")
    parser.add_argument(
        "--smoke-test",
        action="store_true",
        help="Run deterministic headless smoke test and verify JSONL event emission.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    repo_root = Path(__file__).resolve().parents[2]
    cfg = load_config(repo_root / args.config if not Path(args.config).is_absolute() else Path(args.config))

    if args.smoke_test:
        log_path = run_smoke_test(cfg, repo_root=repo_root, log_session_id="smoke_test")
        print(f"SMOKE_TEST_OK | log={log_path}")
        return 0

    if args.video:
        cfg.capture.backend = "video"
        cfg.capture.video_path = args.video
    if args.no_gui:
        cfg.visualization.show_window = False

    pipeline = DMSPipeline(cfg=cfg, repo_root=repo_root)
    events = pipeline.run(max_frames=args.max_frames)
    print(f"RUN_DONE | session={pipeline.session_id} | events={len(events)} | log={pipeline.logger.log_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
