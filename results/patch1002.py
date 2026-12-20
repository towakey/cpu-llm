from pathlib import Path
path = Path('memory_server.py')
text = path.read_text()
old = '''def polite_future_casual_forms(action):
    forms = []
    mapped = polite_future_to_casual().get(action)
    if mapped:
        forms.append(mapped)
    if action.endswith("します"):
        stem = action[:-len("ます")]
        noun = action[:-len("します")]
        if len(noun) >= 2:
            forms.append(noun + "する")
        if len(stem) >= 2:
            forms.append(stem[:-1] + "す")
    return tuple(dict.fromkeys(forms))
'''
new = '''def polite_future_casual_forms(action):
    forms = []
    mapped = polite_future_to_casual().get(action)
    if mapped:
        forms.append(mapped)
    if action.endswith("ます") and action not in ("します", "あります", "います", "やります"):
        stem = action[:-len("ます")]
        forms.append(stem + "る")
        godan_ending = MASU_GODAN_DICTIONARY_ENDINGS.get(stem[-1:] or "")
        if godan_ending:
            forms.append(stem[:-1] + godan_ending)
        if action.endswith("します"):
            noun = action[:-len("します")]
            if len(noun) >= 2:
                forms.append(noun + "する")
    return tuple(dict.fromkeys(forms))
'''
assert text.count(old) == 1
path.write_text(text.replace(old, new))
print('patched')
