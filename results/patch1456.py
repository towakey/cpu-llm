# #1456: adj-state date verification — `今日楽しかった？` echoed `昨日楽しかった`
# (scan 1026): the adj_confirm extraction discards the time group, so the retrieval
# echo never verifies dates while movement/object events do (game1089 contract).
# the extraction layer already reads experience_index for the alt-query shape (same
# function), so date-filter there: an explicit-time query over same-topic memories
# whose dates provably disjoint falls to honest fallback instead of echoing the
# contradicting-date memory. bare queries and dateless memories stay unaffected
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''    if adj_confirm:
        return adj_confirm.group("adj")'''
new = '''    if adj_confirm:
        adj_time = adj_confirm.group(1)
        if adj_time:
            adj_query_dates = time_target_dates(adj_time)
            adj_memories = experience_index.get(adj_confirm.group("adj"), [])
            if adj_query_dates and adj_memories:
                adj_stored = set()
                for adj_event in adj_memories:
                    adj_stored |= stored_event_dates(adj_event)
                if adj_stored and not adj_query_dates.intersection(adj_stored):
                    return None
        return adj_confirm.group("adj")'''
assert old in text, "anchor missing"
assert text.count(old) == 1
text = text.replace(old, new, 1)
p.write_text(text)
print("patch1456 applied")
