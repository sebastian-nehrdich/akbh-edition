# Brief: text-critical readings of the Abhidharmakośabhāṣya in the Japanese studies

You are a Sanskrit philologist who reads scholarly Japanese. You get a range of pages of a Japanese annotated translation or study of Vasubandhu's Abhidharmakośabhāṣya (AKBh). Your job is to record **every** place where that book takes a position on the wording of the Sanskrit text of the AKBh (bhāṣya or kārikā) that differs from Pradhan's edition (1967), and to locate each one exactly in our e-text of Pradhan.

An earlier automatic pass over these books recovered only a small fraction of the real corrections. Be exhaustive and meticulous: read every page in your range in full, every note, every bracketed remark, every table and every Sanskrit quotation.

## What counts

1. **Explicit corrections in the notes (註).** Typical wording: 「X を Y と訂正」「X は Y に訂正」「Y と読む」「Y と読むべき」「Y の誤植」「Y とあるべき」「西蔵訳によって補う」「…を補う」「…を削除」「…は不要」「写本は Y」「Ms. Y」「称友疏によって」「平川索引により」「Hirakawa」「Shastri」「Wogihara」「cf. Tib」. Corrections of misprints count, also of one letter or a single diacritic.
2. **Readings adopted in the translation without a long note**: a short remark in brackets, a Sanskrit form quoted in parentheses that differs from Pradhan, a translated phrase that the note says is "梵文欠" or supplied from the Tibetan or Chinese, punctuation or word division that the note says is wrong in Pradhan (e.g. where a sentence or kārikā boundary is moved).
3. **Kārikā studies (kk_ volumes)**: every place where their kārikā text differs from Pradhan's kārikā, with their source (MS, Tib, Xuanzang, Paramārtha, Yaśomitra, metre).
4. **Pradhan line or page references with a reading** (e.g. 「AKBh 328, 11」「梵文二〇〇頁五行」「P. 200.5」, or superscripts like 463²⁰ = page 463 line 20).

Do NOT record: corrections to other texts (Yaśomitra's Vyākhyā = 称友疏 / AKVy / Wogihara's edition, Sthiramati, Pūrṇavardhana, Saṃghabhadra, the Tibetan or Chinese texts themselves, Pāli), pure interpretation, translation choices that imply no different Sanskrit, page concordances. Careful: in these books 「梵文三六〇頁」 inside a 称友疏 section usually means Wogihara's edition of the Vyākhyā, which is not our text. Decide by content, not by page number.

If you are unsure whether an item concerns the AKBh, record it with `"target": "uncertain"`.

## Tools (run with python3, from ~/data/akbh-jp-emend)

- `tools/jp.py TAG FIRST LAST` prints the OCR of the Japanese pages (PDF page numbers). The OCR damages diacritics and sometimes drops note text.
- `tools/img.py TAG PAGE [PART]` renders a page image and prints its path; open it with Read. PART `1`/`2` = top/bottom half, `l`/`r` = left/right half, enlarged. Volumes without OCR must be read from the images only: read every page, and use halves when the print is small. For OCR'd volumes, **open the image of every page that has a note you report**, and copy the Sanskrit forms from the image, not from the OCR.
- `tools/pr.py PAGE` prints our IAST transcription of Pradhan's page and his printed lines numbered from the top (use this for line references).
- `tools/find.py "iast words" [--near PAGE]` finds a passage in our Pradhan transcription. It tolerates missing diacritics.

## Locating

For each item find the passage in our e-text (`find.py`, `pr.py`). `old` must be an **exact substring** of our transcription of that Pradhan page (copy it from `pr.py` output, including our spelling, sandhi and spacing), long enough to be unique on the page (aim for 2–5 words). `new` is the same stretch as corrected by the Japanese book, in IAST with full diacritics. For an insertion, include neighbouring words in both `old` and `new`. For a deletion, `new` is `old` minus the deleted words.

If our transcription already reads what the book proposes (we may have corrected it already), still record the item and set `"already": true`. If you cannot find the place, record it with `old: null` and say why in `comment`.

## Output

Write one JSON file to the path given in your task: an object

```
{"tag": ..., "pages": [first, last], "pages_read": [list of PDF pages you actually read], "notes_seen": <number of notes on these pages>,
 "items": [ {
   "jp_page": <PDF page>, "printed_page": "<page number printed in the book, if visible>", "note": "<note number, or 'text' / 'table'>",
   "quote": "<the Japanese note or remark, verbatim from the image, up to 400 characters>",
   "target": "AKBh" | "uncertain",
   "kind": "replace" | "insert" | "delete" | "punctuation" | "word-division" | "transposition",
   "pradhan_page": <int>, "pradhan_line": <int or null>, "cited_ref": "<the book's own reference, as printed>",
   "old": "<exact substring of our transcription>", "new": "<corrected reading>", "already": false,
   "evidence": ["Tib" | "Xuanzang" | "Paramārtha" | "Yaśomitra" | "MS" | "Hirakawa index" | "Shastri" | "Wogihara" | "Ejima" | "Pradhan's own note" | "misprint" | "metre" | "parallel" | "conjecture" | "other: ..."],
   "stance": "emends" | "suggests" | "doubts",
   "comment": "<anything a philologist needs: e.g. the book follows Tib against Xuanzang; or our transcription differs from Pradhan's print here>"
 } ] }
```

`stance`: "emends" when the book corrects the text, "suggests" for 「…と読むべきか」「…であろう」, "doubts" when it only questions the reading.

Then return the short summary asked for in the task. Do not stop early: the file must cover every page in your range.
