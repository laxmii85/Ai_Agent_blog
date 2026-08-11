path = "c:\\Ai_Agent_blog\\backend\\app\\static\\app.js"
with open(path, "r", encoding="utf-8") as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if "chart" in line.lower() or "svg" in line.lower():
        print(f"Line {i+1}: {line.strip()}")
