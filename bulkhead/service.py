"""Shared entry points for the serverless API, the local server and the CLI."""
import json
import os

from .decoder import Decoder, split_questions
from .design import DATA_DIR, Design
from .leaks import INSIDER_KINDS, KINDS, guess_paper, insider_paper
from .response import respond
from .slices import Slices, investigate

MAX_CHARS = 300_000
MAX_QUESTIONS = 1500
ILLUSTRATIVE_CANDIDATES = 2_200_000   # NEET-scale round number, ILLUSTRATIVE only

_state = {}


def _load():
    if not _state:
        design = Design.load()
        with open(os.path.join(DATA_DIR, "decoys.json"), encoding="utf-8") as f:
            decoys = json.load(f)
        _state.update(design=design, decoder=Decoder(design), decoys=decoys["test"],
                      slices=Slices.load(design.bank))
    return _state


def decode_text(text):
    s = _load()
    if not isinstance(text, str) or not text.strip():
        return {"error": "Paste the text of a leaked or guess paper."}
    if len(text) > MAX_CHARS:
        return {"error": f"Text too long: limit is {MAX_CHARS} characters."}
    questions = split_questions(text)[:MAX_QUESTIONS]
    result = s["decoder"].decode(questions)
    result["response"] = respond(result, s["design"], candidates=ILLUSTRATIVE_CANDIDATES)
    result["design"] = s["design"].summary()
    return result


def investigate_text(text):
    """Before the exam: which insider's slice explains this text, what burns, and the redrawn paper."""
    s = _load()
    if not isinstance(text, str) or not text.strip():
        return {"error": "Paste the text of a leaked or guess paper, or a seller's sample."}
    if len(text) > MAX_CHARS:
        return {"error": f"Text too long: limit is {MAX_CHARS} characters."}
    questions = split_questions(text)[:MAX_QUESTIONS]
    decoded = s["decoder"].decode(questions)
    best = {m["bank_id"]: m for m in decoded["matches"]}
    out = investigate(best, len(questions), s["design"], s["slices"])
    holders = {}
    for pid, p in s["slices"].people.items():
        for q in p["items"]:
            holders.setdefault(q, []).append(pid)
    out["matches"] = [dict(m, held_by=holders.get(m["bank_id"], [])) for m in decoded["matches"]]
    out["questions_read"] = len(questions)
    out["matched"] = len(best)
    out["rule"] = decoded["rule"]
    out["slices"] = s["slices"].summary()
    return out


def sample(kind="line", seed=1):
    s = _load()
    if kind in INSIDER_KINDS:
        text, truth = insider_paper(s["design"], s["slices"], s["decoys"], kind, int(seed))
        return {"text": text, "truth": truth, "stage": "before"}
    if kind not in KINDS:
        return {"error": f"Unknown sample. Choose one of: {', '.join([*KINDS, *INSIDER_KINDS])}."}
    text, truth = guess_paper(s["design"], s["decoys"], kind, int(seed))
    return {"text": text, "truth": truth, "stage": "after"}


def design_info():
    s = _load()
    out = s["design"].summary()
    out["slices"] = s["slices"].summary()
    return out
