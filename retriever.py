import re

def load_notes(path="p5_business_notes.md"):
    text = open(path, encoding="utf-8").read()
    parts = re.split(r"\n(?=## )", text)
    return [p.strip() for p in parts if p.strip().startswith("## ")]

STOPWORDS = {"the", "a", "an", "of", "in", "on", "is", "was", "why", "did",
             "what", "how", "and", "to", "for", "by", "it", "this", "that"}

def tokens(s):
    return {w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in STOPWORDS}

def retrieve(question, notes, top_k=3):
    q = tokens(question)
    scored = []
    for n in notes:
        score = len(q & tokens(n))
        scored.append((score, n))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [n for s, n in scored[:top_k] if s > 0]

if __name__ == "__main__":
    notes = load_notes()
    print(f"{len(notes)} notes loaded\n")
    for question in ["Why did revenue decline in September 2026?",
                     "Why is South Electronics down?",
                     "What happened to Paid Search?"]:
        print("Q:", question)
        for n in retrieve(question, notes):
            print("  ->", n.split("\n")[0])
        print()