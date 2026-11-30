import tempfile
import unittest
from pathlib import Path

from app import create_app


class BikePartsAppTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp_dir.name) / "test_bike_parts.db"
        self.app = create_app(db_path=self.db_path)
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_index_loads_seeded_parts(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Shimano XT M8100", resp.data)

    def test_search_and_category_filter(self):
        resp = self.client.get("/?q=Maxxis&category=Wheels+%26+Tires")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Maxxis Minion DHF", resp.data)
        self.assertNotIn(b"RockShox Pike", resp.data)

    def test_create_edit_adjust_and_delete_part(self):
        create_resp = self.client.post(
            "/parts/new",
            data={
                "name": "PNW Loam Dropper Post",
                "category": "Frame & Pedals",
                "brand": "PNW",
                "sku": "PNW-DP-170",
                "price": "199.00",
                "stock": "7",
                "description": "170mm travel dropper seatpost.",
            },
            follow_redirects=True,
        )
        self.assertEqual(create_resp.status_code, 200)
        self.assertIn(b"PNW Loam Dropper Post", create_resp.data)

        parts = self.client.get("/api/parts?q=PNW").get_json()
        self.assertEqual(len(parts), 1)
        part_id = parts[0]["id"]

        adjust_resp = self.client.post(
            f"/parts/{part_id}/adjust-stock",
            data={"delta": "-2"},
            follow_redirects=True,
        )
        self.assertEqual(adjust_resp.status_code, 200)
        updated = self.client.get(f"/api/parts/{part_id}").get_json()
        self.assertEqual(updated["stock"], 5)

        edit_resp = self.client.post(
            f"/parts/{part_id}/edit",
            data={
                "name": "PNW Loam Dropper Post Gen 2",
                "category": "Frame & Pedals",
                "brand": "PNW",
                "sku": "PNW-DP-170",
                "price": "209.00",
                "stock": "5",
                "description": "Updated dropper post.",
            },
            follow_redirects=True,
        )
        self.assertEqual(edit_resp.status_code, 200)
        self.assertIn(b"PNW Loam Dropper Post Gen 2", edit_resp.data)

        delete_resp = self.client.post(
            f"/parts/{part_id}/delete",
            follow_redirects=True,
        )
        self.assertEqual(delete_resp.status_code, 200)
        missing = self.client.get(f"/api/parts/{part_id}")
        self.assertEqual(missing.status_code, 404)


if __name__ == "__main__":
    unittest.main()
