from pathlib import Path
path = Path('memory_server.py')
text = path.read_text()
old = '''    polite_terminal = re.search(r"([^をはがにへ？\\s、。]{1,10}ます)か[?？]?$", content)
    if polite_terminal and polite_terminal.group(1) in polite_future_to_casual():
        content = re.sub(r"か[?？]?$", "？", content)
'''
new = '''    polite_terminal = re.search(r"([^をはがにへ？\\s、。]{1,10}ます)か[?？]?$", content)
    if polite_terminal:
        terminal_action = next(
            (action for action in sorted(polite_future_to_casual(), key=len, reverse=True) if polite_terminal.group(1).endswith(action)),
            None,
        )
        if terminal_action:
            content = re.sub(r"か[?？]?$", "？", content)
'''
assert text.count(old) == 1
path.write_text(text.replace(old, new))
print('patched')
