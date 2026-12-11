"""Generation runners. Mac: mflux FLUX.1 schnell. VM/tests: mock PIL images.
Cache: runs/<model>/<brief>/seed-<seed>.png + .json metadata. Resume-safe:
existing image+metadata with matching cache key is never regenerated."""
import hashlib, json, subprocess, time
from pathlib import Path

def cache_key(brief, model, seed):
    raw = f"{model}|{brief['id']}|{brief['prompt']}|{seed}|{brief['width']}x{brief['height']}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]

class MockGenerator:
    """Deterministic placeholder: draws exact text; every 4th seed corrupts a
    digit so scoring/labeling pipelines see real failures in tests."""
    name = "mock"
    def generate(self, brief, seed, out_path):
        from PIL import Image, ImageDraw
        t0 = time.time()
        img = Image.new("RGB", (min(brief["width"], 768), min(brief["height"], 768)), (255, 244, 224))
        d = ImageDraw.Draw(img)
        lines = brief["exact_text"] or [brief["title"]]
        if seed % 4 == 0 and lines:
            lines = [lines[0].replace("5", "9", 1)] + lines[1:]
        y = 40
        for line in lines:
            d.text((40, y), line, fill=(20, 20, 20)); y += 40
        d.text((40, y + 20), f"seed {seed}", fill=(120, 120, 120))
        img.save(out_path)
        return {"seconds": round(time.time() - t0, 3), "model": self.name, "seed": seed}

class MfluxGenerator:
    """FLUX.1 schnell 4-bit via mflux on Apple Silicon (M1 Max 64GB target).
    Verify flags once with `mflux-generate --help`; mflux CLI evolves."""
    name = "flux1-schnell-4bit-mflux"
    def __init__(self, steps=4, quantize=4):
        self.steps, self.quantize = steps, quantize
    def generate(self, brief, seed, out_path):
        t0 = time.time()
        cmd = ["mflux-generate", "--model", "schnell", "--prompt", brief["prompt"],
               "--steps", str(self.steps), "--seed", str(seed),
               "--width", str(brief["width"]), "--height", str(brief["height"]),
               "-q", str(self.quantize), "--output", str(out_path)]
        subprocess.run(cmd, check=True)
        return {"seconds": round(time.time() - t0, 2), "model": self.name, "seed": seed,
                "steps": self.steps, "quantize": self.quantize, "cmd": cmd}

class SdxlGenerator:
    """Fallback note only in MVP: SDXL via diffusers MPS is slow on Mac
    (~190s/image published). Implement after schnell baseline exists."""
    name = "sdxl-diffusers-mps"
    def generate(self, brief, seed, out_path):
        raise NotImplementedError("SDXL fallback: use diffusers MPS pipeline; see README. Schnell is primary.")

GENERATORS = {"mock": MockGenerator, "mflux": MfluxGenerator, "sdxl": SdxlGenerator}

def run_generation(briefs, generator, out_dir, seeds=range(1001, 1009), force=False):
    out_dir = Path(out_dir); records = []
    for brief in briefs:
        for seed in seeds:
            d = out_dir / generator.name / brief["id"]; d.mkdir(parents=True, exist_ok=True)
            img, meta_p = d / f"seed-{seed}.png", d / f"seed-{seed}.json"
            key = cache_key(brief, generator.name, seed)
            if img.exists() and meta_p.exists() and not force:
                meta = json.loads(meta_p.read_text())
                if meta.get("cache_key") == key:
                    records.append({**meta, "cached": True}); continue
            meta = generator.generate(brief, seed, img)
            meta.update(cache_key=key, brief_id=brief["id"], family=brief["family"],
                        prompt=brief["prompt"], image=str(img), cached=False)
            meta_p.write_text(json.dumps(meta, indent=2))
            records.append(meta)
    return records
