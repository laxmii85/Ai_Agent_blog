path = "c:\\Ai_Agent_blog\\backend\\app\\static\\app.js"
with open(path, "r", encoding="utf-8") as f:
    content = f.read()

idx = content.find("fetch(url")
if idx != -1:
    snippet = content[idx:min(len(content), idx+1000)]
    print(snippet)
else:
    print("fetch(url) not found")
