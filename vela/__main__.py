"""Local VELA inventory commands."""
import argparse
import json
from pathlib import Path
import sqlite3

from .assets import CONDITIONS
from .core import Missions
from .report import report

parser = argparse.ArgumentParser(description="VELA mission inventory")
parser.add_argument("database", type=Path)
parser.add_argument("workspace")
parser.add_argument("mission")
commands = parser.add_subparsers(dest="action", required=True)
commands.add_parser("create").add_argument("goal")
asset = commands.add_parser("asset")
asset.add_argument("key")
asset.add_argument("label")
asset.add_argument("--condition", choices=CONDITIONS, default="unknown")
asset.add_argument("--parent")
value = commands.add_parser("estimate")
value.add_argument("key")
value.add_argument("usd_cents", type=int)
value.add_argument("source")
commands.add_parser("inventory")
commands.add_parser("report").add_argument("output", type=Path)
args = parser.parse_args()
try:
    if args.action != "create" and not args.database.is_file():
        parser.error("Choose an existing VELA database")
    missions = Missions(args.database)
    context = args.workspace, args.mission
    if args.action == "create":
        missions.create(*context, args.goal)
    elif args.action == "asset":
        missions.add_asset(*context, args.key, args.label, parent=args.parent, condition=args.condition)
    elif args.action == "estimate":
        missions.estimate(*context, args.key, args.usd_cents, args.source)
    elif args.action == "report":
        if args.output.suffix.lower() != ".html":
            parser.error("Choose a new .html file")
        text = report(missions.inventory(*context))
        with args.output.open("x", encoding="utf-8") as output:
            output.write(text)
    else:
        print(json.dumps(missions.inventory(*context), indent=2))
except (ValueError, OSError, sqlite3.Error) as error:
    parser.error(str(error))
