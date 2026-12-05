import hashlib
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from config import Config
from model import DEFAULT_MANIFEST, MANIFEST_SHA256, MODEL_ID, REVISION, verify_files, verify_snapshot


class ReleaseTests(unittest.TestCase):
    def test_release_manifest_keeps_the_verified_model_id_and_weights(self):
        raw = DEFAULT_MANIFEST.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), MANIFEST_SHA256)
        manifest = json.loads(raw)
        self.assertEqual((manifest["repository"], manifest["revision"]), (MODEL_ID, REVISION))
        self.assertEqual(len(manifest["files"]), 14)
        self.assertGreater(sum(record["size"] for record in manifest["files"].values()), 18_000_000_000)

    def test_snapshot_checks_contents_inventory_and_file_type(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            snapshot = root / "snapshot"
            snapshot.mkdir()
            weights = snapshot / "weights"
            record = {weights.name: {"size": 4, "sha256": hashlib.sha256(b"ABCD").hexdigest()}}
            weights.write_bytes(b"ABCD")
            verify_files(snapshot, record)
            (snapshot / "extra").touch()
            with self.assertRaises(ValueError):
                verify_files(snapshot, record)
            (snapshot / "extra").unlink()
            weights.write_bytes(b"ABCE")
            with self.assertRaises(ValueError):
                verify_files(snapshot, record)
            weights.rename(root / "elsewhere")
            (root / "elsewhere").write_bytes(b"ABCD")
            weights.symlink_to(root / "elsewhere")
            with self.assertRaises(ValueError):
                verify_files(snapshot, record)
            with self.assertRaises(ValueError):
                verify_snapshot(snapshot, root / "elsewhere")

    def test_snapshot_and_port_must_be_explicit(self):
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(ValueError):
                Config.from_env()
        with patch.dict("os.environ", {"FOSTER_SNAPSHOT_DIR": "/checkpoint", "FOSTER_MODEL_PORT": "9000"}, clear=True):
            self.assertEqual(Config.from_env(), Config(Path("/checkpoint"), 9000))
        with patch.dict("os.environ", {"FOSTER_SNAPSHOT_DIR": "/checkpoint", "FOSTER_MODEL_PORT": "65536"}, clear=True):
            with self.assertRaises(ValueError):
                Config.from_env()
