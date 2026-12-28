# damned_waters/tools/assets/tests/test_patience.py
# Purpose: a site that says "too many requests" (429) is waited for and asked again; any other refusal is passed on at once. What is kept in
# git isn't asked for at all, and may only be public domain.
import io
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import photos  # noqa: E402
import sketchfab  # noqa: E402


def refused(code):
    return urllib.error.HTTPError("https://example.test", code, "no", {}, None)


class PatienceTests(unittest.TestCase):
    def asked(self, fn, answers):
        with mock.patch("urllib.request.urlopen", side_effect=answers) as web, mock.patch("time.sleep") as rest:
            return fn("https://example.test"), web.call_count, rest.call_count

    def test_both_wait_and_ask_again(self):
        self.assertEqual(self.asked(sketchfab._get_json, [refused(429), refused(429), io.BytesIO(b'{"a": 1}')]), ({"a": 1}, 3, 2))
        self.assertEqual(self.asked(photos._slowly, [refused(429), io.BytesIO(b"picture")]), (b"picture", 2, 2))       # (and a rest after the picture)

    def test_another_refusal_is_passed_on_at_once(self):
        for fn in (sketchfab._get_json, photos._slowly):
            with self.assertRaises(urllib.error.HTTPError), mock.patch("time.sleep") as rest:
                with mock.patch("urllib.request.urlopen", side_effect=[refused(403)]):
                    fn("https://example.test")
            self.assertEqual(rest.call_count, 0)

    def test_what_is_kept_in_git_is_not_asked_for(self):
        kept = {p.stem for p in photos.KEPT.glob("*.jpg")}
        m = photos.manifest()
        self.assertEqual(kept, {k for k, e in m.items() if "wikimedia" in e["url"]})
        self.assertTrue(all(m[k]["license"] in ("pdm", "cc0") for k in kept))
        with tempfile.TemporaryDirectory() as d, mock.patch.object(photos, "manifest", return_value={k: m[k] for k in kept}):
            with mock.patch("urllib.request.urlopen", side_effect=AssertionError("asked the web")):
                self.assertEqual({p.stem for p in photos.fetch(Path(d))}, kept)


if __name__ == "__main__":
    unittest.main()
