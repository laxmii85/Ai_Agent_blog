path = "c:\\Ai_Agent_blog\\backend\\app\\main.py"
with open(path, "r", encoding="utf-8") as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if "/api/news/top" in line:
        print(f"Line {i+1}: {line.strip()}")
        start = max(0, i-5)
        end = min(len(lines), i+35)
        for idx in range(start, end):
            print(f"  {idx+1}: {lines[idx].strip()}")
