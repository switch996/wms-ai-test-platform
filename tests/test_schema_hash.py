import unittest

from apps.tools.schema_extractor import structural_schema_hash


class SchemaHashTest(unittest.TestCase):
    def test_structural_schema_hash_ignores_runtime_metadata(self):
        first = {
            "schemaVersion": "1.0",
            "system": "WMS",
            "capturedAt": "2026-06-30T09:00:00+08:00",
            "route": "/stock/list",
            "searchForm": {"fields": [{"name": "sku", "selector": {"primary": "#sku"}}]},
        }
        second = {
            "schemaVersion": "1.0",
            "system": "WMS",
            "capturedAt": "2026-06-30T10:00:00+08:00",
            "route": "/stock/list",
            "searchForm": {"fields": [{"name": "sku", "selector": {"primary": "#sku"}}]},
        }

        self.assertEqual(structural_schema_hash(first), structural_schema_hash(second))

    def test_structural_schema_hash_changes_when_structure_changes(self):
        first = {
            "schemaVersion": "1.0",
            "capturedAt": "2026-06-30T09:00:00+08:00",
            "searchForm": {"fields": [{"name": "sku"}]},
        }
        second = {
            "schemaVersion": "1.0",
            "capturedAt": "2026-06-30T09:00:00+08:00",
            "searchForm": {"fields": [{"name": "sku"}, {"name": "owner"}]},
        }

        self.assertNotEqual(structural_schema_hash(first), structural_schema_hash(second))
