path = "c:\\Ai_Agent_blog\\backend\\app\\main.py"
with open(path, "r", encoding="utf-8") as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if "pipeline/run" in line or "/admin/" in line:
        print(f"Line {i+1}: {line.strip()}")
        # print 5 lines before and after
        start = max(0, i-5)
        end = min(len(lines), i+10)
        for idx in range(start, end):
            print(f"  {idx+1}: {lines[idx].strip()}")
        print("-" * 40)
