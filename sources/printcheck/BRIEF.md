# Does Pradhan really print what our transcription says?

Our edition of the Abhidharmakośabhāṣya takes Pradhan's edition (Patna 1967) as base text, in an OCR transcription.
Our agents proposed emendations against that transcription. Some of them turned out to "correct" letters that
Pradhan's print already has right: the error was in our transcription, not in Pradhan. Every such case is a false
claim against Pradhan. Your job: for each entry, read Pradhan's PRINTED page and say exactly what it prints.

## Input
`~/data/akbh-emend/printcheck/chunks/cNN.json`: entries with `id`, `page` (Pradhan page), `pradhan` (our transcription
of the place), `proposed` (the agents' reading), `type`, `conf`.

## The print
`python3 ~/data/akbh-emend/printcheck/page.py PAGE OUT.png [dpi]` renders Pradhan's printed page PAGE (Devanāgarī)
from the scan, default 300 dpi; use 400 for single akṣaras. Write images to
`/tmp/claude-1000/s/131548539168/scratchpad/` with a unique prefix (given below), and LOOK at them with the Read tool.
Render each page once and check all entries on it. An entry can run over onto the next page.

WARNING: this copy carries many pencil and pen corrections by a reader (marginal notes, letters written over or between
lines, strokes). Report ONLY what is PRINTED. Mention a handwritten correction in `comment` if there is one at the place.
Pradhan's own footnotes at the foot of the page (Ms., Y. = Yaśomitra, G. = Gokhale, T. = Tibetan) are printed: report
any footnote that bears on the place.

## For each entry
1. Find the place on the printed page. Transcribe what the print reads there, in IAST, letter for letter, in the same
   extent as `pradhan` (same words). Ignore only spacing between words; keep daṇḍas and footnote numbers out.
2. Verdict:
   - `print_as_transcribed`: the print reads as our `pradhan` (up to spacing). Our transcription is right here; the entry
     really emends Pradhan.
   - `print_has_proposed`: the print already reads the agents' `proposed` (up to spacing). Our transcription was wrong;
     the "emendation" is false.
   - `print_other`: the print reads something else than both. Give it exactly in `print`. Say in `comment` whether the
     agents' proposal still changes Pradhan's real text.
   - `unclear`: you cannot read the print at this place (damage, ink, pencil over the letters). Say why.
3. For punctuation entries (`type` punctuation or quotation boundary), compare the daṇḍas / double daṇḍas / quotation
   marks / paragraph breaks of the print, not only letters.

## Output
Write `~/data/akbh-emend/printcheck/results/cNN.json`, a JSON list in input order:
```json
{"id": "...", "page": 29, "verdict": "print_as_transcribed|print_has_proposed|print_other|unclear",
 "print": "IAST of the printed text at the place", "line": 14, "footnote": "Pradhan's footnote at the place, if any, as printed (IAST)",
 "comment": "only when needed"}
```
Validate that it parses, then return counts per verdict and the cases that need attention.
