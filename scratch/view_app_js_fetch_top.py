path = "c:\\Ai_Agent_blog\\backend\\app\\static\\app.js"
with open(path, "r", encoding="utf-8") as f:
    content = f.read()

idx = content.find("/api/news/top")
if idx != -1:
    snippet = content[max(0, idx-150):min(len(content), idx+500)]
    print(snippet)
else:
    print("top news endpoint call not found in app.js")
