"""Backend selection in the standalone Windows checkout."""
import os
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from xfmea import backends


class WindowsOfflineTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(backends, "sys", SimpleNamespace(platform="win32")))
        self.enterContext(patch.dict(os.environ))
        os.environ.pop("XFMEA_BACKEND", None)

    def test_windows_defaults_to_staged_copies(self):
        self.assertFalse(backends.use_rsdb())
        with patch.object(backends, "open_project") as live:
            with self.assertRaisesRegex(ValueError, "requires user_id"):
                with backends.edit_project_copy("in.rsr23", "out.rsr23", project_id=1):
                    self.fail("Offline writes require attribution")
            live.assert_not_called()

    def test_explicit_backend_selection(self):
        os.environ["XFMEA_BACKEND"] = "rsdb"
        self.assertTrue(backends.use_rsdb())
        os.environ["XFMEA_BACKEND"] = "offline"
        self.assertFalse(backends.use_rsdb())
        os.environ["XFMEA_BACKEND"] = "unknown"
        with self.assertRaises(ValueError):
            backends.use_rsdb()
