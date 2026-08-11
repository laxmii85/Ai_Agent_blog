path = "c:\\Ai_Agent_blog\\backend\\app\\main.py"
with open(path, "r", encoding="utf-8") as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if "run_collector_pipeline" in line:
        print(f"Line {i+1}: {line.strip()}")
