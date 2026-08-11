import os

search_terms = ["chart", "svg"]
root_dir = "c:\\Ai_Agent_blog\\backend\\app"

for dirpath, _, filenames in os.walk(root_dir):
    for filename in filenames:
        if filename.endswith(".py") or filename.endswith(".js") or filename.endswith(".html"):
            path = os.path.join(dirpath, filename)
            try:
                with open(path, "r", encoding="utf-8") as f:
                    content = f.read()
                    for term in search_terms:
                        if term in content.lower():
                            print(f"Term '{term}' found in {path}")
            except Exception as e:
                pass
