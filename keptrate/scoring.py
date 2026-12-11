"""Scoring: deterministic OCR first, atomic VLM judge second. All-pass gates.
No composite score, ever."""
import base64, json, re, shutil, subprocess, urllib.request
from pathlib import Path

def normalize(s):
    return re.sub(r"\s+", " ", s.lower().strip())

class StubOCR:
    name = "stub-ocr"
    def read(self, image_path): return ""

class TesseractOCR:
    name = "tesseract"
    def __init__(self):
        if not shutil.which("tesseract"):
            raise RuntimeError("tesseract not installed: brew install tesseract (Mac) / apt install tesseract-ocr")
    def read(self, image_path):
        return subprocess.run(["tesseract", str(image_path), "stdout"],
                              capture_output=True, text=True, check=True).stdout

class MockOCR:
    """Test OCR: returns supplied text per image filename."""
    name = "mock-ocr"
    def __init__(self, texts=None): self.texts = texts or {}
    def read(self, image_path): return self.texts.get(Path(image_path).name, "")

def parse_yes_no(text):
    t = text.strip().lower()
    if t.startswith("yes"): return True
    if t.startswith("no"): return False
    m = re.search(r"\b(yes|no)\b", t)
    return m.group(1) == "yes" if m else None

class MockJudge:
    """Deterministic test judge. answers: {(brief_id, seed, gate_id): bool}.
    Default: pass unless seed % 4 == 0 (matches MockGenerator corruption)."""
    name = "mock-judge"
    def __init__(self, answers=None): self.answers = answers or {}
    def ask(self, image_path, question, brief_id=None, seed=None, gate_id=None, gate_type=None):
        if (brief_id, seed, gate_id) in self.answers:
            return self.answers[(brief_id, seed, gate_id)]
        bad = bool(seed and seed % 4 == 0)
        return bad if gate_type == 'absence' else not bad

class OllamaJudge:
    """Qwen2.5-VL via local Ollama. Atomic yes/no only, never 1-10."""
    name = "qwen2.5vl-ollama"
    def __init__(self, model="qwen2.5vl:7b", host="http://127.0.0.1:11434"):
        self.model, self.host = model, host
    def ask(self, image_path, question, brief_id=None, seed=None, gate_id=None, gate_type=None):
        img = base64.b64encode(Path(image_path).read_bytes()).decode()
        body = json.dumps({"model": self.model, "stream": False,
            "messages": [{"role": "user", "content": question + " Answer with exactly one word: yes or no.",
                          "images": [img]}],
            "options": {"temperature": 0}}).encode()
        req = urllib.request.Request(self.host + "/api/chat", data=body,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as r:
            text = json.loads(r.read())["message"]["content"]
        ans = parse_yes_no(text)
        if ans is None: raise ValueError(f"judge did not answer yes/no: {text!r}")
        return ans

def score_image(brief, image_path, seed, ocr, judge):
    """Returns per-gate results. Absence gates: judge question asks if the
    forbidden thing EXISTS, so pass = answer is No. Judge gates: pass = Yes."""
    ocr_text = ocr.read(image_path)
    gates = []
    for g in brief["gates"]:
        if g["type"] == "ocr_exact":
            passed = normalize(g["expected"]) in normalize(ocr_text)
            detail = f"expected {g['expected']!r} in OCR {ocr_text.strip()[:120]!r}"
        elif g["type"] in ("judge", "absence"):
            ans = judge.ask(image_path, g["question"], brief["id"], seed, g["id"], g["type"])
            passed = (ans is False) if g["type"] == "absence" else (ans is True)
            detail = f"judge answered {'yes' if ans else 'no'}"
        else:
            raise ValueError(f"unknown gate type {g['type']}")
        gates.append({"gate_id": g["id"], "type": g["type"], "core_or_edge": g["core_or_edge"],
                      "basis": g["basis"], "passed": bool(passed), "detail": detail})
    return {"brief_id": brief["id"], "family": brief["family"], "seed": seed,
            "image": str(image_path), "ocr_text": ocr_text, "gates": gates,
            "kept": all(x["passed"] for x in gates)}
