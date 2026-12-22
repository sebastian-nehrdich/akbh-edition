# Verify every credit to Ejima 1989 against the printed book

Our edition of the Abhidharmakośabhāṣya (base text: Pradhan 1967) credits readings to
Y. Ejima (ed.), *Abhidharmakośabhāṣya of Vasubandhu, Chapter I: Dhātunirdeśa*, Tokyo 1989.
The edition must report EXACTLY what Ejima did. A single misreported credit is unacceptable.

## Your input

`~/data/akbh-emend/bench/ejver/batchN.json`: a list of entries, each with
- `n` (keep it), `id`, `page` (Pradhan page),
- `pradhan`: Pradhan's text at the place (as in our transcription),
- `reading`: the reading we credit to Ejima,
- `in_text`: whether we put the reading into our text,
- `ref`, `quote`: the page/note we cite and the note text we quote (from an earlier OCR extraction; may be wrong). `ref` = "text (Pradhan p. N)" means the credit was derived only by comparing an e-text of Ejima with Pradhan, with no footnote.
- `others`: other scholars also credited (do not check these).

## Sources

- The book: `~/data/akbh-pradhan-ocr/ejima/ejima1989.pdf` (90 pages). Render pages with
  `pdftoppm -r 200 -f P -l P -png ~/data/akbh-pradhan-ocr/ejima/ejima1989.pdf /tmp/claude-1000/s/131548539168/scratchpad/ejN_P`
  (use your own unique prefix) and LOOK at the image with the Read tool. The image is the authority.
- OCR of each PDF page (text and footnotes): `~/data/akbh-pradhan-ocr/ejima/ocr/pNNN.txt` (NNN = PDF page). Each page's header and margin give Pradhan page.line ("PR 4.21", "(PR 5)"). Use it to find the page, then confirm on the image.
- Ejima's sigla: Ms = the manuscript; T = Tibetan; Z = Paramārtha; X = Xuanzang; YM = Yaśomitra; G = Gokhale's kārikā edition; PR = Pradhan; SM, PV = commentaries.
- Pradhan's text is in our data; the `pradhan` field is enough.

## For each entry decide

1. What Ejima's printed TEXT reads at this place (exact letters, with his sandhi).
2. Whether that differs from Pradhan in wording (ignore sandhi, orthography of nasals/gemination, punctuation, and hyphenation at line ends).
3. The footnote(s) at this place, transcribed exactly from the image (note number and printed page), or "none".
4. Verdict, one of:
   - `exact`: Ejima's text reads `reading` (up to sandhi/orthography) and our ref/quote are right.
   - `fix_ref`: the reading is right but the ref and/or quote are wrong or missing. Give the correct ref ("p. X, n. Y" with Ejima's printed page) and the exact note.
   - `fix_reading`: Ejima's text reads something else than `reading` that still departs from Pradhan. Give his exact reading.
   - `not_ejima`: Ejima's printed text agrees with Pradhan here (the departure is from the e-text or the OCR, not from Ejima), or the entry is not a textual change at all (e.g. a title, heading, verse numbering, layout). We will remove the credit.
   - `note_only`: Ejima keeps Pradhan's (or the Ms) reading in his text and only mentions the other reading in a note (e.g. "Ms: cā-, G: vā-" where his text prints cā). Then it is not his emendation. Say what the note suggests, if anything.
   - `unclear`: you cannot decide from the image. Say why.
5. Whether Ejima's reading agrees with the manuscript (from his note: "Ms: ..." reporting a different reading means he departs from the Ms; no Ms note usually means Ms agrees), as `ms`: "agrees" | "differs" | "unknown".

Read the image for every entry. Do not rely on the OCR alone for the verdict. If several entries are on one page, render it once.

## Output

Write `~/data/akbh-emend/bench/ejver/resultN.json` (same N as your batch): a JSON list, one object per entry, in input order:
```json
{"n": 0, "id": "...", "verdict": "exact|fix_ref|fix_reading|not_ejima|note_only|unclear",
 "ejima_text": "exact letters in his text", "pdf_page": 26, "printed_page": "26",
 "notes": [{"n": "12", "text": "exact footnote text"}], "ref": "p. 26, n. 12", "ms": "agrees|differs|unknown",
 "comment": "one or two sentences, only when needed"}
```
Then validate it parses (`python3 -c "import json;json.load(open(...))"`) and return a short summary: counts per verdict and the cases that need attention.
