import unittest
from datetime import datetime, timedelta, timezone

from tools import ghcr_retention as r

NOW = datetime(2026, 12, 13, tzinfo=timezone.utc)


def version(vid, days_ago, *tags, digest=None):
    created = (NOW - timedelta(days=days_ago)).isoformat().replace("+00:00", "Z")
    return {"id": vid, "name": digest or f"sha256:{vid:064x}", "created_at": created,
            "metadata": {"container": {"tags": list(tags)}}}


def sha(n, prefix="sha-"):
    return prefix + f"{n:040x}"


def image(vid, days_ago, tag):
    """A tagged index plus its platform and attestation children, as GHCR lists them."""
    index = version(vid, days_ago, tag)
    kids = [version(vid * 1000 + 1, days_ago), version(vid * 1000 + 2, days_ago)]
    return index, kids


def build(*specs):
    versions, children = [], {}
    for vid, days_ago, tag in specs:
        index, kids = image(vid, days_ago, tag)
        versions += [index, *kids]
        children[index["name"]] = [k["name"] for k in kids]
    return versions, children


def ids(deletions):
    return {v["id"] for v in deletions}


class RetentionTests(unittest.TestCase):
    def test_keeps_newest_per_family_independently(self):
        versions, children = build(*[(i + 1, i, sha(i)) for i in range(12)],
                                   *[(100 + i, i, sha(i, "dev-sha-")) for i in range(11)])
        deletions, summary = r.select_deletions(versions, 10, children, now=NOW)
        tagged = {v["id"] for v in deletions if r._tags(v)}
        self.assertEqual(tagged, {11, 12, 110})
        self.assertEqual(summary["production"], {"total": 12, "keep": 10, "delete": 2})
        self.assertEqual(summary["dev"], {"total": 11, "keep": 10, "delete": 1})

    def test_children_of_kept_images_are_never_deleted_even_when_old(self):
        versions, children = build(*[(i + 1, 30 + i, sha(i)) for i in range(3)])
        deletions, summary = r.select_deletions(versions, 10, children, now=NOW)
        self.assertEqual(deletions, [])
        self.assertEqual(summary["untagged"], {"total": 6, "keep": 6, "delete": 0})

    def test_children_of_deleted_images_are_deleted_with_them(self):
        versions, children = build((1, 1, sha(1)), (2, 2, sha(2)))
        deletions, _ = r.select_deletions(versions, 1, children, now=NOW)
        self.assertEqual(ids(deletions), {2, 2001, 2002})

    def test_shared_child_is_kept_if_a_kept_image_references_it(self):
        versions, children = build((1, 1, sha(1)), (2, 2, sha(2)))
        children[versions[3]["name"]].append(versions[1]["name"])  # old image shares kept child
        children[versions[0]["name"]].append(versions[4]["name"])  # kept image shares old child
        deletions, _ = r.select_deletions(versions, 1, children, now=NOW)
        self.assertEqual(ids(deletions), {2, 2002})

    def test_unreadable_indexes_mean_no_untagged_deletions(self):
        versions, _ = build((1, 30, sha(1)), (2, 40, sha(2)))
        deletions, summary = r.select_deletions(versions, 1, None, now=NOW)
        self.assertEqual(ids(deletions), {2})
        self.assertEqual(summary["untagged"]["delete"], 0)

    def test_orphan_untagged_only_deleted_after_minimum_age(self):
        versions = [version(1, 1), version(2, 8)]
        deletions, summary = r.select_deletions(versions, 10, {}, now=NOW)
        self.assertEqual(ids(deletions), {2})
        self.assertEqual(summary["untagged"], {"total": 2, "keep": 1, "delete": 1})

    def test_newest_image_is_never_deleted_even_if_listed_last(self):
        versions, children = build(*[(i + 1, 20 - i, sha(i)) for i in range(12)])
        deletions, _ = r.select_deletions(list(reversed(versions)), 10, children, now=NOW)
        self.assertNotIn(12, ids(deletions))
        self.assertEqual({v["id"] for v in deletions if r._tags(v)}, {1, 2})

    def test_unknown_tags_are_protected_with_children_and_latest_is_not(self):
        versions, children = build((1, 400, "v0.1.0"), (3, 400, sha(3)),
                                   *[(10 + i, i, sha(10 + i)) for i in range(10)])
        versions[3]["metadata"]["container"]["tags"].append("latest")
        deletions, summary = r.select_deletions(versions, 10, children, now=NOW)
        self.assertEqual(ids(deletions), {3, 3001, 3002})
        self.assertEqual(summary["protected"]["total"], 1)

    def test_mixed_family_tags_are_protected(self):
        self.assertEqual(r.classify(version(1, 400, sha(1), sha(1, "dev-sha-"))), "protected")

    def test_keep_must_be_positive(self):
        with self.assertRaises(ValueError):
            r.select_deletions([], 0, {}, now=NOW)


if __name__ == "__main__":
    unittest.main()
