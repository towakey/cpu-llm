src = open('memory_server.py').read()
old = """    if re.fullmatch(r"[0-9]{1,2}月[0-9]{1,2}日(?:に)?", time_lead.group(0)):
        return False"""
assert src.count(old) == 1
new = """    if re.fullmatch(r"[0-9]{1,2}月[0-9]{1,2}日(?:に)?", time_lead.group(0)):
        return False
    # span-covering-present time words (`今月`/`今週`/`今週末`): the strict-future
    # classification exists for plan writes (the span extends past today), but the span
    # includes the elapsed present, so a past-tense query about it is a coherent recall
    # question — same benefit-of-doubt as the year-less absolute date arm above
    if time_lead.group(0).rstrip("に") in ("今月", "今週", "今週末"):
        return False"""
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied')
