"""The Windows edition always uses the installed RSDB connection."""
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import xfmea
from test_xfmea_tester import FileSessionCase


class WindowsRsdbTests(FileSessionCase):
    def test_no_fallback_to_standalone_driver(self):
        with patch.dict(os.environ, XFMEA_BACKEND="offline"):
            data = xfmea.read_project(self.path, 1)
            self.assertEqual(data.items.get(1).name, "System 1")
            self.assertEqual(len(self.opens), 1)
            self.assertFalse(self.opens[0][2])

    def test_authenticated_copy_reopens_with_exact_keys(self):
        output = self.path.with_name("out.rsr23")
        with xfmea.edit_project_copy(self.path, output, project_id=1) as project:
            for value in ("P-Â°", "P-°", " P-° "):
                record = project.items.upsert(key="part_number", part_number=value, name=value)
                self.assertEqual(record.action, "created")
        saved = xfmea.read_project(output, 1)
        self.assertEqual(len(list(saved.items)), 4)
        self.assertEqual(saved.items.find_by_key(key="part_number", part_number="P-°").name, "P-°")
        self.assertEqual([entry[2] for entry in self.opens], [True, False])

    def test_delete_only_cause_in_copy(self):
        output = self.path.with_name("empty.rsr23")
        with xfmea.edit_project_copy(self.path, output, project_id=1) as project:
            project.causes.get(1).delete()
        self.assertEqual(list(xfmea.read_project(output, 1).causes), [])
        self.assertEqual(len(list(xfmea.read_project(self.path, 1).causes)), 1)

    def test_missing_worker_does_not_publish_copy(self):
        output = self.path.with_name("unavailable.rsr23")
        with patch("xfmea_rsdb.connect", side_effect=OSError("RSDB unavailable")):
            with self.assertRaisesRegex(OSError, "RSDB unavailable"):
                with xfmea.edit_project_copy(self.path, output, project_id=1):
                    self.fail("Worker unavailable")
        self.assertFalse(output.exists())


class PackageTests(unittest.TestCase):
    def test_windows_worker_is_present(self):
        import xfmea_rsdb
        self.assertTrue(Path(xfmea_rsdb.__file__).with_name("worker.ps1").is_file())
