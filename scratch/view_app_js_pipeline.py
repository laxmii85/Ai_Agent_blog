path = "c:\\Ai_Agent_blog\\backend\\app\\static\\app.js"
with open(path, "r", encoding="utf-8") as f:
    content = f.read()

idx = content.find("pipeline/run")
if idx != -1:
    snippet = content[max(0, idx-100):min(len(content), idx+500)]
    print(snippet)
else:
    print("pipeline/run not found in app.js")
