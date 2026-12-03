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
