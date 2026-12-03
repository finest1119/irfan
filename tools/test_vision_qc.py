"""Unit tests for tools/vision_qc.py (unittest; the API client is mocked)."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vision_qc as vq  # noqa: E402
from PIL import Image  # noqa: E402

GOOD = {"verdict": "PASS", "summary": "Looks fine.", "issues": [
    {"sheet_index": 1, "cell_or_time": "cell 3 / ~0:04", "category": "flicker_pop",
     "severity": "minor", "description": "small pop", "suggested_fix": "ease it"}]}


def resp(text=None, stop="end_turn", category=None):
    content = [NS(type="text", text=text)] if text is not None else []
    usage = NS(input_tokens=1000, output_tokens=500, cache_read_input_tokens=200,
               cache_creation_input_tokens=0, iterations=None)
    return NS(content=content, stop_reason=stop, stop_details=NS(category=category),
              usage=usage, model="claude-opus-5-5")


class FakeClient:
    def __init__(self, response=None, exc=None):
        self.calls = []
        outer = self

        class _M:
            def create(self, **kw):
                outer.calls.append(kw)
                if exc:
                    raise exc
                return response
        self.beta = NS(messages=_M())


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.sheet = d / "x sheet.jpg"
        Image.new("RGB", (3000, 1500), "gray").save(self.sheet)
        self.script = d / "hill fridge.post.md"
        self.script.write_text("# Hill fridge\nHook line.", encoding="utf-8")
        self.dir = d

    def tearDown(self):
        self.tmp.cleanup()

    def run_main(self, extra, client=None):
        out, err = io.StringIO(), io.StringIO()
        argv = ["--sheet", str(self.sheet), "--script", str(self.script), "--page", "ed"] + extra
        with redirect_stdout(out), redirect_stderr(err):
            rc = vq.main(argv, client_factory=(lambda: client) if client else vq.make_client)
        return rc, out.getvalue(), err.getvalue()


class TestDryRun(Base):
    def test_downscale_and_estimate(self):
        b64, w, h = vq.prepare_image(self.sheet)
        self.assertEqual((w, h), (2000, 1000))
        self.assertTrue(b64)
        rc, out, _ = self.run_main(["--dry-run"], client=FakeClient(exc=AssertionError("no call")))
        self.assertEqual(rc, 0)
        self.assertIn("2000x1000 -> ~2666 tokens", out)
        self.assertIn("dry run: no API call made", out)

    def test_estimate_usd(self):
        self.assertAlmostEqual(vq.estimate_usd(1_000_000, 0), 4.0)
        self.assertAlmostEqual(vq.estimate_usd(0, 1_000_000), 20.0)


class TestGuards(Base):
    def test_max_usd_guard(self):
        c = FakeClient(response=resp(json.dumps(GOOD)))
        rc, _, err = self.run_main(["--max-usd", "0.0001"], client=c)
        self.assertEqual(rc, 3)
        self.assertIn("exceeds --max-usd", err)
        self.assertEqual(c.calls, [])

    def test_missing_credentials_authentication_error(self):
        import anthropic
        try:
            import httpx2 as httpx  # anthropic 1.x transport
        except ImportError:
            import httpx  # anthropic 0.x (py3.9 venv)
        self._auth_err(anthropic, httpx)

    def _auth_err(self, anthropic, httpx):
        req = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
        exc = anthropic.AuthenticationError("bad", response=httpx.Response(401, request=req), body=None)
        rc, _, err = self.run_main([], client=FakeClient(exc=exc))
        self.assertEqual(rc, 1)
        self.assertIn("ant auth login", err)

    def test_missing_credentials_unresolved(self):
        exc = TypeError('"Could not resolve authentication method. Expected one of api_key..."')
        rc, _, err = self.run_main([], client=FakeClient(exc=exc))
        self.assertEqual(rc, 1)
        self.assertIn(vq.NO_CREDS_MSG, err)


class TestParsing(Base):
    def test_schema_parse_and_outputs(self):
        c = FakeClient(response=resp(json.dumps(GOOD)))
        rc, out, _ = self.run_main(["--out-dir", str(self.dir / "o")], client=c)
        self.assertEqual(rc, 0)
        self.assertIn("VERDICT: PASS", out)
        self.assertIn("cache read 200", out)
        kw = c.calls[0]
        self.assertEqual(kw["fallbacks"], "default")
        self.assertIn("server-side-fallback-2026-07-01", kw["betas"])
        self.assertEqual(kw["output_config"]["format"]["type"], "json_schema")
        self.assertEqual(kw["system"][0]["cache_control"], {"type": "ephemeral"})
        j = json.loads((self.dir / "o" / "hill fridge vision-qc.json").read_text())
        self.assertEqual(j["verdict"], "PASS")
        self.assertTrue((self.dir / "o" / "hill fridge vision-qc.md").is_file())

    def test_blocker_forces_fix(self):
        bad = json.loads(json.dumps(GOOD))
        bad["issues"][0]["severity"] = "blocker"
        self.assertEqual(vq.parse_response(resp(json.dumps(bad)))["verdict"], "FIX")

    def test_invalid_category_rejected(self):
        bad = json.loads(json.dumps(GOOD))
        bad["issues"][0]["category"] = "audio"
        with self.assertRaises(vq.QCError):
            vq.parse_response(resp(json.dumps(bad)))

    def test_bad_json(self):
        with self.assertRaises(vq.QCError):
            vq.parse_response(resp("not json"))

    def test_refusal(self):
        with self.assertRaises(vq.QCError) as cm:
            vq.parse_response(resp(None, stop="refusal", category="cyber"))
        self.assertIn("refused", str(cm.exception))
        rc, _, err = self.run_main([], client=FakeClient(response=resp(None, stop="refusal")))
        self.assertEqual(rc, 1)
        self.assertIn("refused", err)

    def test_max_tokens(self):
        with self.assertRaises(vq.QCError):
            vq.parse_response(resp('{"verdict":', stop="max_tokens"))


if __name__ == "__main__":
    unittest.main()
