src = open('memory_server.py').read()
old = '''            last_user = next((message_content(message) for message in reversed(msgs) if message.get("role", "user") == "user"), "")
            ack_intent = bool(is_event_write_any(last_user)'''
assert src.count(old) == 1
new = '''            last_user = next((message_content(message) for message in reversed(msgs) if message.get("role", "user") == "user"), "")
            # canonicalize here too (#1729) — the ack recognizer chain ran on the raw message,
            # so hh cancellation/correction inputs executed correctly (memory-text path) but
            # never produced the deterministic ack — neural garbage instead. root cause of the
            # documented ack residual: the third extraction site. idempotent, kanji unaffected
            last_user = canonicalize_hh_event_input(last_user)
            ack_intent = bool(is_event_write_any(last_user)'''
src = src.replace(old, new, 1)
open('memory_server.py','w').write(src)
print('patch1729 applied')
