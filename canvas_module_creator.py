#!/usr/bin/env python3
"""
canvas_module_creator.py
========================
Reads a YAML configuration file and generates Canvas LMS modules
with structured text headers for a 10-week quarter.

Usage:
    python canvas_module_creator.py stat252_spring2026.yaml

Requirements:
    pip install canvasapi pyyaml

Environment:
    Set CANVAS_API_URL and CANVAS_API_KEY as environment variables,
    or pass them as command-line arguments.

Author: Dr. Immanuel Williams
        Statistics Department, Cal Poly San Luis Obispo
"""

import argparse
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

import yaml

try:
    from canvasapi import Canvas
    CANVASAPI_AVAILABLE = True
except ImportError:
    CANVASAPI_AVAILABLE = False


# ──────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────

def load_config(yaml_path: str) -> dict:
    """Load and validate the YAML configuration file."""
    path = Path(yaml_path)
    if not path.exists():
        print(f"ERROR: Config file not found: {yaml_path}")
        sys.exit(1)

    with open(path, "r") as f:
        config = yaml.safe_load(f)

    # Validate required keys
    required = ["quarter", "course", "module_defaults", "weeks"]
    for key in required:
        if key not in config:
            print(f"ERROR: Missing required key '{key}' in config.")
            sys.exit(1)

    return config


def format_date_range(start_str: str, end_str: str) -> str:
    """
    Format a date range for the module title.
    Example: 'March 30 – April 3'
    """
    start = datetime.strptime(start_str, "%Y-%m-%d")
    end = datetime.strptime(end_str, "%Y-%m-%d")

    if start.month == end.month:
        return f"{start.strftime('%B %-d')} – {end.strftime('%-d')}"
    else:
        return f"{start.strftime('%B %-d')} – {end.strftime('%B %-d')}"


def get_holidays_for_week(holidays: list, week_start: str, week_end: str) -> list:
    """Return holidays that fall within a given week's date range."""
    ws = datetime.strptime(week_start, "%Y-%m-%d")
    we = datetime.strptime(week_end, "%Y-%m-%d")
    matches = []
    for h in holidays:
        hd = datetime.strptime(str(h["date"]), "%Y-%m-%d")
        if ws <= hd <= we:
            day_name = hd.strftime("%A")
            date_str = hd.strftime("%B %-d")
            label = f"🔴 {h['name']} — {day_name}, {date_str}"
            if h.get("note"):
                label += f" ({h['note']})"
            matches.append(label)
    return matches


def build_module_items(week: dict, config: dict) -> list:
    """
    Build the ordered list of text header titles for a module.

    Order:
      1. Holiday notices (if any fall in this week)
      2. Standard headers (Notes, Check-in Solutions, Homework)
      3. Lab (if applicable week)
      4. Exam (if applicable week)
      5. Custom headers (if any)
    """
    defaults = config["module_defaults"]
    week_num = week["week"]
    items = []

    # ── Holidays ──
    holidays = config.get("holidays", [])
    holiday_items = get_holidays_for_week(
        holidays, week["start"], week["end"]
    )
    items.extend(holiday_items)

    # ── Standard headers ──
    for header in defaults["standard_headers"]:
        items.append(header)

    # ── Lab (weeks 2, 4, 6, 8) ──
    if week_num in defaults.get("lab_weeks", []):
        items.append(defaults.get("lab_header", "Lab"))

    # ── Exam (weeks 3, 6, 9) ──
    if week_num in defaults.get("exam_weeks", []):
        items.append(defaults.get("exam_header", "Exam"))

    # ── Custom headers ──
    for custom in week.get("custom_headers", []):
        items.append(custom)

    return items


# ──────────────────────────────────────────────────────────────
# Canvas API interaction
# ──────────────────────────────────────────────────────────────

def create_modules(config: dict, api_url: str, api_key: str,
                   dry_run: bool = False):
    """
    Create Canvas modules and text headers from the config.

    Parameters
    ----------
    config : dict
        Parsed YAML configuration.
    api_url : str
        Canvas instance URL (e.g., https://calpoly.instructure.com).
    api_key : str
        Canvas API access token.
    dry_run : bool
        If True, print what would be created without calling the API.
    """
    course_id = config["course"].get("canvas_course_id")
    if not course_id and not dry_run:
        print("ERROR: 'canvas_course_id' is not set in the config.")
        print("       Set it in the YAML file or use --dry-run to preview.")
        sys.exit(1)

    if not dry_run:
        if not CANVASAPI_AVAILABLE:
            print("ERROR: canvasapi not installed. Run: pip install canvasapi")
            sys.exit(1)
        canvas = Canvas(api_url, api_key)
        course = canvas.get_course(course_id)
        print(f"Connected to course: {course.name} (ID: {course_id})")
    else:
        print("=" * 60)
        print("  DRY RUN — No Canvas API calls will be made")
        print("=" * 60)

    quarter_name = config["quarter"]["name"]
    course_name = config["course"]["name"]

    for week in config["weeks"]:
        week_num = week["week"]
        date_range = format_date_range(week["start"], week["end"])
        topic = week.get("topic", "")

        # Module title format: "Week 1: March 30 – April 3"
        module_title = f"Week {week_num}: {date_range}"

        # Build the list of text header items
        items = build_module_items(week, config)

        if dry_run:
            print(f"\n{'─' * 50}")
            print(f"MODULE: {module_title}")
            if topic:
                print(f"  Topic: {topic}")
            print(f"  Items:")
            for i, item in enumerate(items, 1):
                print(f"    {i}. [Text Header] {item}")
        else:
            # Create the module
            module = course.create_module(
                module={
                    "name": module_title,
                    "position": week_num,
                }
            )
            print(f"\n✓ Created module: {module_title}")

            # Create text header items within the module
            for position, item_title in enumerate(items, 1):
                module.create_module_item(
                    module_item={
                        "type": "SubHeader",
                        "title": item_title,
                        "position": position,
                    }
                )
                print(f"  + {item_title}")

    # ── Summary ──
    total_modules = len(config["weeks"])
    total_items = sum(
        len(build_module_items(w, config)) for w in config["weeks"]
    )

    print(f"\n{'=' * 50}")
    if dry_run:
        print(f"DRY RUN COMPLETE")
    else:
        print(f"CREATION COMPLETE")
    print(f"  Course:  {course_name} ({quarter_name})")
    print(f"  Modules: {total_modules}")
    print(f"  Items:   {total_items} text headers")
    print(f"{'=' * 50}")


# ──────────────────────────────────────────────────────────────
# CLI
# ──────────────────────────────────────────────────────────────

def parse_args():
    parser = argparse.ArgumentParser(
        description="Generate Canvas modules from a YAML config file.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Preview what will be created (no API calls):
  python canvas_module_creator.py stat252_spring2026.yaml --dry-run

  # Create modules on Canvas:
  python canvas_module_creator.py stat252_spring2026.yaml

  # Override API settings:
  python canvas_module_creator.py stat252_spring2026.yaml \\
      --api-url https://calpoly.instructure.com \\
      --api-key YOUR_TOKEN_HERE

Environment Variables:
  CANVAS_API_URL   Canvas instance URL
  CANVAS_API_KEY   Canvas API access token
        """,
    )
    parser.add_argument(
        "config",
        help="Path to the YAML configuration file.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview module structure without creating anything on Canvas.",
    )
    parser.add_argument(
        "--api-url",
        default=os.environ.get("CANVAS_API_URL", "https://calpoly.instructure.com"),
        help="Canvas API URL (default: $CANVAS_API_URL or calpoly.instructure.com).",
    )
    parser.add_argument(
        "--api-key",
        default=os.environ.get("CANVAS_API_KEY", ""),
        help="Canvas API token (default: $CANVAS_API_KEY).",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    # Load config
    config = load_config(args.config)

    # Validate API key if not dry run
    if not args.dry_run and not args.api_key:
        print("ERROR: No Canvas API key provided.")
        print("       Set CANVAS_API_KEY env var or use --api-key.")
        print("       Or use --dry-run to preview without an API key.")
        sys.exit(1)

    # Run
    create_modules(
        config=config,
        api_url=args.api_url,
        api_key=args.api_key,
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    main()
