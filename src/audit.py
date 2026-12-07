
import hashlib
import math
import re
import zipfile


def audit_document(document, zip_path):
    blocks = document.get("blocks", [])
    assets = document.get("assets", [])
    pages = document.get("pages", [])

    checks = {}

    # 1. Page count
    checks["page_count"] = (
        len(pages) == document.get("audit", {}).get("total_pages")
    )

    # 2. Unique block IDs
    block_ids = [b.get("block_id") for b in blocks]
    checks["unique_block_ids"] = (
        None not in block_ids and
        len(block_ids) == len(set(block_ids))
    )

    # 3. Valid normalized bounding boxes
    valid_bboxes = True

    for block in blocks:
        bbox = block.get("bbox")

        if bbox is None:
            continue

        if not isinstance(bbox, list) or len(bbox) != 4:
            valid_bboxes = False
            break

        if not all(
            isinstance(x, (int, float))
            and math.isfinite(x)
            and 0 <= x <= 1
            for x in bbox
        ):
            valid_bboxes = False
            break

        x0, y0, x1, y1 = bbox

        if x0 > x1 or y0 > y1:
            valid_bboxes = False
            break

    checks["valid_bboxes"] = valid_bboxes

    # 4. Asset IDs and references
    asset_ids = [a.get("asset_id") for a in assets]
    known_ids = set(asset_ids)

    checks["unique_asset_ids"] = (
        None not in asset_ids and
        len(asset_ids) == len(known_ids)
    )

    referenced_ids = {
        ref
        for block in blocks
        for ref in block.get("asset_refs", [])
    }

    checks["valid_asset_references"] = (
        referenced_ids.issubset(known_ids)
    )

    checks["no_unused_assets"] = (
        known_ids.issubset(referenced_ids)
    )

    # 5. ZIP paths, file existence, and SHA256
    asset_integrity = True

    with zipfile.ZipFile(zip_path, "r") as archive:
        zip_names = set(archive.namelist())

        for asset in assets:
            path = asset.get("path", "")
            normalized_path = path.replace("\\", "/")
            parts = normalized_path.split("/")

            safe_path = (
                bool(path)
                and not normalized_path.startswith("/")
                and not re.match(r"^[A-Za-z]:", normalized_path)
                and ".." not in parts
                and "\\" not in path
            )

            if not safe_path or path not in zip_names:
                asset_integrity = False
                break

            expected_hash = asset.get("sha256", "")

            if not re.fullmatch(r"[a-fA-F0-9]{64}", expected_hash):
                asset_integrity = False
                break

            actual_hash = hashlib.sha256(
                archive.read(path)
            ).hexdigest()

            if actual_hash.lower() != expected_hash.lower():
                asset_integrity = False
                break

    checks["assets_exist_and_hash_match"] = asset_integrity

    # 6. Table content preservation
    tables = [
        block for block in blocks
        if block.get("type") == "table"
    ]

    def contains_table_content(block):
        content = block.get("content", "")
        if isinstance(content, str):
            return bool(content.strip())

        if isinstance(content, list):
            return any(
                isinstance(item, dict)
                and bool(str(item.get("content", "")).strip())
                for item in content
            )

        return False

    checks["table_content_preserved"] = (
        bool(tables)
        and all(contains_table_content(table) for table in tables)
    )

    # 7. Table-to-image association
    checks["table_asset_linked"] = any(
        block.get("type") == "table"
        and bool(block.get("asset_refs"))
        for block in blocks
    )

    return {
        "checks": checks,
        "passed": sum(checks.values()),
        "total": len(checks),
        "overall": all(checks.values())
    }
