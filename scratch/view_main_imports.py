path = "c:\\Ai_Agent_blog\\backend\\app\\main.py"
with open(path, "r", encoding="utf-8") as f:
    lines = f.readlines()

for i in range(min(50, len(lines))):
    print(f"{i+1}: {lines[i].strip()}")
