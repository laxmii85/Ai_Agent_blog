import os

root_dir = "c:\\Ai_Agent_blog\\backend"

for dirpath, _, filenames in os.walk(root_dir):
    for filename in filenames:
        if filename.endswith(".py"):
            path = os.path.join(dirpath, filename)
            try:
                with open(path, "r", encoding="utf-8") as f:
                    content = f.read()
                    if "svg" in content.lower():
                        print(f"SVG found in Python file: {path}")
            except:
                pass
