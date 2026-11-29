#!/usr/bin/env python3
"""Generate a private, offline hosting migration planner from a local inventory."""
# SPDX-License-Identifier: MIT
# MIT License
#
# Copyright (c) 2026 Parallax Web Services, Inc.
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

import argparse
import base64
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import zlib


WHM = "/usr/local/cpanel/bin/whmapi1"
SEED = '<script type="application/json" id="starting-inventory">null</script>'
MAX_JSON = 4 * 1024 * 1024


def hostname(value, wildcard=False):
    if not isinstance(value, str):
        return None
    host = value.strip().lower()
    if host.endswith("."):
        host = host[:-1]
    name = host[2:] if wildcard and host.startswith("*.") else host
    label = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    if len(name) <= 253 and all(re.fullmatch(label, part) for part in name.split(".")):
        return host
    return None


def parse_inventory(raw, platform):
    if len(raw) > MAX_JSON:
        raise ValueError("Inventory exceeds 4 MiB. Use separate smaller export files.")
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeError, ValueError):
        raise ValueError("The inventory response is not valid JSON.") from None
    if not isinstance(data, dict):
        raise ValueError("Expected a provider inventory object.")
    if platform == "cpanel":
        metadata = data.get("metadata")
        if not isinstance(metadata, dict) or str(metadata.get("result")) != "1":
            raise ValueError("WHM did not confirm a successful account listing. Check local WHM access.")
        acct = data.get("data")
        records = acct.get("acct") if isinstance(acct, dict) else None
    else:
        records = data.get("sites", data.get("data"))
    if not isinstance(records, list) or not 1 <= len(records) <= 5000:
        raise ValueError("Enter a successful list of 1 to 5,000 records for one server.")

    rows = []
    seen = set()
    for index, item in enumerate(records, 1):
        if platform == "forge" and isinstance(item, dict):
            item = item.get("attributes", item)
        key = "domain" if platform == "cpanel" else "name"
        domain = hostname(item.get(key)) if isinstance(item, dict) else None
        if not domain or domain in seen:
            raise ValueError(f"Record {index} needs a valid, unique primary hostname.")
        seen.add(domain)
        row = {key: domain}
        if platform == "forge":
            if isinstance(item.get("aliases"), list):
                aliases = [hostname(alias, wildcard=True) for alias in item["aliases"]]
                row["aliases"] = list(dict.fromkeys(alias for alias in aliases if alias and alias != domain))
            php = item.get("php_version")
            if isinstance(php, str) and re.fullmatch(r"(?:php[- ]?)?[0-9]{1,2}(?:\.[0-9]{1,2}){0,2}", php, re.IGNORECASE):
                row["php_version"] = php
        rows.append(row)
    if platform == "cpanel":
        return {"data": {"acct": rows}}
    links, meta = data.get("links"), data.get("meta")
    has_next = (isinstance(links, dict) and links.get("next")) or (isinstance(meta, dict) and meta.get("next_cursor"))
    return {"sites": rows, "links": {"next": bool(has_next)}}


def capture_command(executable):
    try:
        result = subprocess.run([executable, "--output=json", "listaccts", "want=domain"],
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=90, check=False)
    except FileNotFoundError:
        raise ValueError("WHM CLI was not found. Run this helper on your cPanel/WHM source server.") from None
    except subprocess.TimeoutExpired:
        raise ValueError("WHM did not finish its read-only account query within 90 seconds.") from None
    if result.returncode:
        raise ValueError("WHM could not list accounts. Run with a local identity authorized to list the accounts you need.")
    return result.stdout


def output_page(inventory, platform):
    template = zlib.decompress(base64.b64decode(TEMPLATE)).decode("utf-8")
    captured = {"platform": platform, "capturedAt": datetime.now(timezone.utc).isoformat(), "inventory": inventory}
    value = json.dumps(captured, ensure_ascii=True, separators=(",", ":"))
    value = value.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return template.replace(SEED, SEED.replace(">null<", ">" + value + "<"), 1)


def main():
    parser = argparse.ArgumentParser(
        description="Capture primary domains on your WHM server into a private Parachute migration planner.",
        epilog="Open the resulting HTML locally. It contains your site names. No accounts or files are moved.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--whmapi", default=WHM, metavar="PATH",
                      help=f"local WHM API executable (default: {WHM}); runs listaccts with the domain field only")
    mode.add_argument("--forge-json", metavar="FILE", type=Path,
                      help="instead read an existing Laravel Forge site-list JSON file")
    parser.add_argument("--output", "-o", default=Path("parachute-hosting-plan.html"), type=Path, metavar="FILE",
                        help="new private HTML file; defaults to parachute-hosting-plan.html")
    args = parser.parse_args()
    try:
        if args.forge_json is None:
            platform, raw = "cpanel", capture_command(args.whmapi)
        else:
            platform = "forge"
            with args.forge_json.open("rb") as stream:
                raw = stream.read(MAX_JSON + 1)
        inventory = parse_inventory(raw, platform)
        page = output_page(inventory, platform)
        try:
            fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            raise ValueError("The output already exists. Choose a new filename with --output.") from None
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as output:
                output.write(page)
        except OSError:
            args.output.unlink()
            raise
    except (ValueError, OSError) as exc:
        print("Capture failed. " + str(exc), file=sys.stderr)
        return 1
    count = len(inventory["data"]["acct"] if platform == "cpanel" else inventory["sites"])
    print(f"Wrote {args.output} ({count} site{'s' if count != 1 else ''}). Open this private HTML file in your browser.")
    return 0


# Bundled copy of hosting.html; regenerate with scripts/embed_planner.py.
TEMPLATE = b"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"

if __name__ == "__main__":
    sys.exit(main())
