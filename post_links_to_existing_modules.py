#!/usr/bin/env python3
"""
Post text headers and URL links into already existing Canvas modules.

Usage:
    # Preview what would be posted:
    python3 post_links_to_existing_modules.py --dry-run

    # Post to Canvas:
    python3 post_links_to_existing_modules.py

Requirements:
    pip install canvasapi

Setup:
    Put your Canvas API token in api_key.txt in this same directory.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path


CANVAS_API_URL = "https://canvas.calpoly.edu"
API_KEY_FILE = "api_key.txt"
COURSE_ID = 186042


@dataclass(frozen=True)
class ModuleItem:
    item_type: str
    title: str
    url: str | None = None


MODULES: list[dict] = [
    {
        "name": "Week 1: 6/21 - 6/27",
        "items": [
            ModuleItem("SubHeader", "LFM -"),
            ModuleItem("ExternalUrl", "Introduction to Positron", "https://youtu.be/XlAuRBjcOLM"),
            ModuleItem("ExternalUrl", "Video 1 - R Basics in Positron", "https://youtu.be/NVKJK0aOSkI"),
            ModuleItem("ExternalUrl", "Video 2 - dplyr - 1: Core Data Transformations", "https://youtu.be/vIAIBNC8PQg"),
            ModuleItem("ExternalUrl", "Video 3 - ggplot2 - 1: The Grammar of Graphics", "https://youtu.be/QfgaVCHHFJs"),
            ModuleItem("ExternalUrl", "Video 4 - dplyr - 2 & tidyr: Advanced Transformation", "https://youtu.be/v-ccffTcGAM"),
            ModuleItem("SubHeader", "Cycle 1 - CSV Coffee"),
            ModuleItem("ExternalUrl", "Extraction", "https://youtu.be/9T5Q0aWC7xc"),
            ModuleItem("ExternalUrl", "Transformation", "https://youtu.be/tdSSuHoq_a4"),
            ModuleItem("ExternalUrl", "Visualization", "https://youtu.be/3IhYwCnk0wE"),
        ],
    },
    {
        "name": "Week 2: 6/28 - 7/4",
        "items": [
            ModuleItem("SubHeader", "LFM - Data Wrangling and Visualization"),
            ModuleItem("ExternalUrl", "Video 5 - stringr: Working with Text Data", "https://youtu.be/_qOnLSQ8Qo0"),
            ModuleItem("ExternalUrl", "Video 6 - forcats: Working with Factors", "https://youtu.be/CljpCgqEyg8"),
            ModuleItem("ExternalUrl", "Video 7 - ggplot2 - 2: Advanced Visualization with Data Transformation", "https://youtu.be/AeNPx8O4gN4"),
            ModuleItem("ExternalUrl", "Video 8 - lubridate: Working with Dates and Times", "https://youtu.be/_m9q_yN0rdQ"),
            ModuleItem("SubHeader", "Cycle 2 - Excel NBA"),
            ModuleItem("ExternalUrl", "Extraction", "https://youtu.be/v6YEAjAfaxg"),
            ModuleItem("ExternalUrl", "Transformation", "https://youtu.be/icBETNPk3ZE"),
            ModuleItem("ExternalUrl", "Visualization", "https://youtu.be/wool1sEKzBM"),
        ],
    },
    {
        "name": "Week 3: 7/5 - 7/11",
        "items": [
            ModuleItem("SubHeader", "LFM - Programming Concepts"),
            ModuleItem("ExternalUrl", "Video 9 - Iterations - 1: Looping Structures", "https://youtu.be/vWOHzrYkX8s"),
            ModuleItem("ExternalUrl", "Video 10 - Control Structures: Conditional Logic", "https://youtu.be/6RfsuEl6Kdo"),
            ModuleItem("ExternalUrl", "Video 11 - Quarto Files and Functions: Defining and Using", "https://youtu.be/9QaP9QJp8wA"),
            ModuleItem("ExternalUrl", "Video 12 - Iterations - 2: Functional Programming with {purrr}", "https://youtu.be/1-DBqxkIZxY"),
            ModuleItem("SubHeader", "Cycle 3 - Wikipedia Counties"),
            ModuleItem("ExternalUrl", "Extraction", "https://youtu.be/rgzEEn91U0w"),
            ModuleItem("ExternalUrl", "Transformation", "https://youtu.be/Wb-lO1i821M"),
            ModuleItem("ExternalUrl", "Visualization", "https://youtu.be/T5mSR0gTs8Q"),
        ],
    },
    {
        "name": "Week 4: 7/12 - 7/18",
        "items": [
            ModuleItem("SubHeader", "LFM - Statistical Analysis"),
            ModuleItem("ExternalUrl", "Video 13 - Statistical Analysis Part 1", "https://www.youtube.com/watch?v=H4D0Ayhu2O0"),
            ModuleItem("ExternalUrl", "Video 14 - Statistical Analysis Part 2", "https://www.youtube.com/watch?v=OcWaEAeco1w"),
            ModuleItem("ExternalUrl", "Video 15 - Statistical Analysis Part 3", "https://www.youtube.com/watch?v=J_3eJwFSYRg"),
            ModuleItem("ExternalUrl", "Video 16 - Statistical Analysis Part 4", "https://www.youtube.com/watch?v=YLaUonNpUFs"),
            ModuleItem("SubHeader", "Cycle 4 - Weather"),
            ModuleItem("ExternalUrl", "Extraction Part 1", "https://youtu.be/xyPuI4VVoBs"),
            ModuleItem("ExternalUrl", "Extraction Part 2", "https://youtu.be/3REQSgWmEOI"),
            ModuleItem("ExternalUrl", "Extraction Part 3", "https://youtu.be/EYX2NKSWRtY"),
            ModuleItem("ExternalUrl", "Transformation", "https://youtu.be/AHvECDtBpk4"),
            ModuleItem("ExternalUrl", "Visualization", "https://youtu.be/umvLfPJRIuM"),
        ],
    },
    {
        "name": "Week 5: 7/19 - 7/25",
        "items": [
            ModuleItem("SubHeader", "LFM - Shiny"),
            ModuleItem("ExternalUrl", "Video 17 - What Is Shiny", "https://youtu.be/R6dNKgRN3ZM"),
            ModuleItem("ExternalUrl", "Video 18 - Widgets", "https://youtu.be/Qq1r6FLkbp8"),
            ModuleItem("ExternalUrl", "Video 19 - Outputs", "https://youtu.be/A91VjuHOFa4"),
            ModuleItem("SubHeader", "Cycle 5 - NBA GOATS"),
            ModuleItem("ExternalUrl", "Extraction", "https://youtu.be/dJAx3E67UJs"),
            ModuleItem("ExternalUrl", "Transformation", "https://youtu.be/kHpolNU7S_I"),
        ],
    },
]


def load_api_key() -> str:
    key_path = Path(__file__).resolve().parent / API_KEY_FILE
    if not key_path.exists():
        print(f"ERROR: API key file not found: {key_path}")
        sys.exit(1)

    token = key_path.read_text().strip()
    if not token:
        print(f"ERROR: {API_KEY_FILE} is empty.")
        sys.exit(1)

    return token


def get_canvas_class():
    try:
        from canvasapi import Canvas
    except ImportError:
        print("ERROR: canvasapi not installed. Run: pip install canvasapi")
        sys.exit(1)

    return Canvas


def get_existing_modules(course) -> dict[str, object]:
    modules_by_name = {}
    for module in course.get_modules():
        modules_by_name[module.name] = module
    return modules_by_name


def get_existing_item_state(module) -> tuple[set[tuple[str | None, str | None, str | None]], int]:
    keys = set()
    positions = []
    for item in module.get_module_items():
        keys.add(
            (
                getattr(item, "type", None),
                getattr(item, "title", None),
                getattr(item, "external_url", None),
            )
        )
        position = getattr(item, "position", None)
        if isinstance(position, int):
            positions.append(position)
    return keys, (max(positions) + 1 if positions else 1)


def module_item_payload(item: ModuleItem, position: int) -> dict:
    if item.item_type == "SubHeader":
        return {
            "type": "SubHeader",
            "title": item.title,
            "position": position,
        }

    if item.item_type == "ExternalUrl":
        return {
            "type": "ExternalUrl",
            "title": item.title,
            "external_url": item.url,
            "new_tab": True,
            "position": position,
        }

    raise ValueError(f"Unsupported item type: {item.item_type}")


def item_key(item: ModuleItem) -> tuple[str, str, str | None]:
    return (item.item_type, item.title, item.url)


def print_plan() -> None:
    print(f"Course ID: {COURSE_ID}")
    print(f"Canvas URL: {CANVAS_API_URL}")
    print("")
    for module_spec in MODULES:
        print(f"MODULE: {module_spec['name']}")
        for item in module_spec["items"]:
            if item.item_type == "SubHeader":
                print(f"  [Text Header] {item.title}")
            else:
                print(f"  [External URL] {item.title} -> {item.url}")
        print("")


def post_items(dry_run: bool, allow_duplicates: bool) -> None:
    if dry_run:
        print("DRY RUN - No Canvas API calls will be made.")
        print_plan()
        return

    Canvas = get_canvas_class()
    canvas = Canvas(CANVAS_API_URL, load_api_key())
    course = canvas.get_course(COURSE_ID)
    modules_by_name = get_existing_modules(course)

    print(f"Connected to: {course.name} (ID: {COURSE_ID})")

    total_created = 0
    total_skipped = 0
    total_missing_modules = 0

    for module_spec in MODULES:
        module_name = module_spec["name"]
        module = modules_by_name.get(module_name)

        if module is None:
            total_missing_modules += 1
            print(f"\nMISSING MODULE: {module_name}")
            continue

        existing_keys, next_position = get_existing_item_state(module)

        print(f"\nMODULE: {module_name}")
        for item in module_spec["items"]:
            if not allow_duplicates and item_key(item) in existing_keys:
                total_skipped += 1
                print(f"  skipped existing: {item.title}")
                continue

            module.create_module_item(
                module_item=module_item_payload(item, next_position)
            )
            existing_keys.add(item_key(item))
            next_position += 1
            total_created += 1
            print(f"  created: {item.title}")

    print("\nDone.")
    print(f"  Created items: {total_created}")
    print(f"  Skipped existing items: {total_skipped}")
    print(f"  Missing modules: {total_missing_modules}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Post URL links and text headers into existing Canvas modules."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview the module items without calling the Canvas API.",
    )
    parser.add_argument(
        "--allow-duplicates",
        action="store_true",
        help="Post items even if an identical title/url item already exists.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    post_items(dry_run=args.dry_run, allow_duplicates=args.allow_duplicates)


if __name__ == "__main__":
    main()
