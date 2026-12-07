import sys, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
out = sys.argv[1]
SR = 24000
k = Kokoro("kokoro-v1.0.onnx", "voices-v1.0.bin")
v = k.get_voice_style("hm_omega")*0.6 + k.get_voice_style("hm_psi")*0.4   # blended male voice
# each window: (start, end, [phrases]) ; phrases are spoken with short natural pauses
W = [
 (0.3, 3.9,  ["We're Team NovaNex, from RGIPT.", "This is Bulkhead."]),
 (4.1, 7.9,  ["Every insider sees a different slice of the exam."]),
 (8.1, 14.6, ["Three days before the exam,", "a seller shows five questions as proof."]),
 (14.9, 24.0,["All five sit in one person's slice,", "a chemistry back-translator.", "Nobody else holds more than three."]),
 (24.4, 30.3,["Everything he saw is struck,", "the paper is redrawn, and the exam goes ahead."]),
 (30.7, 35.8,["Each question shows the three people who saw it."]),
 (35.9, 41.4,["The twenty twenty-six trick:", "real questions hidden among three times as many fakes."]),
 (41.6, 48.0,["Same answer.", "The fakes don't hide him."]),
 (49.9, 53.9,["And with no leak,", "it names nobody."]),
 (55.4, 61.3,["No paper?", "The results still show it.", "This batch of twenty five was fed one slice."]),
 (61.7, 69.3,["The scan tests all twenty seven slices in every city,", "and one cell stands out."]),
 (69.7, 74.9,["With no leak, nothing stands out.", "Nobody is named."]),
 (77.2, 87.5,["For pen and paper exams,", "a guess paper found later names the print line,", "so only that line re-sits."]),
 (87.95, 92.5,["That's twelve point five percent of students,", "not everyone."]),
 (92.9, 98.2,["Nobody wrongly named in eighteen hundred simulated papers.", "Thank you."]),
]
def fade(a, n=int(0.03*SR)):
    a=a.copy(); a[:n]*=np.linspace(0,1,n); a[-n:]*=np.linspace(1,0,n); return a
def trim(a, thr=0.01):
    idx=np.where(np.abs(a)>thr)[0]
    return a[max(idx[0]-int(.02*SR),0):idx[-1]+int(.04*SR)] if len(idx) else a
def render(phr, speed):
    parts=[]
    for i,p in enumerate(phr):
        a,_=k.create(p, voice=v, speed=speed, lang="en-us")
        parts.append(fade(trim(a)))
        if i<len(phr)-1: parts.append(np.zeros(int((0.22 if p.endswith(",") else 0.34)*SR),dtype=np.float32))
    return np.concatenate(parts)
buf=np.zeros(int(98.7*SR)+SR,dtype=np.float32); rep=[]
for s,e,phr in W:
    sp=0.95; a=render(phr,sp)
    while len(a)/SR>(e-s) and sp<1.2: sp+=0.03; a=render(phr,sp)
    i=int(s*SR); buf[i:i+len(a)]+=a
    rep.append((s,round(len(a)/SR,2),round(e-s,2),round(sp,2),"OVER" if len(a)/SR>e-s else "ok"))
buf=buf[:int(98.7*SR)]; buf=buf/np.abs(buf).max()*0.9
sf.write(out,buf,SR)
for r in rep: print(r)
