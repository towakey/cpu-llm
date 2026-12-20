from pathlib import Path
path = Path('memory_server.py')
text = path.read_text()
old = '''    polite_terminal = re.search(r"([^をはがにへ？\\s、。]{1,10}ます)か[?？]?$", content)
    if polite_terminal:
        terminal_action = next(
            (action for action in sorted(polite_future_to_casual(), key=len, reverse=True) if polite_terminal.group(1).endswith(action)),
            None,
        )
        if terminal_action:
            content = re.sub(r"か[?？]?$", "？", content)
'''
new = '''    polite_terminal = re.search(r"[^をはがにへ？\\s、。]{1,10}ますか[?？]?$", content)
    if polite_terminal:
        content = re.sub(r"か[?？]?$", "？", content)
'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''    if not match:
        return None
    obj = match.group("object") or ""
'''
new = '''    if not match:
        return None
    if polite_terminal and match.group("verb") not in polite_future_to_casual():
        return None
    obj = match.group("object") or ""
'''
assert text.count(old) == 1
text = text.replace(old, new)
path.write_text(text)
print('patched')
