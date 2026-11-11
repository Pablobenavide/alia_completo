import os
import re

search_terms = ['ciudadano radicante', 'descripci', 'ciudadano']
for root, dirs, files in os.walk('frontend/src'):
    for f in files:
        if f.endswith(('.js', '.jsx', '.ts', '.tsx')):
            p = os.path.join(root, f)
            try:
                with open(p, 'r', encoding='utf-8') as fh:
                    content = fh.read()
                    for t in search_terms:
                        if t.lower() in content.lower():
                            matches = [m.start() for m in re.finditer(re.escape(t), content, re.IGNORECASE)]
                            print(f"{p} has '{t}' at {len(matches)} places")
            except Exception as e:
                pass
