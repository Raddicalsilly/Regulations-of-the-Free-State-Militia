# Regulations of the Free State Militia — Static Read-Only API

A public, read-only, independently verifiable interface to the Regulations of the
Free State Militia. Static JSON files only: no server, no account, no personal
information collected. Host the folder as-is on GitHub Pages or Hugging Face.

Source version: **2027-01-02**
- Regulations TXT SHA-256: `c3f7d3d490987e65e7b3c2c3ac19f970ab3ecdbe0af74404f54035f0522d81ee`
- Plain-reading dataset v1 SHA-256: `e682fbc155b38e839b8da485500de39fe1f2aa2314a4da809e13e0edd6a4dc97`
- License: CC0
- Canonical copies: https://huggingface.co/datasets/RaddicalSilly/Regulations-of-the-Free-State-Militia
  and https://github.com/Raddicalsilly/Regulations-of-the-Free-State-Militia

## Endpoints (static files)

| Path | Returns |
|---|---|
| `GET /api/v1/index.json` | API map and safeguards |
| `GET /api/v1/versions/current.json` | Current version date, hashes, sizes, counts |
| `GET /api/v1/sections/index.json` | Every section id, title, line range, SHA-256, cross-references |
| `GET /api/v1/sections/{id}.json` | One section, exact text — e.g. `13.5.5`, `1.3`, `appendix-h` |
| `GET /api/v1/sections/all.json` | Every section with text |
| `GET /api/v1/dataset.json` | Plain-reading dataset v1, all 214 records |
| `GET /api/v1/dataset/{id}.json` | One record — e.g. `TEXT-69`, `TEST-50` |
| `GET /api/v1/search/index.json` | Inverted index: token → section ids |
| `GET /api/v1/search/docs.json` | Section texts for client-side search |

Every response is an envelope: `{"source": {...version, hashes, safeguards...}, "data": {...}}`,
so any retrieved passage identifies exactly which version it came from. Cite a
passage by section id + Regulations SHA-256.

Numbering notes: Section 5 (Bill of Rights) restarts numbering per amendment;
those subsections are namespaced `5.amendment-{amendment}.{n}` (the Second
Amendment's §2.11 is `5.amendment-2.11`). Section 7 embeds Article I sections;
those are `7.article-{n}`. Appendices are `appendix-a` … `appendix-h` with
sub-entries like `appendix-d.73`. Directions sections are `directions.a` …
`directions.h`, with `directions.defaults` for THE DEFAULTS catalog.

## Safeguards

1. **Read-only.** This API publishes the Regulations; it cannot amend, suspend,
   or replace them. The published text is the source; the API is a means of
   accessing and checking it.
2. **No enforcement authority.** It cannot determine usurpers or authorize
   detention or enforcement.
3. **Version and hash in every response.** Retrieved text can be independently
   verified against the canonical TXT hash above.
4. **Free public access.** The complete Regulations remain freely available
   without using this API; the API supplements, never replaces, downloadable copies.
5. **No automatic notice.** Accessing, querying, or downloading this API does
   not by itself establish actual notice under §4.8.1.
6. **Publicly auditable.** `build_api.py` regenerates every file from the
   canonical TXT and dataset; anyone can rebuild and compare hashes.
7. **No account, no collection.** Static files require no registration and
   collect no personal information.

This is Tier 2 implementation — publication and accessibility — not a new
constitutional power. The API operator is not an authority over the Regulations.

## Rebuild

```
python3 build_api.py
```

Reads the final TXT/dataset from `../upload_next/final_both_repos/` and rewrites
`api/v1/`. On a new fold: update the source files, rerun, republish the folder;
the version date and hashes in every response update with it.
