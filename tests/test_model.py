import random
import unittest

from netdrift.model import drift, flatten, merge3, unflatten

BASE = {"hostname": "r1", "interfaces": {"eth0": {"mtu": 1500, "up": True}, "eth1": {"mtu": 1500}}, "ntp": ["10.0.0.1"]}


class FlattenTests(unittest.TestCase):
    def test_roundtrip(self):
        self.assertEqual(unflatten(flatten(BASE)), BASE)
        self.assertEqual(flatten(BASE)["interfaces/eth0/mtu"], 1500)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            flatten({"a/b": 1})
        with self.assertRaises(ValueError):
            unflatten({"a": 1, "a/b": 2})


class MergeTests(unittest.TestCase):
    def test_disjoint_changes_merge(self):
        base = flatten(BASE)
        ours = {**base, "interfaces/eth0/mtu": 9000}
        theirs = {**base, "hostname": "core1"}
        merged, conflicts = merge3(base, ours, theirs)
        self.assertEqual(conflicts, [])
        self.assertEqual(merged["interfaces/eth0/mtu"], 9000)
        self.assertEqual(merged["hostname"], "core1")

    def test_conflict_keeps_base_and_reports_both_sides(self):
        base = flatten(BASE)
        merged, conflicts = merge3(base, {**base, "hostname": "a"}, {**base, "hostname": "b"})
        self.assertEqual(merged["hostname"], "r1")
        self.assertEqual(conflicts, [{"path": "hostname", "base": "r1", "ours": "a", "theirs": "b"}])

    def test_delete_versus_change_conflicts(self):
        base = flatten(BASE)
        ours = {k: v for k, v in base.items() if k != "hostname"}
        _, conflicts = merge3(base, ours, {**base, "hostname": "b"})
        self.assertEqual(conflicts[0]["ours"], None)

    def test_same_change_on_both_sides_is_not_a_conflict(self):
        base = flatten(BASE)
        side = {**base, "hostname": "x"}
        merged, conflicts = merge3(base, side, dict(side))
        self.assertEqual((merged["hostname"], conflicts), ("x", []))

    def test_properties_on_random_configs(self):
        for seed in range(500):
            rng = random.Random(seed)
            base, ours, theirs = _cfg(rng), None, None
            ours, theirs = _edit(rng, base), _edit(rng, base)
            m1, c1 = merge3(base, ours, theirs)
            m2, c2 = merge3(base, theirs, ours)
            self.assertEqual(m1, m2, seed)  # same result in either order
            self.assertEqual([c["path"] for c in c1], [c["path"] for c in c2], seed)
            self.assertEqual(merge3(base, ours, ours), (ours, []), seed)  # same side twice
            self.assertEqual(merge3(base, ours, base), (ours, []), seed)  # one side untouched
            self.assertEqual(merge3(base, base, theirs), (theirs, []), seed)
            if not c1:  # a clean merge keeps every change that was made on one side only
                for path in set(ours) | set(theirs):
                    if ours.get(path, "-") != base.get(path, "-") and theirs.get(path, "-") == base.get(path, "-"):
                        self.assertEqual(m1.get(path, "-"), ours.get(path, "-"), (seed, path))


class DriftTests(unittest.TestCase):
    def test_kinds(self):
        intended = {"a": 1, "b": 2, "c": 3}
        actual = {"a": 1, "b": 9, "d": 4}
        self.assertEqual(drift(intended, actual), [
            {"path": "b", "kind": "changed", "intended": 2, "actual": 9},
            {"path": "c", "kind": "missing", "intended": 3, "actual": None},
            {"path": "d", "kind": "unexpected", "intended": None, "actual": 4},
        ])

    def test_no_drift_after_applying_intent(self):
        for seed in range(100):
            cfg = _cfg(random.Random(seed))
            self.assertEqual(drift(cfg, dict(cfg)), [])


def _cfg(rng):
    return {f"dev/{rng.randrange(4)}/p{rng.randrange(6)}": rng.choice([1, 2, 3, "x", True, None]) for _ in range(rng.randint(0, 12))}


def _edit(rng, base):
    out = dict(base)
    for _ in range(rng.randint(0, 4)):
        path = f"dev/{rng.randrange(4)}/p{rng.randrange(6)}"
        if path in out and rng.random() < 0.3:
            del out[path]
        else:
            out[path] = rng.choice([1, 2, 3, "x", True, None])
    return out


if __name__ == "__main__":
    unittest.main()
