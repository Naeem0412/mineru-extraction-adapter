
import copy
import hashlib
import json
import zipfile

from src.audit import audit_document


def make_fixture(tmp_path):
    image = b"fake-image-content"
    image_hash = hashlib.sha256(image).hexdigest()

    zip_path = tmp_path / "sample.zip"

    with zipfile.ZipFile(zip_path, "w") as z:
        z.writestr("images/table.jpg", image)

    document = {
        "pages": [{"page_idx": 0}],
        "blocks": [
            {
                "block_id": "page-1-block-0",
                "type": "table",
                "bbox": [0.1, 0.1, 0.9, 0.9],
                "content": "<table><tr><td>Test</td></tr></table>",
                "asset_refs": ["asset-1"]
            }
        ],
        "assets": [
            {
                "asset_id": "asset-1",
                "path": "images/table.jpg",
                "sha256": image_hash
            }
        ],
        "audit": {"total_pages": 1}
    }

    return document, str(zip_path)


def test_valid_document_passes(tmp_path):
    document, zip_path = make_fixture(tmp_path)

    result = audit_document(document, zip_path)

    assert result["overall"] is True


def test_invalid_hash_fails(tmp_path):
    document, zip_path = make_fixture(tmp_path)
    document["assets"][0]["sha256"] = "0" * 64

    result = audit_document(document, zip_path)

    assert result["checks"]["assets_exist_and_hash_match"] is False


def test_missing_asset_fails(tmp_path):
    document, zip_path = make_fixture(tmp_path)
    document["assets"][0]["path"] = "images/missing.jpg"

    result = audit_document(document, zip_path)

    assert result["checks"]["assets_exist_and_hash_match"] is False


def test_invalid_bbox_fails(tmp_path):
    document, zip_path = make_fixture(tmp_path)
    document["blocks"][0]["bbox"] = [0, 0, 1.5, 1]

    result = audit_document(document, zip_path)

    assert result["checks"]["valid_bboxes"] is False


def test_unknown_asset_reference_fails(tmp_path):
    document, zip_path = make_fixture(tmp_path)
    document["blocks"][0]["asset_refs"] = ["unknown-asset"]

    result = audit_document(document, zip_path)

    assert result["checks"]["valid_asset_references"] is False


def test_unused_asset_fails(tmp_path):
    document, zip_path = make_fixture(tmp_path)
    document["assets"].append({
        "asset_id": "asset-2",
        "path": "images/table.jpg",
        "sha256": document["assets"][0]["sha256"]
    })

    result = audit_document(document, zip_path)

    assert result["checks"]["no_unused_assets"] is False


def test_duplicate_block_ids_fail(tmp_path):
    document, zip_path = make_fixture(tmp_path)
    document["blocks"].append(copy.deepcopy(document["blocks"][0]))

    result = audit_document(document, zip_path)

    assert result["checks"]["unique_block_ids"] is False


def test_unsafe_path_fails(tmp_path):
    document, zip_path = make_fixture(tmp_path)
    image = b"fake-image-content"

    with zipfile.ZipFile(zip_path, "w") as z:
        z.writestr("../evil.jpg", image)

    document["assets"][0]["path"] = "../evil.jpg"

    result = audit_document(document, zip_path)

    assert result["checks"]["assets_exist_and_hash_match"] is False
