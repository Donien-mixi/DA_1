#!/usr/bin/env python3
"""
Step-Gated Verification Runner for DA_1 (dms-verified-build-loop skill).

Implements Lauren Tan's deterministic verification layers for DA_1:
  - Gate A: Static Python syntax (compileall), YAML validation, and DA_1 architecture guardrails
  - Gate B: Automated pytest suite (unit + regression tests)
  - Gate C: Empirical runtime verification command (--verify-cmd) & artifact proof (--expect-file)

Exit code:
  0 -> ALL GATES PASSED (safe to advance to next step)
  1 -> ONE OR MORE GATES FAILED (must fix root cause and re-run before advancing)
"""

from __future__ import annotations

import argparse
import compileall
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple


@dataclass
class GateResult:
    name: str
    passed: bool
    details: str
    skipped: bool = False


def find_repo_root(start: Path) -> Path:
    current = start.resolve()
    for parent in [current, *current.parents]:
        if (parent / "AGENTS.md").exists() or (parent / ".agents").exists():
            return parent
    return current


def run_gate_syntax(repo_root: Path) -> GateResult:
    target_dirs = [repo_root / d for d in ("src", "scripts", "tests") if (repo_root / d).exists()]
    py_files: List[Path] = []
    for d in target_dirs:
        py_files.extend(d.rglob("*.py"))

    if not py_files:
        return GateResult(
            name="Gate A1: Python Syntax (compileall)",
            passed=True,
            skipped=True,
            details="No .py files yet in src/, scripts/, or tests/.",
        )

    failures: List[str] = []
    for d in target_dirs:
        ok = compileall.compile_dir(str(d), quiet=1, force=False)
        if not ok:
            failures.append(str(d.relative_to(repo_root)))

    if failures:
        return GateResult(
            name="Gate A1: Python Syntax (compileall)",
            passed=False,
            details=f"Syntax/compile errors found in: {', '.join(failures)}",
        )
    return GateResult(
        name="Gate A1: Python Syntax (compileall)",
        passed=True,
        details=f"Compiled {len(py_files)} Python file(s) with zero syntax errors.",
    )


def run_gate_yaml(repo_root: Path) -> GateResult:
    configs_dir = repo_root / "configs"
    yaml_files = list(configs_dir.rglob("*.yaml")) + list(configs_dir.rglob("*.yml")) if configs_dir.exists() else []
    if not yaml_files:
        return GateResult(
            name="Gate A2: YAML Config Validation",
            passed=True,
            skipped=True,
            details="No YAML files yet in configs/.",
        )

    try:
        import yaml  # type: ignore
    except ImportError:
        return GateResult(
            name="Gate A2: YAML Config Validation",
            passed=True,
            skipped=True,
            details=f"PyYAML not installed in current Python ({sys.executable}); skipped parsing {len(yaml_files)} YAML file(s).",
        )

    errors: List[str] = []
    for yf in yaml_files:
        try:
            with yf.open("r", encoding="utf-8") as fh:
                data = yaml.safe_load(fh)
            if data is None or not isinstance(data, dict):
                errors.append(f"{yf.relative_to(repo_root)}: top-level YAML must be a mapping/dict")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{yf.relative_to(repo_root)}: {exc}")

    if errors:
        return GateResult(
            name="Gate A2: YAML Config Validation",
            passed=False,
            details=" | ".join(errors),
        )
    return GateResult(
        name="Gate A2: YAML Config Validation",
        passed=True,
        details=f"Validated {len(yaml_files)} YAML config file(s).",
    )


def run_gate_architecture_guardrails(repo_root: Path) -> GateResult:
    """Enforce deterministic DA_1 engineering rules from AGENTS.md."""
    violations: List[str] = []

    # Rule 1: Event FSM code must not rely on wall-clock time.time() for durations
    events_dir = repo_root / "src" / "dms" / "events"
    if events_dir.exists():
        for pyf in events_dir.rglob("*.py"):
            content = pyf.read_text(encoding="utf-8", errors="ignore")
            if re.search(r"\btime\.time\s*\(", content):
                violations.append(
                    f"{pyf.relative_to(repo_root)}: uses time.time() — must use time.monotonic() or injected monotonic clock"
                )

    # Rule 2: Prevent mouth/yawn variable confusion ('YAW' vs 'MAR') in geometry module
    geometry_dir = repo_root / "src" / "dms" / "geometry"
    if geometry_dir.exists():
        for pyf in geometry_dir.rglob("*.py"):
            content = pyf.read_text(encoding="utf-8", errors="ignore")
            if re.search(r"\b(mouth_yaw|yawn_yaw|compute_yaw_ratio)\b", content, flags=re.IGNORECASE):
                violations.append(
                    f"{pyf.relative_to(repo_root)}: confusing YAW identifier for mouth/yawning — standardize on MAR"
                )

    # Rule 3: No raw video files accidentally placed inside src/, tests/, or configs/
    for protected in ("src", "tests", "configs"):
        pdir = repo_root / protected
        if pdir.exists():
            for ext in ("*.mp4", "*.avi", "*.mkv", "*.mov"):
                for bad in pdir.rglob(ext):
                    violations.append(
                        f"{bad.relative_to(repo_root)}: raw video file must not live in {protected}/"
                    )

    if violations:
        return GateResult(
            name="Gate A3: DA_1 Architecture Guardrails",
            passed=False,
            details="\n    - " + "\n    - ".join(violations),
        )
    return GateResult(
        name="Gate A3: DA_1 Architecture Guardrails",
        passed=True,
        details="All DA_1 architecture guardrails satisfied (monotonic timing, MAR/Yaw clarity, clean dirs).",
    )


def run_gate_pytest(
    repo_root: Path,
    test_target: str,
    require_tests: bool,
    python_exe: str,
) -> GateResult:
    tests_path = repo_root / test_target
    test_files = list(tests_path.rglob("test_*.py")) if tests_path.is_dir() else ([tests_path] if tests_path.exists() else [])

    if not test_files:
        if require_tests:
            return GateResult(
                name="Gate B: Automated Pytest Suite",
                passed=False,
                details=f"--require-tests set, but no test_*.py files found under '{test_target}'. Write tests first!",
            )
        return GateResult(
            name="Gate B: Automated Pytest Suite",
            passed=True,
            skipped=True,
            details=f"No test_*.py files yet under '{test_target}' (run with --require-tests once code exists).",
        )

    env = os.environ.copy()
    src_path = str(repo_root / "src")
    env["PYTHONPATH"] = f"{src_path}{os.pathsep}{env['PYTHONPATH']}" if env.get("PYTHONPATH") else src_path

    cmd = [python_exe, "-m", "pytest", "-q", str(tests_path)]
    proc = subprocess.run(cmd, cwd=str(repo_root), env=env, capture_output=True, text=True)
    combined = (proc.stdout + "\n" + proc.stderr).strip()
    summary_line = combined.splitlines()[-1] if combined else f"exit={proc.returncode}"

    if proc.returncode != 0:
        tail = "\n".join(combined.splitlines()[-20:])
        return GateResult(
            name="Gate B: Automated Pytest Suite",
            passed=False,
            details=f"pytest failed (exit {proc.returncode}):\n{tail}",
        )
    return GateResult(
        name="Gate B: Automated Pytest Suite",
        passed=True,
        details=f"PASS ({summary_line})",
    )


def run_gate_verify_cmd(
    repo_root: Path,
    verify_cmd: Optional[str],
    expect_files: List[str],
) -> GateResult:
    if not verify_cmd and not expect_files:
        return GateResult(
            name="Gate C: Empirical Runtime Proof",
            passed=True,
            skipped=True,
            details="No --verify-cmd or --expect-file provided for this step.",
        )

    env = os.environ.copy()
    src_path = str(repo_root / "src")
    env["PYTHONPATH"] = f"{src_path}{os.pathsep}{env['PYTHONPATH']}" if env.get("PYTHONPATH") else src_path

    details_parts: List[str] = []
    if verify_cmd:
        proc = subprocess.run(verify_cmd, cwd=str(repo_root), env=env, shell=True, capture_output=True, text=True)
        combined = (proc.stdout + "\n" + proc.stderr).strip()
        if proc.returncode != 0:
            tail = "\n".join(combined.splitlines()[-20:])
            return GateResult(
                name="Gate C: Empirical Runtime Proof",
                passed=False,
                details=f"Command failed (exit {proc.returncode}): `{verify_cmd}`\n{tail}",
            )
        last_line = combined.splitlines()[-1] if combined else "exit 0"
        details_parts.append(f"Command OK (`{verify_cmd}` -> {last_line})")

    missing_or_empty: List[str] = []
    for rel in expect_files:
        fpath = repo_root / rel
        if not fpath.exists():
            missing_or_empty.append(f"{rel} (missing)")
        elif fpath.is_file() and fpath.stat().st_size == 0:
            missing_or_empty.append(f"{rel} (empty 0 bytes)")

    if missing_or_empty:
        return GateResult(
            name="Gate C: Empirical Runtime Proof",
            passed=False,
            details=f"Expected output proof missing/empty: {', '.join(missing_or_empty)}",
        )

    if expect_files:
        details_parts.append(f"Verified {len(expect_files)} output artifact(s): {', '.join(expect_files)}")

    return GateResult(
        name="Gate C: Empirical Runtime Proof",
        passed=True,
        details=" | ".join(details_parts),
    )


def resolve_default_python(repo_root: Path) -> str:
    candidates = [
        repo_root / ".venv" / "Scripts" / "python.exe",
        repo_root / ".venv" / "bin" / "python",
    ]
    for cand in candidates:
        if cand.exists():
            return str(cand)
    return sys.executable


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run deterministic DA_1 step verification gates (Gate A / B / C)."
    )
    parser.add_argument("--step", default="Current Step", help="Label for the step being verified.")
    parser.add_argument("--tests", default="tests", help="Relative path to pytest directory or file (default: tests).")
    parser.add_argument(
        "--require-tests",
        action="store_true",
        help="Fail Gate B if no test_*.py files exist yet.",
    )
    parser.add_argument(
        "--verify-cmd",
        default=None,
        help="Runtime verification command to execute as empirical proof (Gate C).",
    )
    parser.add_argument(
        "--expect-file",
        action="append",
        default=[],
        help="Relative path of a non-empty file that must exist after --verify-cmd (repeatable).",
    )
    parser.add_argument(
        "--python",
        default=None,
        help="Python interpreter path to run pytest (default: project .venv if present, else current interpreter).",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    repo_root = find_repo_root(Path(__file__).parent)
    python_exe = args.python or resolve_default_python(repo_root)

    results: List[GateResult] = [
        run_gate_syntax(repo_root),
        run_gate_yaml(repo_root),
        run_gate_architecture_guardrails(repo_root),
        run_gate_pytest(repo_root, args.tests, args.require_tests, python_exe),
        run_gate_verify_cmd(repo_root, args.verify_cmd, args.expect_file),
    ]

    print(f"=== DA_1 STEP VERIFICATION GATE: {args.step} ===")
    print(f"Workspace : {repo_root}")
    print(f"Python    : {python_exe}")
    print("-" * 64)

    failed: List[GateResult] = []
    for res in results:
        tag = "SKIP" if res.skipped else ("PASS" if res.passed else "FAIL")
        print(f"[{tag}] {res.name}")
        print(f"       {res.details}")
        if not res.passed:
            failed.append(res)

    print("-" * 64)
    if failed:
        print(f"OVERALL: FAIL ({len(failed)} gate(s) failed) -> DO NOT ADVANCE TO NEXT STEP.")
        return 1

    print("OVERALL: PASS -> Step verified. Safe to record evidence and advance to next step.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
