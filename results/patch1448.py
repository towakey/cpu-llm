# #1448: object-desire wh queries (`何食べたい？`/`何飲みたい？`) — DESIRE_QUERY_RE covers
# only the activity shape (`何したい？`); object-desire wh fell through to neutral fallback
# while object desires existed. scan all desire items filtered by the asked stem — the
# surfaces carry their own objects so the echo is verbatim-truthful; empty scans get the
# category-named denial the yes/no desire branch already uses
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''                    elif re.search(r"たい(?:なあ|な)?(?:の)?(?:か)?[?？]$", c.strip()) and parse_event_write(re.sub(r"(?:の)?(?:か)?[?？]$", "", c.strip())):'''
new = '''                    elif re.fullmatch(r"(?:何|なに)(?:を|が)?(?:食べ|飲み|見|読み|買い|聞き|使い)たい(?:の)?(?:か)?[?？]", c.strip()):
                        desire_wh_stem = re.fullmatch(r"(?:何|なに)(?:を|が)?(?P<stem>食べ|飲み|見|読み|買い|聞き|使い)たい(?:の)?(?:か)?[?？]", c.strip()).group("stem")
                        desire_wh_rows = [event for _order, _topic, event in all_desire_items() if event.endswith(desire_wh_stem + "たい")]
                        if desire_wh_rows:
                            unknown_reply = chr(10).join(desire_wh_rows) + "。"
                        else:
                            unknown_reply = "その希望はまだ覚えていません。"
                    elif re.search(r"たい(?:なあ|な)?(?:の)?(?:か)?[?？]$", c.strip()) and parse_event_write(re.sub(r"(?:の)?(?:か)?[?？]$", "", c.strip())):'''
assert old in text, "anchor missing"
assert text.count(old) == 1
text = text.replace(old, new, 1)
p.write_text(text)
print("patch1448 applied")
