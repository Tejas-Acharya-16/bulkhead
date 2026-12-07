# Round 1 submission: hack4hack form, field by field

Closes 10 Dec 2026, 11:59 pm IST. Every link must open for anyone with the link (test each one in a
private browser window, signed out).

**Problem statement**

    Open Innovation · Bulkhead: every insider holds a different slice of the exam, so a leak names who held it

**Presentation (PPT / Google Slides / Drive link)**
Export the 7-slide deck (it follows the organisers' template) as PDF. Upload it to Google Drive, then
Share → General access → "Anyone with the link" → Viewer. Paste that link.

**GitHub repository**
https://github.com/Tejas-Acharya-16/bulkhead

**Live demo**
https://bulkhead-pi.vercel.app

**Demo video (YouTube / Drive)**
Already made: `public/demo.mp4` (1 min 39 s, captioned, no voice), served at https://bulkhead-pi.vercel.app/demo.mp4.
Paste that link, or upload the same file to YouTube as Unlisted if the form rejects it.
A version with a synthetic English voice-over (Kokoro TTS, generated from `scripts/narrate_demo.py`) is at https://bulkhead-pi.vercel.app/demo-voice.mp4. Say in the notes that the voice is synthetic.

**Any other link**
The results: https://github.com/Tejas-Acharya-16/bulkhead/tree/main/results

**Notes for the judges** (paste as is; about 200 words)

    No login needed. Open the live demo. "Before the exam": click "A seller's proof: 5 questions", then "Find the source". Bulkhead names the one insider whose slice holds them, strikes everything that person saw and redraws the paper. The answer key appears only after you run it.

    The idea: per subject, 3 setters, 3 translators and 3 back-translators each see a different third of a pool three times the paper; any two share at most a ninth. The assignment's SHA-256 is published before anyone sees a question, and software draws the paper on the exam morning. A seller must show questions to sell a leak, and students must score on them to use it: both point to one slice.

    What is real: every question is a real JEE Advanced question (JEEBench, MIT licence). Simulated: the leaks and the exam responses. Assumed: the people design and the 2PL response model.

    Results: in 1,800 simulated papers (1,600 leaks, 200 with none) nobody was wrongly named; 98% of 5-question samples named the exact insider. From results alone, a tuition batch of 25 in one city was named in 25 of 25 exams; a batch of 10 was never found. Reproduce: python3 eval/insider_eval.py and eval/scan_eval.py.

    Limits, all in the README: the people design is assumed; the pool costs about three times the writing; real handwriting is untested. A name starts an investigation; it is not a finding of guilt.
