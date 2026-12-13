import unittest
from datetime import datetime, timedelta, timezone

from tools import ghcr_retention as r

NOW = datetime(2026, 12, 13, tzinfo=timezone.utc)


def version(vid, days_ago, *tags):
    created = (NOW - timedelta(days=days_ago)).isoformat().replace("+00:00", "Z")
    return {"id": vid, "created_at": created, "metadata": {"container": {"tags": list(tags)}}}


def sha(n, prefix="sha-"):
    return prefix + f"{n:040x}"


class RetentionTests(unittest.TestCase):
    def test_keeps_newest_per_family_independently(self):
        prod = [version(i, i, sha(i)) for i in range(15)]
        dev = [version(100 + i, i, sha(i, "dev-sha-")) for i in range(12)]
        deletions, summary = r.select_deletions(prod + dev, keep=10, now=NOW)
        deleted = {v["id"] for v in deletions}
        self.assertEqual(deleted, set(range(10, 15)) | {110, 111})
        self.assertEqual(summary["production"], {"total": 15, "keep": 10, "delete": 5})
        self.assertEqual(summary["dev"], {"total": 12, "keep": 10, "delete": 2})

    def test_newest_image_is_never_deleted_even_if_listed_last(self):
        versions = [version(i, 20 - i, sha(i)) for i in range(12)]  # id 11 is newest
        deletions, _ = r.select_deletions(list(reversed(versions)), keep=10, now=NOW)
        self.assertNotIn(11, {v["id"] for v in deletions})
        self.assertEqual({v["id"] for v in deletions}, {0, 1})

    def test_unknown_tags_are_protected_and_latest_is_not(self):
        versions = [version(1, 400, "v0.1.0"), version(2, 400, sha(2), "keep-me"),
                    version(3, 400, sha(3), "latest")] + [version(10 + i, i, sha(10 + i)) for i in range(10)]
        deletions, summary = r.select_deletions(versions, keep=10, now=NOW)
        self.assertEqual({v["id"] for v in deletions}, {3})
        self.assertEqual(summary["protected"]["total"], 2)

    def test_untagged_only_deleted_after_minimum_age(self):
        versions = [version(1, 1), version(2, 8)]
        deletions, summary = r.select_deletions(versions, keep=10, now=NOW)
        self.assertEqual([v["id"] for v in deletions], [2])
        self.assertEqual(summary["untagged"], {"total": 2, "keep": 1, "delete": 1})

    def test_mixed_family_tags_are_protected(self):
        versions = [version(1, 400, sha(1), sha(1, "dev-sha-"))]
        self.assertEqual(r.classify(versions[0]), "protected")

    def test_keep_must_be_positive(self):
        with self.assertRaises(ValueError):
            r.select_deletions([], keep=0, now=NOW)


if __name__ == "__main__":
    unittest.main()
