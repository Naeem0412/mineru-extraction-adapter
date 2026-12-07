
import json
import hashlib
import zipfile
import posixpath


def normalize_from_zip(zip_path, output_path):
    with zipfile.ZipFile(zip_path, "r") as archive:
        names = set(archive.namelist())

        middle = json.loads(archive.read("middle_json.json"))
        structured = json.loads(archive.read("structured_content.json"))

        if len(middle["pages"]) != len(structured["pages"]):
            raise ValueError("Page count mismatch")

        blocks = []
        assets = []

        for page_idx, page in enumerate(middle["pages"]):
            structured_page = structured["pages"][page_idx]

            source_blocks = page.get("blocks", [])
            structured_blocks = structured_page.get("blocks", [])

            if len(source_blocks) != len(structured_blocks):
                raise ValueError(
                    f"Block count mismatch on page {page_idx}"
                )

            for position, block in enumerate(source_blocks):
                structured_block = structured_blocks[position]

                if block.get("type") != structured_block.get("type"):
                    raise ValueError(
                        f"Block type mismatch at page {page_idx}, "
                        f"position {position}"
                    )

                if block.get("bbox") != structured_block.get("bbox"):
                    raise ValueError(
                        f"Bounding box mismatch at page {page_idx}, "
                        f"position {position}"
                    )

                block_index = block.get("index", position)
                asset_refs = []

                image_path = structured_block.get("image_source")

                if image_path:
                    normalized_path = image_path.replace("\\", "/")

                    if (
                        normalized_path.startswith("/")
                        or ".." in normalized_path.split("/")
                        or posixpath.normpath(normalized_path) != normalized_path
                    ):
                        raise ValueError(
                            f"Unsafe asset path: {image_path}"
                        )

                    if image_path not in names:
                        raise FileNotFoundError(image_path)

                    image_bytes = archive.read(image_path)
                    digest = hashlib.sha256(image_bytes).hexdigest()

                    asset_id = f"asset-{len(assets) + 1}"

                    assets.append({
                        "asset_id": asset_id,
                        "path": image_path,
                        "asset_type": "image",
                        "page_idx": page_idx,
                        "block_index": block_index,
                        "size_bytes": len(image_bytes),
                        "sha256": digest,
                        "verified": True
                    })

                    asset_refs.append(asset_id)

                blocks.append({
                    "block_id": f"page-{page_idx + 1}-block-{block_index}",
                    "page_idx": page_idx,
                    "page_number": page_idx + 1,
                    "block_index": block_index,
                    "type": block.get("type"),
                    "bbox": block.get("bbox"),
                    "content": block.get("content"),
                    "structured_content": structured_block.get("content"),
                    "asset_refs": asset_refs
                })

        normalized = {
            "schema": "mineru.normalized_document",
            "schema_version": "3.0",
            "source": {
                "filename": "middle_json.json"
            },
            "pages": middle.get("pages", []),
            "blocks": blocks,
            "assets": assets,
            "audit": {
                "total_pages": len(middle["pages"]),
                "total_blocks": len(blocks),
                "total_assets": len(assets),
                "blocks_with_assets": sum(
                    bool(block["asset_refs"]) for block in blocks
                ),
                "all_assets_verified": all(
                    asset["verified"] for asset in assets
                )
            }
        }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(normalized, f, ensure_ascii=False, indent=2)

    return normalized
