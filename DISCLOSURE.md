# Disclosure

## Original work

All code, data processing and design in this repository were written in November and December 2026 for
NovaStark Hacks 2026 by Team NovaNex. No code was carried over from an earlier project.

## Third-party sources

| What | Source | Licence | How it is used |
|---|---|---|---|
| Question text (data/bank.json, data/decoys.json) | JEEBench, Daman Arora et al., <https://github.com/dair-iitd/jeebench> | MIT | 515 JEE Advanced questions (2016–2023); 485 kept after removing near-duplicates. Used as the item bank and as decoys. |
| TF-IDF definition | scikit-learn `TfidfVectorizer` | BSD-3-Clause | Our engine (`bulkhead/textsim.py`) is a fresh implementation of the same formula; `tests/test_parity.py` compares the two. scikit-learn is optional and only used by the eval and the parity test. |
| Typefaces | Spectral (Production Type), Atkinson Hyperlegible (Braille Institute), from google/fonts, self-hosted in `public/fonts/` | SIL Open Font License (texts included) | Web app typography. |
| OCR engine | Tesseract.js 7 and tesseract.js-core, self-hosted in `public/vendor/tesseract/` | Apache-2.0 (texts included) | Reads photos in the browser. |
| OCR model | `eng.traineddata` from tesseract-ocr/tessdata_fast | Apache-2.0 (text included) | English model for the OCR engine. |
| Handwriting-style font | Kalam (Indian Type Foundry), from google/fonts | SIL Open Font License | Used only by `eval/ocr_eval.py` and `scripts/make_sample_photo.py` to render test pages; not shipped. |
| Tesseract 5 (command line) | tesseract-ocr | Apache-2.0 | OCR in `eval/ocr_eval.py`. |
| Preknowledge test idea | Sinharay (2017), J. Educ. Behav. Stat. 42(1); Belov (2016) and LSAC research reports on unknown compromised items | Published research (ideas only, no code) | `bulkhead/scan.py` compares a candidate's score on one slice with what the rest of their paper predicts, as an exact tail probability. |
| Traceability-code idea | Chor, Fiat and Naor (1994); Staddon, Stinson and Wei (2000) | Published research (ideas only) | The family of designs that `bulkhead/slices.py` belongs to: designed subsets that name a holder. |
| Percentile formula | National Testing Agency's published normalisation method for multi-shift exams | Public method | `bulkhead/response.py`: percentile within a group. |

## AI assistance

The team used an AI assistant (Claude, by Anthropic) for research, code, evaluation and documents, including
the December extension (people slices, the redraw and the results scan). Fresh AI chats with web search were
used as mock innovation and uniqueness judges; their scores are recorded unedited in `docs/WINNERS_FRAME.md`.
Every number in the README is produced by a script in `eval/` and can be rerun.

## What is real, simulated, assumed or planned

- **Real:** question text; the matcher's measured recall and false-match rates on held-out real questions.
- **Simulated:** the insider leaks (`eval/insider_eval.py`) and the candidates' answers in the results scan
  (`eval/scan_eval.py`, a 2PL item response model with assumed parameters);
  the fairness study (`eval/fairness.py`, an item response model with assumed parameters);
  every leak copy in the eval and the demo (real questions plus code-generated copying errors),
  including the sample photo.
- **Assumed:** the people design (per subject 3 setters, 3 translators, 3 back-translators; a pool three
  times the paper); the demo exam design (60 questions per form, 8 lines, 4 presses), the noise rates, and the
  illustrative 22 lakh candidates in the web app.
- **Real OCR on synthetic pages:** `eval/ocr_eval.py` renders real questions as page images in fonts and reads
  them with Tesseract; the pages were not written by a person.
- **Planned:** a test on real handwritten copies (`docs/REAL_COPY_PROTOCOL.md`) and a handwriting OCR model.
