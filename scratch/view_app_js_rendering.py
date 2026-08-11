path = "c:\\Ai_Agent_blog\\backend\\app\\static\\app.js"
with open(path, "r", encoding="utf-8") as f:
    content = f.read()

keywords = ["macro", "comparable", "previous", "gap", "publication"]

for kw in keywords:
    print(f"=== KEYWORD: {kw} ===")
    start = 0
    while True:
        idx = content.lower().find(kw, start)
        if idx == -1:
            break
        snippet = content[max(0, idx-50):min(len(content), idx+150)]
        print(f"...{snippet.strip()}...")
        start = idx + len(kw)
