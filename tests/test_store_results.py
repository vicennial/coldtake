from coldtake.schemas import sha256_hex


def test_result_files_do_not_collide_across_namespaces(store):
    first = store.write_result_file("a:b__c", "X")
    second = store.write_result_file("a__b:c", "Y")

    assert first != second
    assert first.read_text(encoding="utf-8") == "X"
    assert second.read_text(encoding="utf-8") == "Y"


def test_result_file_preserves_legacy_digest_shaped_id(store):
    legacy = store.root / "results" / f"{sha256_hex('team:job')}.json"
    legacy.write_text("original", encoding="utf-8")

    store.write_result_file("team:job", "new")

    assert legacy.read_text(encoding="utf-8") == "original"
