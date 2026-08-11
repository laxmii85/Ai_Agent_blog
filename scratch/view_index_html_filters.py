path = "c:\\Ai_Agent_blog\\backend\\app\\static\\index.html"
with open(path, "r", encoding="utf-8") as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if "filter-" in line or "<select" in line:
        print(f"Line {i+1}: {line.strip()}")
        start = max(0, i-2)
        end = min(len(lines), i+8)
        for idx in range(start, end):
            print(f"  {idx+1}: {lines[idx].strip()}")
        print("-" * 40)
