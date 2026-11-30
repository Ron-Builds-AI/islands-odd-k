# Timestamps

Two fingerprint lists sit in this folder, each beside its OpenTimestamps proof.

- `SHA256SUMS_v1.0_2026-11-30.txt` lists the SHA-256 of the 16 files of version 1.0 as released. Its proof, `SHA256SUMS_v1.0_2026-11-30.txt.ots`, was made on 2026-11-30 and is complete: Bitcoin block 978,206, and block 978,207 by a second calendar.
- `SHA256SUMS_v1.0_2026-11-29.txt` is the list as first stamped, on 2026-11-29, before five small edits made ahead of the release: a comment in one checking script, the first line of the other, `CITATION.cff`, `.zenodo.json` and the README's sentences about the file list. Its proof, `SHA256SUMS_v1.0_2026-11-29.txt.ots`, is complete: Bitcoin block 978,111, and block 978,132 by a second calendar. The other 11 files, the note in `paper/` and the data among them, are unchanged since, so this proof dates them to 2026-11-29.

To check a list: run `ots verify timestamps/<list>.ots` with the list beside its proof, then, from the repository's root, `sha256sum -c timestamps/<list>`. On the 11-29 list the five edited files no longer match; the other 11 do.

Drafted with AI assistance and verified against my records. Reviewed and approved by Ron Hampton.
