path = "c:\\Ai_Agent_blog\\backend\\app\\main.py"
with open(path, "r", encoding="utf-8") as f:
    content = f.read()

idx = content.find("def bg_run_pipeline")
if idx != -1:
    snippet = content[idx:min(len(content), idx+1000)]
    print(snippet)
else:
    print("bg_run_pipeline not found")
