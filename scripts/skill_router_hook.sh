#!/bin/sh
# Return a skill hint for the studio's prompt router. Never execute prompt text.
exec python3 -c '
import json
import re
import sys

data = json.load(sys.stdin)
text = str(data.get("lastUserInput", "")).casefold()
dimension = re.search(r"\b3[ -]?d\b|\bblender\b|៣ឌី|បីវិមាត្រ", text)
movie = re.search(r"\b(video|shorts?|explainer|animate|animation|movie|cutaway)\b|វីដេអូ|ចលនា", text)
if "samleng-3d-shorts" in text or (dimension and movie):
    print("Use /samleng-3d-shorts")
'
