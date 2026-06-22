#!/usr/bin/env python3
"""
canvas_module_creator.py
========================
Reads a YAML configuration file from the classes/ directory and
generates Canvas LMS modules with structured text headers.

Usage:
    # Preview (no API calls):
    python canvas_module_creator.py stat252_spring2026.yaml --dry-run

    # Create modules on Canvas:
    python canvas_module_creator.py stat252_spring2026.yaml

Requirements:
    pip install canvasapi pyyaml

Setup:
    1. Place your Canvas API token in api_key.txt (same directory
       as this script). The file should contain only the token.
    2. Set the Canvas course ID in the COURSE_IDS section below.
    3. Place YAML config files in the classes/ directory.

Author: Dr. Immanuel Williams
        Statistics Department, Cal Poly San Luis Obispo
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

import yaml

try:
    from canvasapi import Canvas
    CANVASAPI_AVAILABLE = True
except ImportError:
    CANVASAPI_AVAILABLE = False


# ╔════════════════════════════════════════════════════════════╗
# ║                  CONFIGURATION SECTION                    ║
# ╠════════════════════════════════════════════════════════════╣
# ║  Edit the values below to match your setup.               ║
# ╚════════════════════════════════════════════════════════════╝

# ── Canvas API ───────────────────────────────────────────────
CANVAS_API_URL = "https://canvas.calpoly.edu"
API_KEY_FILE = "api_key.txt"  # Plain-text file with your token

# ── Course IDs ───────────────────────────────────────────────
# Map each course name (must match the 'name' field in the YAML)
# to its Canvas course ID. Find your course ID in the Canvas URL:
#   https://calpoly.instructure.com/courses/<COURSE_ID>
#
# Example:
#   "STAT 252": 123456,
#   "STAT 331": 789012,
COURSE_IDS = {
    "STAT 252": 183860,   # <-- Replace None with your Canvas course ID
    # "STAT 331": None,
    # "STAT 324": None,
}

# ── Directory for YAML configs ───────────────────────────────
YAML_DIR = "classes"


# ──────────────────────────────────────────────────────────────
# API Key Loader
# ──────────────────────────────────────────────────────────────

def load_api_key() -> str:
    """
    Read the Canvas API token from api_key.txt.

    The file should contain a single line with the token and
    nothing else. Whitespace is stripped automatically.

    Returns
    -------
    str
        The API token.
    """
    script_dir = Path(__file__).resolve().parent
    key_path = script_dir / API_KEY_FILE

    if not key_path.exists():
        print(f"ERROR: API key file not found: {key_path}")
        print(f"       Create '{API_KEY_FILE}' in the same directory")
        print(f"       as this script with your Canvas API token.")
        sys.exit(1)

    token = key_path.read_text().strip()

    if not token:
        print(f"ERROR: '{API_KEY_FILE}' is empty. Add your Canvas API token.")
        sys.exit(1)

    return token


def get_course_id(course_name: str) -> int:
    """
    Look up the Canvas course ID from the COURSE_IDS dictionary.

    Parameters
    ----------
    course_name : str
        The course name as it appears in the YAML config.

    Returns
    -------
    int
        The Canvas course ID.
    """
    course_id = COURSE_IDS.get(course_name)

    if course_id is None:
        print(f"ERROR: No Canvas course ID set for '{course_name}'.")
        print(f"       Open canvas_module_creator.py and set it in")
        print(f"       the COURSE_IDS section near the top of the file.")
        print(f"")
        print(f"       Current COURSE_IDS entries:")
        for name, cid in COURSE_IDS.items():
            status = cid if cid else "(not set)"
            print(f"         \"{name}\": {status}")
        sys.exit(1)

    return course_id


# ──────────────────────────────────────────────────────────────
# YAML Loader
# ──────────────────────────────────────────────────────────────

def load_config(yaml_filename: str) -> dict:
    """
    Load and validate a YAML configuration file from the classes/
    directory.

    Parameters
    ----------
    yaml_filename : str
        Filename (not path) of the YAML file inside classes/.

    Returns
    -------
    dict
        Parsed configuration.
    """
    script_dir = Path(__file__).resolve().parent
    given = Path(yaml_filename)
    if given.is_absolute() or given.exists():
        yaml_path = given.resolve()
    else:
        yaml_path = script_dir / YAML_DIR / yaml_filename

    if not yaml_path.exists():
        print(f"ERROR: Config file not found: {yaml_path}")
        print(f"       Make sure the file is in the '{YAML_DIR}/' directory.")
        sys.exit(1)

    with open(yaml_path, "r") as f:
        config = yaml.safe_load(f)

    # Validate required keys
    required = ["quarter", "course", "module_defaults", "weeks"]
    for key in required:
        if key not in config:
            print(f"ERROR: Missing required key '{key}' in {yaml_filename}.")
            sys.exit(1)

    return config


# ──────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────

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
# Canvas API Interaction
# ──────────────────────────────────────────────────────────────

def create_modules(config: dict, dry_run: bool = False):
    """
    Create Canvas modules and text headers from the config.

    The API key is read from api_key.txt and the course ID is
    looked up from the COURSE_IDS section at the top of this file.

    Parameters
    ----------
    config : dict
        Parsed YAML configuration.
    dry_run : bool
        If True, print what would be created without calling the API.
    """
    course_name = config["course"]["name"]
    quarter_name = config["quarter"]["name"]

    if not dry_run:
        # Resolve course ID from COURSE_IDS section
        course_id = get_course_id(course_name)

        if not CANVASAPI_AVAILABLE:
            print("ERROR: canvasapi not installed. Run: pip install canvasapi")
            sys.exit(1)

        # Read API key from file
        api_key = load_api_key()

        canvas = Canvas(CANVAS_API_URL, api_key)
        course = canvas.get_course(course_id)
        print(f"Connected to: {course.name} (ID: {course_id})")
        print(f"API URL:      {CANVAS_API_URL}")
        print(f"API key:      {API_KEY_FILE} (loaded)")
    else:
        print("=" * 60)
        print("  DRY RUN — No Canvas API calls will be made")
        print(f"  Course:   {course_name}")
        print(f"  Quarter:  {quarter_name}")
        print(f"  API key:  {API_KEY_FILE} (not read in dry-run)")

        # Show course ID status even in dry run
        cid = COURSE_IDS.get(course_name)
        if cid:
            print(f"  Course ID: {cid}")
        else:
            print(f"  Course ID: (not set — update COURSE_IDS before running)")
        print("=" * 60)

    # ── General Information module (position 1) ──
    gen_info = config.get("general_info_module")
    if gen_info:
        gi_title = gen_info.get("title", "General Information")
        gi_headers = gen_info.get("headers", [])
        if dry_run:
            print(f"\n{'─' * 50}")
            print(f"MODULE: {gi_title}")
            print(f"  Items:")
            for i, item in enumerate(gi_headers, 1):
                print(f"    {i}. [Text Header] {item}")
        else:
            gi_module = course.create_module(
                module={"name": gi_title, "position": 1}
            )
            print(f"\n✓ Created module: {gi_title}")
            for position, item_title in enumerate(gi_headers, 1):
                gi_module.create_module_item(
                    module_item={
                        "type": "SubHeader",
                        "title": item_title,
                        "position": position,
                    }
                )
                print(f"  + {item_title}")

    for week in config["weeks"]:
        week_num = week["week"]
        date_range = format_date_range(week["start"], week["end"])
        topic = week.get("topic", "")

        # Module title: "Week 1: March 30 – April 3"
        module_title = f"Week {week_num}: {date_range}"

        # Build text header items
        items = build_module_items(week, config)

        # Position is offset by 1 if a general info module is present
        position = week_num + (1 if gen_info else 0)

        if dry_run:
            print(f"\n{'─' * 50}")
            print(f"MODULE: {module_title}")
            if topic:
                print(f"  Topic: {topic}")
            print(f"  Items:")
            for i, item in enumerate(items, 1):
                print(f"    {i}. [Text Header] {item}")
        else:
            # Create the module on Canvas
            module = course.create_module(
                module={
                    "name": module_title,
                    "position": position,
                }
            )
            print(f"\n✓ Created module: {module_title}")

            # Create text header items within the module
            for pos, item_title in enumerate(items, 1):
                module.create_module_item(
                    module_item={
                        "type": "SubHeader",
                        "title": item_title,
                        "position": pos,
                    }
                )
                print(f"  + {item_title}")

    # ── Summary ──
    gi_count = len(gen_info.get("headers", [])) if gen_info else 0
    total_modules = len(config["weeks"]) + (1 if gen_info else 0)
    total_items = gi_count + sum(
        len(build_module_items(w, config)) for w in config["weeks"]
    )

    print(f"\n{'=' * 50}")
    if dry_run:
        print("DRY RUN COMPLETE")
    else:
        print("CREATION COMPLETE")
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
        epilog=f"""
Setup:
  1. Put your Canvas API token in '{API_KEY_FILE}'
     (same directory as this script, one line, no quotes).

  2. Set your Canvas course ID in the COURSE_IDS dict
     at the top of this script.

  3. Place YAML config files in the '{YAML_DIR}/' directory.

Examples:
  # Preview what will be created (no API calls):
  python canvas_module_creator.py stat252_spring2026.yaml --dry-run

  # Create modules on Canvas:
  python canvas_module_creator.py stat252_spring2026.yaml

File Structure:
  canvas_module_creator.py   ← this script
  api_key.txt                ← your Canvas API token
  {YAML_DIR}/
    stat252_spring2026.yaml  ← course config
    stat331_spring2026.yaml  ← another course (optional)
        """,
    )
    parser.add_argument(
        "config",
        help=f"YAML filename inside the '{YAML_DIR}/' directory.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview module structure without creating anything on Canvas.",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    # Load config from classes/ directory
    config = load_config(args.config)

    # Create modules (API key and course ID are resolved internally)
    create_modules(config=config, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
