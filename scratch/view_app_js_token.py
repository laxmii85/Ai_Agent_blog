path = "c:\\Ai_Agent_blog\\backend\\app\\static\\app.js"
with open(path, "r", encoding="utf-8") as f:
    content = f.read()

# find all occurrences of token
start = 0
while True:
    idx = content.find("token", start)
    if idx == -1:
        break
    snippet = content[max(0, idx-100):min(len(content), idx+150)]
    print(f"Index {idx}: {snippet.strip()}")
    print("-" * 30)
    start = idx + len("token")
