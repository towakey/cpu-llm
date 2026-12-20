"""#1430: object-event manner correction extension.

`昨日映画をゆっくり見た` + `いや、強く見た` was ack-without-effect + junk write under the
fake stem 見: the manner arm excluded object targets wholesale. canonical object surfaces
carry manner inside the action segment — same substitution logic modulo the object shell.
adjunct-carrying object targets stay honest scope boundary.
"""
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''            manner_target = DISCOURSE_WRITE_ADJACENT_EVENT
            if not event_is_negative(manner_target) and not event_is_future(manner_target) and "を" not in manner_target and "て" not in manner_target:'''
new = '''            manner_target = DISCOURSE_WRITE_ADJACENT_EVENT
            # object-event manner path (#1430): the action segment carries manner the same
            # way — adjunct-carrying object targets stay honest scope boundary
            if not event_is_negative(manner_target) and not event_is_future(manner_target) and "を" in manner_target and "て" not in manner_target:
                manner_time = event_time_prefix(raw_rest)
                manner_body = raw_rest[len(manner_time):] if manner_time else raw_rest
                in_qty, in_manner, in_bare = split_event_action_quantity(manner_body)
                mannerish = in_qty or in_manner
                if (
                    in_bare and mannerish and manner_body == mannerish + in_bare
                    and not re.search(r"[0-9０-９一二三四五六七八九十]", mannerish)
                    and not re.search(r"(?:回|個|本|枚|人|匹|羽|頭|台|軒|隻|足|話|ページ|杯|冊|セット|ラウンド|周回|ゲーム|メートル|センチ|時間|分)$", mannerish)
                ):
                    mt_prefix = event_time_prefix(manner_target)
                    mt_rest = manner_target[len(mt_prefix):]
                    mt_object, mt_actionseg = mt_rest.split("を", 1)
                    obj_topic = topic_for_event(manner_target) or ""
                    obj_parts = object_event_action_parts(obj_topic, manner_target)
                    if obj_parts and not obj_parts[0] and obj_parts[1]:
                        t_qty, t_manneradj, t_bare = split_event_action_quantity(obj_parts[1])
                        t_qty_numeral = bool(t_qty and re.search(r"[0-9０-９一二三四五六七八九十]", t_qty))
                        t_qty_degree = bool(t_qty and not t_qty_numeral)
                        qty_preserve = t_qty if t_qty_numeral else ""
                        composition_match = obj_parts[1] == (t_qty or "") + (t_manneradj or "") + t_bare
                        manner_differs = (t_qty_degree and t_qty != mannerish) or (t_manneradj and t_manneradj != mannerish) or (not t_qty_degree and not t_manneradj)
                        if (
                            t_bare and in_bare == t_bare
                            and not re.search(r"[とでにへがは]", t_manneradj)
                            and composition_match and manner_differs
                        ):
                            manner_dates = sorted(event_date_counts(manner_target))
                            manner_new = (manner_time or mt_prefix) + mt_object + "を" + qty_preserve + mannerish + t_bare
                            return "event_rewrite", obj_topic, manner_target, manner_new, manner_dates[-1] if manner_dates else None, None
            if not event_is_negative(manner_target) and not event_is_future(manner_target) and "を" not in manner_target and "て" not in manner_target:'''
assert old in text and new not in text
text = text.replace(old, new, 1)
p.write_text(text)
print("patch applied")
