import sys, numpy as np, soundfile as sf, subprocess
from kokoro_onnx import Kokoro
voice = sys.argv[1]; out = sys.argv[2]
SR = 24000
k = Kokoro("kokoro-v1.0.int8.onnx", "voices-v1.0.bin")
# (start, end of window in seconds, text)
LINES = [
 (0.3, 3.9,  "We're Team NovaNex from RGIPT. This is Bulkhead."),
 (4.1, 7.9,  "Every insider sees a different slice of the exam."),
 (8.1, 14.6, "Three days before the exam, a seller shows five questions as proof."),
 (14.9, 24.0, "All five sit in one person's slice, a chemistry back-translator. Nobody else holds more than three."),
 (24.4, 30.3, "Everything he saw is struck, and the paper is redrawn without it. The exam goes ahead."),
 (30.7, 35.8, "Each question shows the three people who saw it."),
 (35.9, 41.4, "The 2026 trick: real questions hidden among three times as many fakes."),
 (41.6, 48.0, "Same answer. The fakes don't hide him."),
 (49.9, 53.9, "And with no leak, it names nobody."),
 (55.4, 61.3, "No paper? The results still show it. This batch of twenty five was fed one slice."),
 (61.7, 69.3, "The scan tests all twenty seven slices in every city. One cell stands out."),
 (69.7, 74.9, "With no leak, nothing stands out. Nobody is named."),
 (77.2, 87.5, "For pen and paper exams, a guess paper found later names the print line, so only that line re-sits."),
 (87.95, 92.5, "That is twelve point five percent of students, not everyone."),
 (92.9, 98.2, "Nobody wrongly named in eighteen hundred simulated papers. Thank you."),
]
total = 98.7
buf = np.zeros(int(total*SR)+SR, dtype=np.float32)
report=[]
for s,e,t in LINES:
    ph = None
    a, sr = k.create(t, voice=voice, speed=1.0, lang="en-us")
    dur = len(a)/sr; win = e-s
    sp = 1.0
    if dur > win:
        sp = min(1.18, dur/win*1.02)
        a, sr = k.create(t, voice=voice, speed=sp, lang="en-us"); dur = len(a)/sr
    i = int(s*SR); buf[i:i+len(a)] += a.astype(np.float32)
    report.append((s, round(dur,2), round(win,2), round(sp,2), "OVER" if dur>win else "ok"))
peak = np.abs(buf).max(); buf = buf/peak*0.89
sf.write(out, buf[:int(total*SR)], SR)
for r in report: print(r)
