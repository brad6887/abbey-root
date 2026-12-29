"""Offline faults before the installation commit point."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import fcntl
import json
import os
import subprocess

from scripts import health_publish as publisher, health_receive as receiver


class Delivery(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.root.chmod(0o750)
        self.path = self.root/"installed.json"
        self.path.write_bytes(b'{"previous":true}')
        self.path.chmod(0o640)

    def test_interrupted_replace(self):
        with patch.object(subprocess, "run") as validator, patch.object(os, "replace", side_effect=OSError):
            validator.return_value.stdout = b'{"replacement":true}'
            with self.assertRaises(OSError):
                receiver.install(self.root, b"{}")
        self.assertEqual(self.path.read_bytes(), b'{"previous":true}')
        self.assertEqual(list(self.root.iterdir()), [self.path])

    def test_contention_and_bad_storage(self):
        guard = os.open(self.root, os.O_DIRECTORY)
        try:
            fcntl.flock(guard, fcntl.LOCK_EX)
            with self.assertRaises(BlockingIOError):
                receiver.install(self.root, b"{}")
        finally:
            os.close(guard)
        self.path.chmod(0o644)
        with self.assertRaises(ValueError):
            receiver.previous(self.root)
        self.path.unlink()
        with self.assertRaises(FileNotFoundError):
            receiver.previous(self.root)
        self.path.symlink_to(self.root/"other")
        with self.assertRaises(OSError):
            receiver.previous(self.root)

    def test_bounded_delivery(self):
        with patch.object(subprocess, "run", side_effect=subprocess.TimeoutExpired("ssh", 10)) as child:
            with self.assertRaises(ValueError):
                publisher.deliver(b"x"*(publisher.LIMIT+1))
            child.assert_not_called()
            with self.assertRaises(subprocess.TimeoutExpired):
                publisher.deliver(b"{}")
            child.assert_called_once()
            self.assertEqual(child.call_args.kwargs["timeout"], 10)

    def test_central_deadline(self):
        import datetime as dt
        created = dt.datetime.fromisoformat("2026-12-28T23:59:00-06:00")
        at = int(created.timestamp()*1000)
        self.assertEqual(json.loads(publisher.encode({"today":{"created":at}}))["expires"], at+60000)
