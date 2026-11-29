import base64
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import unittest
import zlib


ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "parachute-capture.py"
PRIVATE = "hidden-credential-value"
FAKE = """#!{python}
import json
import os
from pathlib import Path
import sys
Path(os.environ["TEST_ARGS"]).write_text(json.dumps(sys.argv[1:]))
print(os.environ["TEST_PAYLOAD"])
print("do not expose sensitive stderr", file=sys.stderr)
sys.exit(int(os.environ.get("TEST_EXIT", "0")))
"""


class CaptureTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)
        self.output = self.root / "plan.html"
        self.fake = self.root / "fake-whm"
        self.fake.write_text(FAKE.format(python=sys.executable))
        self.fake.chmod(0o700)

    def run_whm(self, payload, code=0):
        return subprocess.run(
            [sys.executable, str(HELPER), "--whmapi", str(self.fake), "--output", str(self.output)],
            env={**os.environ, "TEST_PAYLOAD": json.dumps(payload), "TEST_EXIT": str(code),
                 "TEST_ARGS": str(self.root / "args.json")}, capture_output=True, text=True)

    def seed(self):
        html = self.output.read_text()
        self.assertNotIn(PRIVATE, html)
        seed = re.search(r'<script type="application/json" id="starting-inventory">([^<]+)</script>', html)
        return json.loads(seed.group(1))

    def test_realistic_whm_capture_and_private_output(self):
        result = self.run_whm({"metadata": {"result": 1}, "data": {"acct": [
            {"domain": "One.example.", "email": PRIVATE}, {"domain": "two.example", "user": PRIVATE}]}})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads((self.root / "args.json").read_text()), ["--output=json", "listaccts", "want=domain"])
        self.assertEqual(self.seed()["inventory"], {"data": {"acct": [{"domain": "one.example"}, {"domain": "two.example"}]}})
        self.assertEqual(stat.S_IMODE(self.output.stat().st_mode), 0o600)
        self.assertNotIn("do not expose", result.stdout + result.stderr)
        self.assertNotIn(PRIVATE, result.stdout + result.stderr)

    def test_failed_response_leaves_no_file(self):
        for payload, code in [
            ({"metadata": {"result": 0, "reason": PRIVATE}}, 0),
            ({"metadata": {"result": 1}, "data": {"acct": [{"domain": "<script>" + PRIVATE}]}}, 0),
            ({"metadata": {"result": 1}, "data": {"acct": []}}, 0),
            ({}, 1)
        ]:
            with self.subTest(payload=payload):
                result = self.run_whm(payload, code)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(self.output.exists())
                self.assertNotIn(PRIVATE, result.stdout + result.stderr)

    def test_preserves_existing_file(self):
        self.output.write_text("user file")
        result = self.run_whm({"metadata": {"result": 1}, "data": {"acct": [{"domain": "store.example"}]}})
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.output.read_text(), "user file")

    def test_forge_inventory_removes_private_fields_and_preserves_pagination_signal(self):
        source = self.root / "forge.json"
        source.write_text(json.dumps({"data": [{"attributes": {"name":"store.example", "aliases":["www.store.example"],
            "php_version":"php84", "deployment_url":PRIVATE}}], "links":{"next":PRIVATE}}))
        result = subprocess.run([sys.executable,str(HELPER),"--forge-json",str(source),"-o",str(self.output)], capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        captured = self.seed()
        self.assertEqual(captured["platform"], "forge")
        self.assertEqual(captured["inventory"], {"sites":[{"name":"store.example","aliases":["www.store.example"],"php_version":"php84"}], "links":{"next":True}})

    def test_template_matches_current_planner(self):
        text = HELPER.read_text(encoding="utf-8")
        data = re.search(r'^TEMPLATE = b"([A-Za-z0-9+/=]+)"$', text, flags=re.MULTILINE).group(1)
        self.assertEqual(zlib.decompress(base64.b64decode(data)).decode("utf-8"), (ROOT / "hosting.html").read_text(encoding="utf-8"))
