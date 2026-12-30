import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from bridge_checkpoint import create_checkpoint, verify_checkpoint, git_snapshot


def example():
    return {"task": "issue-1", "source": "claude", "target": "codex",
            "revision": "1"*40, "summary": "Review the fix",
            "checks": [{"name": "unit", "result": "unknown", "evidence": "Not yet run"}],
            "context": ["duplicate", "duplicate", "unicode é🌟"]}


class CheckpointTests(unittest.TestCase):
    def test_roundtrip_and_dedup(self):
        raw = create_checkpoint(example())
        self.assertEqual(raw, create_checkpoint(example()))
        self.assertEqual(verify_checkpoint(raw)["context"], ["duplicate", "unicode é🌟"])

    def test_full_byte_budget(self):
        spec = example()
        spec["context"] = []
        base = len(create_checkpoint(spec))
        spec["context"] = ["\\\\\"é"*100, "x"]
        raw = create_checkpoint(spec, base+4)
        self.assertLessEqual(len(raw), base+4)
        self.assertEqual(verify_checkpoint(raw, base+4)["context"], ["x"])
        with self.assertRaises(ValueError):
            create_checkpoint(spec, base-1)

    def test_tampered_payload(self):
        obj = json.loads(create_checkpoint(example()))
        obj["payload"]["summary"] = "Modified"
        with self.assertRaises(ValueError):
            verify_checkpoint(json.dumps(obj).encode())

    def test_revision_and_sha256(self):
        spec = example()
        spec["revision"] = "a"*64
        raw = create_checkpoint(spec)
        self.assertEqual(verify_checkpoint(raw, expected_revision="a"*64)["revision"], "a"*64)
        with self.assertRaises(ValueError):
            verify_checkpoint(raw, expected_revision="b"*64)

    def test_reject_duplicate_keys_and_oversize(self):
        raw = create_checkpoint(example())
        with self.assertRaises(ValueError):
            verify_checkpoint(raw[:-1] + b',"schema":1}')
        with self.assertRaises(ValueError):
            verify_checkpoint(raw, len(raw)-1)

    def test_bad_metadata(self):
        for patch in ({"revision": "main"}, {"context": ["fine", 3]}, {"target": "claude"},
                      {"checks": [{"name": "test", "result": "verified", "evidence": "claimed"}]}):
            with self.assertRaises(ValueError):
                create_checkpoint({**example(), **patch})

    @unittest.skipUnless(shutil.which("git"), "Git unavailable")
    def test_actual_git_snapshot(self):
        for fmt in ("sha1", "sha256"):
            with self.subTest(fmt=fmt), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                def run(*args):
                    return subprocess.run(["git", "-C", tmp, *args], capture_output=True, check=True)
                run("init", "--object-format="+fmt)
                run("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                    "-c", "commit.gpgsign=false", "commit", "--allow-empty", "-m", "fixture")
                snap = git_snapshot(root)
                self.assertEqual(len(snap["revision"]), 40 if fmt=="sha1" else 64)
                self.assertFalse(snap["dirty"])
                (root/"untracked.txt").write_text("test")
                self.assertTrue(git_snapshot(root)["dirty"])
