# #1437: は-topic particle after time word in plan correction inputs
# (`いや、来週は皮膚科に行く` after `来週歯医者に行く予定`) — the write path strips the
# topic-は but the correction fragment regex doesn't, so the input fell through to an
# independent plan write and both coexisted (scan 969/971 — correction intent lost,
# retracted original survives). strip は right after the time strip — same normalization
# the write path applies
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''            plan_in_time = event_time_prefix(raw_rest)
            plan_in_body = raw_rest[len(plan_in_time):] if plan_in_time else raw_rest
            # polite register normalization (#1436)'''
new = '''            plan_in_time = event_time_prefix(raw_rest)
            plan_in_body = raw_rest[len(plan_in_time):] if plan_in_time else raw_rest
            # topic-は after the time word (#1437): the write path strips it but the
            # fragment regex cannot match it — unstripped inputs fell through to an
            # independent plan write and the correction target survived (coexistence)
            if plan_in_body.startswith("は"):
                plan_in_body = plan_in_body[1:]
            # polite register normalization (#1436)'''
assert old in text, "anchor missing"
text = text.replace(old, new, 1)
p.write_text(text)
print("patch1437 applied")
