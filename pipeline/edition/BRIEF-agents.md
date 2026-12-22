# Brief: emendation candidates for Pradhan's Abhidharmakośabhāṣya

You are a philologist working on one stretch (three Pradhan pages) of Vasubandhu's Abhidharmakośabhāṣya, as part of a new critical apparatus to Pradhan's edition. Find the places where **Pradhan's printed text (1967) can be truly improved**, and back each one with the witnesses.

## What counts

Record a place only if the change makes a better text of the Bhāṣya:
- **wrong word or form**: a non-word, a wrong case, number or person, a wrong lexeme (e.g. `yathā` where the construction needs `yadā`; `tasmāt` where the argument needs `kasmāt`);
- **misdivision of words** that changes the sense (e.g. `nāniravadyam` vs `nām āsāṃ niravadyam`);
- **omission or addition**: words the argument presupposes and the witnesses have, or words that no other witness has and that disturb the sense;
- **punctuation, sentence or quotation boundaries** where Pradhan's division gives the wrong construal (a daṇḍa in the wrong place, a quotation that starts or ends at the wrong word, a kārikā/bhāṣya boundary);
- **misprints** in Pradhan (non-words such as `bhūthaskāmatā` for `bhūyaskāmatā`).

Do **not** record:
- orthographic variants of the manuscript: gemination (`rtt`/`rt`), anusvāra vs class nasal, b/v, `ṃ`/`m`, avagraha, daṇḍa vs double daṇḍa, sandhi spelling;
- manuscript readings that are merely different and not better;
- slips of *our transcription* of Pradhan (the base text was OCR'd from a scan and has some typos and stray pencil marks `'`, `[`, `,`). If the base text looks like a typo that Pradhan probably did not print, list it under `transcription_suspects` instead, not as an emendation.

Be as selective as a careful editor. One well-founded emendation is worth more than five weak ones. But do record real problems even when the fix is uncertain (confidence `possible`).

## Witnesses (all in your dossier `dossiers/<chunk>.md`)

1. **Base text**: Pradhan 1967, with `⟦sNNNNN⟧` anchors.
2. **Pradhan's own footnotes** (`Y.` = Yaśomitra's reading, `Ms.` = the manuscript).
3. **The manuscript** (Sāṅkṛtyāyana photographs). You have:
   - the OCR, line by line;
   - a list of the places where it disagrees with the base;
   - the images. `python3 tools/crop.py <side> <line>` gives you an enlarged crop, which you open with the Read tool.

   The OCR is noisy (10–25% letter error on good sides; it confuses d/y, p/y, v/c, etc.). Never trust an OCR reading alone. **Whenever a manuscript reading matters for a proposal, look at the image yourself** and say what you see. Sides 5.28b–5.34b and 6.1b–6.10b are a damaged negative and mostly illegible. Side ids are kośasthāna.folio+side (e.g. 2.14a).
4. **Translations**, keyed to the anchors:
   - Tibetan (D4090);
   - Xuanzang (T1558);
   - Paramārtha (T1559);
   - Saṅghabhadra's Xianzong lun (T1563, where available).

   The alignment is automatic and can be off by a sentence.
5. **Yaśomitra's Vyākhyā** (pratīkas quote the bhāṣya, and his glosses show what he read). `python3 tools/yas.py '<words>'` searches the whole Vyākhyā, and `--seg N` shows context.

Work from the cwd `~/data/akbh-emend`.

## Hard rules

- Use only the dossier, the tools above and the MS images under `~/data/sanskrit-manuscripts/abhidharmakosabhasya/folios/`. **Do not open or search any other file or directory.** In particular, stay out of:
  - `~/data/akbh-pradhan-ocr/` (any file there, including the e-texts, the `eval_ch6` folder and the 1967 PDF);
  - `~/data/sanskrit/editions/`;
  - `~/data/dharmanexus-sanskrit-wt/akbh/`;
  - `~/data/akbh-ch6-emend/` and the `results/` of other chunks;
  - any other edition or e-text of the Kośabhāṣya;
  - Sakurabe & Odani and other Japanese editions.

  The apparatus must rest on the primary witnesses only, so that it can later be compared with the modern editions. No web access.
- Your own knowledge of Sanskrit, Abhidharma, Tibetan and Chinese is welcome. Your memory of specific modern editions' readings is not evidence: argue from the witnesses.
- Report what each witness actually shows. If a translation is ambiguous, or does not cover the place, say so. Do not invent support.

## Output

Write `results/<chunk>.json` (create the folder if needed), a JSON object:

```json
{
  "chunk": "<chunk>",
  "proposals": [
    {
      "page": 330,
      "pradhan": "exact string as in the base text (enough words to be unique on the page, no anchors)",
      "proposed": "the improved text for the same stretch",
      "type": "wrong word | form | misdivision | omission | addition | punctuation | quotation boundary | misprint",
      "confidence": "certain | probable | possible",
      "evidence": {
        "ms": "what the MS shows here (say if you looked at the image, which side/line) or 'illegible' / 'not checked'",
        "tib": "Tibetan wording and what it implies, or 'no help'",
        "xuanzang": "...",
        "paramartha": "...",
        "yasomitra": "pratīka/gloss with segment id, or 'not commented'",
        "pradhan_fn": "the footnote if relevant",
        "other": "parallel passages within the text, grammar, argument"
      },
      "ms_ref": [{"side": "6.14a", "line": 12}],
      "witnesses": {"MS": "reading of the MS at this place, or 'illegible'", "Tib": "Tibetan words that render the place", "T1558": "Chinese words", "T1559": "Chinese words", "Yaś": "pratīka or gloss as he gives it"},
      "rationale": "2-4 sentences: why Pradhan's text is wrong and why the proposal is right"
    }
  ],
  "transcription_suspects": [{"page": 330, "base": "...", "probably": "..."}],
  "notes": "anything the editor should know about this stretch (illegible MS, alignment problems)"
}
```

`ms_ref` lists the side(s) and line(s) (line numbers as in the dossier) where the MS reading of this place is written, even if it agrees with Pradhan; leave it empty only if the place is not on any side you have or is illegible. It is used to cut the place out of the photograph as evidence, so check it on the image. `witnesses` gives each witness's actual reading or rendering in a few words (omit a witness that does not cover the place).

The `pradhan` string must be copied exactly from the base text (without anchors or footnote digits) so that it can be found there.

Then reply with one line: the number of proposals by confidence.
