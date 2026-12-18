from pathlib import Path

from snagline.dedup import EventDeduplicator


def test_dedup_duplicate_detection():
    dedup = EventDeduplicator()
    payload = {"key": "val", "count": 1}
    assert not dedup.is_duplicate(payload)
    assert dedup.is_duplicate(payload)
    assert not dedup.is_duplicate({"key": "val", "count": 2})


def test_dedup_non_json_values() -> None:
    dedup = EventDeduplicator()
    payload = {"tags": {"a", "b", 3}, "data": [b"\xff", Path("log")]}
    assert not dedup.is_duplicate(payload)
    assert dedup.is_duplicate({"data": [b"\xff", Path("log")], "tags": {3, "b", "a"}})
    for value in (b"\xfe", "ff", Path("ff")):
        assert not dedup.is_duplicate({**payload, "data": [value, Path("log")]})
    assert not dedup.is_duplicate({**payload, "data": [b"\xff", "log"]})


def test_dedup_sets_are_order_independent() -> None:
    dedup = EventDeduplicator()
    # These integers collide in a small set, so insertion order can affect iteration.
    assert not dedup.is_duplicate({"tags": set([1, 9, 17])})
    assert dedup.is_duplicate({"tags": set([17, 9, 1])})
    assert not dedup.is_duplicate({"tags": [1, 9, 17]})
