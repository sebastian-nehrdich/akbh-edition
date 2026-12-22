# Abhidharmakośabhāṣya: a working edition with apparatus

A reading edition of Vasubandhu's Abhidharmakośabhāṣya with a positive apparatus, as HTML and TEI.

- **Read it:** `index.html` (served by GitHub Pages).
- **TEI:** `tei/akbh-edition.tei.xml`, valid against `tei_all`. Manuscript crops referenced from the TEI are in `tei/crops/`.

Work in progress. This edition is a pilot for a new kind of dynamic digital text that we will host on [dharmamitra.org](https://dharmamitra.org) in the future. It was made possible by the search and database system of dharmamitra.org, its multilingual parallel data and its primary-text search. Review pending: no editor has checked the entries yet.

## Base text

P. Pradhan (ed.), *Abhidharmakośabhāṣyam of Vasubandhu*, Tibetan Sanskrit Works Series 8, Patna: K. P. Jayaswal Research Institute 1967, with his page numbers. Full references for all sources are in `sources.html`.

## Apparatus

Every reading that departs from the base text names who proposed it, earliest first. `stats.html` shows how many readings are new and how many were proposed before.

- **Earlier scholarship.** Ejima's critical edition of chapter 1 (1989), compared with Pradhan word by word. Every credit to Ejima was checked against his printed text and apparatus, with his page and footnote. AI agents also read, every page twice, the corrigenda of Hirakawa's *Index to the Abhidharmakośabhāṣya*, Part One (1973), the notes of the Japanese annotated translations (Yamaguchi and Funahashi 1955, Sakurabe 1959, Sakurabe 1969, Funahashi 1987, Sakurabe and Odani 1999, Sakurabe, Odani and Honjō 2004, Odani and Honjō 2007, Murakami 1993, Nasu 2007), the kārikā studies edited by Fukuhara (1973, 1974) and Lee's edition of chapter 9 (2005). They recorded every correction to Pradhan's text, with the book's page and note.
- **The agents' own proposals.** AI agents read the Sāṅkṛtyāyana manuscript photographs, the Tibetan translation (D4090), Xuanzang (T1558), Paramārtha (T1559), Saṅghabhadra (T1563) and Yaśomitra's Vyākhyā, three pages of Pradhan at a time. Each entry gives the witnesses, the manuscript cut out at the place and the argument.

The editorial principles are stated in full at the top of the HTML edition and in the TEI header (`editorialDecl`).

## Synoptic reading

The HTML edition can show the Tibetan translation, Xuanzang and Paramārtha beside the Sanskrit, segment by segment. The alignment comes from MITRA-parallel and is automatic.

## Repository

| Path | Contents |
|---|---|
| `index.html`, `stats.html`, `sources.html`, `data/`, `sheets/`, `img/` | the HTML edition, its statistics and its sources with full references |
| `tei/` | the TEI file and the manuscript crops it references |
| `sources/agents/`, `sources/agents-ch6-pilot/` | the agents' proposals, one file per three pages of Pradhan |
| `sources/earlier/` | the corrections recorded from earlier scholarship, one file per chunk of each book (`*.audit.json` is the second reading) |
| `sources/ejima-check/` | every credit to Ejima 1989 with the verdict from his printed pages (`result*.json`) |
| `sources/placement.tsv` | where each proposal was placed in the text |
| `pipeline/` | the scripts and the briefs the agents worked from |

The pipeline reads local copies of the manuscript photographs, the OCRs and the source books, which are not part of this repository.

Made with MITRA (DharmaMitra).
