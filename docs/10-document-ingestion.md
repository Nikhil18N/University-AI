# Document Ingestion

## Supported inputs
- PDF
- Text
- DOCX where supported
- Scanned PDF through OCR where necessary

## Processing
1. Validate file.
2. Calculate checksum.
3. Detect duplicate.
4. Extract text/layout.
5. Extract tables where possible.
6. Normalize headers/footers.
7. Preserve page numbers.
8. Create metadata.
9. Chunk content.
10. Generate embeddings.
11. Store vectors and metadata.
12. Mark document active only after successful indexing.

## Special cases
- Multi-column PDFs
- Tables
- Images
- Scanned pages
- 50–100+ page documents
- Broken text encoding

## Versioning
Do not overwrite an old document invisibly. Keep versions and active/inactive status.

### Handbook refresh (`backend/scripts/ingest_handbook_docs.py`)
Every handbook chunk carries `source_kind: handbook`, `source_file` and `source_version` (the file's content hash).
A refresh works one file at a time: an unchanged file whose active version is fully indexed is skipped; a changed
file is indexed as a new version beside the old one, verified (all chunks present, right version, searchable), and
only then is the old version retired (its chunks removed from the index, its document row kept as `inactive`).
Nothing is removed because of words in its text, so other uploads (for example one that mentions "2025-26") are
never touched. If indexing fails part-way (embedding quota), the partial new version is removed, the old version
stays searchable, and the refresh reports failure so it is retried; a retry re-indexes only the files that failed.
