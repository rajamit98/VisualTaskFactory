"""Model adapters. Each takes (image_path, question) and returns raw text."""
import base64, os, random, time, requests

class RandomBaseline:
    """Chance-level reference: picks a random option (or a random small number)."""
    name = "random-baseline"
    def __init__(self, seed=0): self.rng = random.Random(seed)
    def answer(self, image_path, question, task=None):
        if task and task.get("options"): return self.rng.choice(task["options"])
        return str(self.rng.randint(0, 14))

class Gemini:
    """Google Gemini via REST. Set GEMINI_API_KEY. Model id is configurable."""
    def __init__(self, model="gemini-3.5-flash-lite"):
        self.key = os.environ.get("GEMINI_API_KEY")
        if not self.key: raise SystemExit("Set GEMINI_API_KEY to evaluate Gemini.")
        self.model = model; self.name = model
    def answer(self, image_path, question, task=None):
        img = base64.b64encode(open(image_path, "rb").read()).decode()
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        body = {"contents": [{"parts": [{"inline_data": {"mime_type": "image/png", "data": img}},
                                        {"text": question}]}],
                "generationConfig": {"temperature": 0, "maxOutputTokens": 2048}}
        for attempt in range(7):
            r = requests.post(url, headers={"x-goog-api-key": self.key}, json=body, timeout=90)
            if r.status_code == 200:
                try: return "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"]).strip()
                except Exception: return ""
            time.sleep(min(30, 2 ** attempt))
        return f"ERROR {r.status_code}"

class OpenAICompatible:
    """Any OpenAI-compatible vision endpoint (OpenAI, OpenRouter, vLLM). Set OPENAI_API_KEY / OPENAI_BASE_URL."""
    def __init__(self, model="gpt-4o-mini"):
        self.key = os.environ.get("OPENAI_API_KEY")
        if not self.key: raise SystemExit("Set OPENAI_API_KEY to evaluate this model.")
        self.base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"); self.model = model; self.name = model
    def answer(self, image_path, question, task=None):
        img = base64.b64encode(open(image_path, "rb").read()).decode()
        body = {"model": self.model, "temperature": 0, "messages": [{"role": "user", "content": [
            {"type": "text", "text": question},
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img}"}}]}]}
        r = requests.post(f"{self.base}/chat/completions", json=body,
                          headers={"Authorization": f"Bearer {self.key}"}, timeout=60)
        return r.json()["choices"][0]["message"]["content"].strip() if r.ok else f"ERROR {r.status_code}"

def get_model(spec):
    kind, _, model = spec.partition(":")
    if kind == "random": return RandomBaseline()
    if kind == "gemini": return Gemini(model or "gemini-3.5-flash-lite")
    if kind == "openai": return OpenAICompatible(model or "gpt-4o-mini")
    raise SystemExit(f"Unknown model spec {spec}. Use random | gemini[:model] | openai[:model]")
