# #1435: timeless bare wh+verb future queries (`誰と泳ぐ？`/`どこで泳ぐ？`) — false denial
# family (scan 956/960). the adjunct-wh strip in parse_future_yesno_plan_query requires
# a particle-marked remainder so parse_time_query can own enumeration shapes — but
# parse_time_query ownership only covers TIME-CARRYING shapes (game741 pins all carry
# explicit time: `来週の月曜誰と行く？`). timeless bare wh+verb is unowned by both paths
# and denies memories that exist. strip when the content carries no time word — the
# yes/no echo carries the truthful companion/place surface, answering the wh truthfully
# (same philosophy as the いつ strip). time-carrying shapes untouched — game741 safe
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''    adj_strip = re.match(r"^(?:誰と|だれと|どこで|どこに|どこへ)[、]?(?P<rest>.+)$", content)
    if adj_strip and re.search(r"(?:を|に|へ)", adj_strip.group("rest")):
        content = adj_strip.group("rest")'''
new = '''    adj_strip = re.match(r"^(?:誰と|だれと|どこで|どこに|どこへ)[、]?(?P<rest>.+)$", content)
    if adj_strip and re.search(r"(?:を|に|へ)", adj_strip.group("rest")):
        content = adj_strip.group("rest")
    elif adj_strip and not re.match(EVENT_TIME_PATTERN, content) and not re.search(r"[をはがにへ]", adj_strip.group("rest").rstrip("?？の")):
        # timeless bare wh+verb (`誰と泳ぐ？`): unowned by parse_time_query (its enumeration
        # covers time-carrying shapes — game741 pins all carry explicit time), so the query
        # denied plans that exist. the yes/no echo carries companion/place verbatim
        content = adj_strip.group("rest")'''
assert old in text, "anchor missing"
text = text.replace(old, new, 1)
p.write_text(text)
print("patch1435 applied")
