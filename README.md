# MinerU PDF Extraction Adapter

**Owner:** Naeem Allala

## Overview
A reproducible adapter for processing MinerU PDF extraction
outputs into structured documents with page mapping, typed blocks,
asset references, and extraction auditing.

## Features
- Page and block normalization
- Bounding box preservation
- Table content preservation
- Asset manifest generation
- SHA256 verification
- Table-to-image association
- Safe asset path validation
- Automated extraction audit
- Pytest validation

## Project Structure
- src/: Adapter and audit modules
- tests/: Automated tests
- artifacts/: Generated JSON outputs
- examples/: Sample normalized output

## Environment
- Python 3.13.18
- MinerU 4.3.0
- Pytest 9.2.0
- Google Colab CPU runtime

## Run Tests

Install dependencies:

    pip install -r requirements.txt

Run tests:

    python -m pytest tests/ -v

## Validation Results
- Extraction audit: 9/9 passed
- Automated pytest suite: 8/8 passed

## Limitations
The current sample validates a table image asset and its association
with the corresponding table block.

The standalone image embedded in the test PDF has not yet been
verified as an independently extracted image asset.

The pytest suite currently validates the audit module using
synthetic fixtures, not the complete PDF-to-normalized-document pipeline.
