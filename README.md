# The islands at odd k for the weights (1, k, 2): a length law

A short math note by Ronald Lee Hampton Jr., version 1.0. At the weights (1, k, 2) and odd k of at least 3, the vanishing pairs of the author's pass-sum note, together with three small zeros, fall into islands joined by two root swaps. The note proves that every island has exactly 2 v2(k+3) + 4 members, at every height. The proof is elementary: one invariant of the walk, and the 2-adic order.

The note is dated 27 November 2026 and revised 28 November 2026. The PDF has 12 pages.

## Status

From the note's own Status paragraph: it was drafted with an AI instrument; a second AI model that did not draft it checked it line by line and found no step that fails; and every identity and count in it was checked by exact computation over the ranges of its Section 5. No mathematician has read it. Counsel's review is pending. Each statement in the note says whether it is proved there, checked by exact computation over a named range, read from a named source, or inferred. The computations are evidence beside the proof, not proof. Nothing here is called new; the note's Section 6 says what the searches done found and did not find.

## What is here

| Path | What it is |
|---|---|
| `paper/NOTE_islands_odd_k_2026-11-27.tex` | The note, LaTeX source |
| `paper/NOTE_islands_odd_k_2026-11-27.pdf` | The note, 12 pages |
| `checks/note_numbers_2026-11-27.py` | Recomputes every computed number in the note, with exact Python integers and fractions |
| `checks/note_numbers_output_2026-11-27.txt` | What that script printed on 27 November 2026 |
| `checks/checker_recompute_2026-11-27.py` | The checking model's own recompute; it shares no code with the script above |
| `checks/checker_recompute_output_2026-11-27.txt` | What that script printed on 27 November 2026 |
| `checks/recheck_remark24_2026-11-28.py` | A recheck of Remark 2.4, written from the note's definitions |
| `checks/data/recount_islands.jsonl` | The recount of 27 November 2026: the islands it listed at each odd k from 3 to 2101, read by the first two scripts |
| `checks/data/recount_summary.tsv` | The same recount's summary, one row for each odd k, read by the first script |
| `SHA256SUMS.txt` | The SHA-256 of every other file here, except the files in `timestamps/` |
| `timestamps/` | The fingerprint lists stamped with OpenTimestamps, with their proofs; see `timestamps/TIMESTAMP.md` |

## Run the checks

The scripts use Python's standard library only, and they find their data beside themselves, so they run from any folder. They were run on Windows with Python 3.14. The Windows calls that lower their priority and cap their memory sit inside try blocks; the scripts were not run on other systems.

- `python checks/note_numbers_2026-11-27.py` rewrites `checks/note_numbers_output_2026-11-27.txt` beside itself. The start time, the run times and the memory figures change from run to run; the other lines print the same.
- `python checks/checker_recompute_2026-11-27.py` prints its output; compare it with `checks/checker_recompute_output_2026-11-27.txt`.
- `python checks/recheck_remark24_2026-11-28.py 5 41 4000000 150` checks the odd k from 5 to 41. Its four numbers are the first k, the last k, a bit cap and a time budget in seconds.

The two printed outputs and the two data files were written on Windows and keep its line ends (CR LF), so compare them with line ends ignored.

## Fingerprints

`SHA256SUMS.txt` lists the SHA-256 of every other file here except the files in `timestamps/`; `sha256sum -c SHA256SUMS.txt` checks a copy. The two note files:

- `paper/NOTE_islands_odd_k_2026-11-27.tex`: aa86064ba7e65e0913037274043deb26c4ad3c834c8092a57a156f377f3f89d0
- `paper/NOTE_islands_odd_k_2026-11-27.pdf`: 5cb8771b55ec1bc39e35b02d61653baeca4839198acb7ce3b26c042187644798

## Related work

The pass-sum note this one builds on: [pass-sum-closed-form](https://github.com/Ron-Builds-AI/pass-sum-closed-form), concept DOI 10.5281/zenodo.23780635. This note cites its version 1.4.

## Cite it

See `CITATION.cff`.

## License

See `LICENSE.md`: the note under CC BY 4.0; the checking scripts, their data and their printed outputs under the MIT License.

Drafted with AI assistance and verified against my records. Reviewed and approved by Ron Hampton.
