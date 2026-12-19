"""Local fixtures only. No account or network is required."""
import importlib.util
import os
from pathlib import Path
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("check", Path(__file__).with_name("check.py"))
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
p = check.PLAN


class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.page = {"version": p["previous"], "main_file_version": {
            "id": p["previous_id"], "is_primary": True}}
        self.old = {"id": p["previous_id"], "name": p["product"], "file": {"id": "123"},
                    "category": "main", "version": p["previous"], "is_primary": True}
        self.new = dict(self.old, version=p["version"], id="567", size_in_bytes=p["bytes"])

    def test_select_parent_instead_of_version_id(self):
        other = dict(self.old, id="321", is_primary=False, name="Source")
        self.assertEqual(check.target(self.page, [other, self.old]), "123")

    def test_duplicate_or_unknown_previous(self):
        for rows in ([], [self.old, self.old], [self.old, self.new],
                     [self.old, dict(self.new, category="archived")]):
            with self.assertRaises(SystemExit):
                check.target(self.page, rows)

    def test_changed_page_and_wrong_archive(self):
        with self.assertRaises(SystemExit):
            check.target(dict(self.page, version=p["version"]), [self.old])
        for bad in ({"category": "old_version"}, {"name": "Source ZIP"},
                    {"is_primary": False}, {"file": {"id": "bad/id"}}):
            with self.assertRaises(SystemExit):
                check.target(self.page, [dict(self.old, **bad)])

    def test_invalid_archive(self):
        with self.assertRaises(SystemExit):
            check.package(b"wrong zip", "", "sha256:" + p["sha256"])

    def test_reject_incomplete_inventory(self):
        with patch.object(check, "nexus", side_effect=[
            {"mod_files": [{"id": "123", "versions_count": 2}]}, {"versions": [self.old]}
        ]), self.assertRaises(SystemExit):
            check.inventory()

    def test_previous_download_and_receipt(self):
        with patch.dict(os.environ, VERSION_ID="567", FILE_ID="123"), \
                patch.object(check, "page", return_value=self.page), \
                patch.object(check, "inventory", return_value=[self.old, self.new]):
            check.receipt()
            self.old["category"] = "archived"
            with self.assertRaises(SystemExit):
                check.receipt()

    def test_missing_receipt_and_replays(self):
        with patch.dict(os.environ, VERSION_ID="", FILE_ID="123", MODE="publish",
                        GITHUB_RUN_ATTEMPT="2"), patch.object(check, "page", return_value=self.page), \
                patch.object(check, "inventory", return_value=[self.old]):
            with self.assertRaises(SystemExit):
                check.receipt()
            with self.assertRaises(SystemExit):
                check.inspect()

    def test_no_blind_retry_and_missing_key(self):
        with patch.dict(os.environ, NEXUSMODS_API_KEY=""), self.assertRaises(SystemExit):
            check.nexus("mod-files/123/versions", True)
        with patch.object(check, "page", return_value=self.page), \
                patch.object(check, "inventory", return_value=[self.old, self.new]), \
                patch.dict(os.environ, MODE="inspect"), patch.object(check, "emit") as output:
            check.inspect()
            output.assert_not_called()

    def test_wrong_game(self):
        with patch.object(check, "nexus", return_value={
            "name": p["product"], "game_scoped_id": p["page"], "status": "published",
            "game_id": "1", "id": p["mod_id"]
        }), self.assertRaises(SystemExit):
            check.page(p)


if __name__ == "__main__":
    unittest.main()