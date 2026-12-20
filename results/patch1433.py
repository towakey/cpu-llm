# #1433: plan verb-change + quantity corrections — family completion.
# `明日泳ぐ予定`+`いや、走る` and `明日2時間泳ぐ予定`+`いや、3時間泳ぐ` are honest-None
# with the plan unrevised. same replacement license as the past arms (#1276 いや license):
# bare verb input = verb substitution, quantity input = quantity substitution.
# apply AFTER battery199 completes — battery-edit prohibition
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
anchor = '''            # time substitution (`いや、明後日泳ぐ` after `明日母と泳ぐ予定`): a bare-action'''
insert = '''            # verb-change (`いや、走る` after `明日泳ぐ予定`) and quantity-change
            # (`いや、3時間泳ぐ` after `明日2時間泳ぐ予定`) corrections: honest-None with
            # the plan unrevised (scan 952). same replacement license as the past arms —
            # a bare different verb substitutes the verb; a quantity-carrying input with
            # the same verb substitutes the quantity
            if plan_frag and not plan_frag.group("adjunct") and not plan_in_time:
                pin_action = plan_frag.group("action")
                if "を" not in plan_rest and plan_rest.endswith("予定"):
                    plan_core = plan_rest[:-len("予定")]
                    pq, pm, pb = split_event_action_quantity(plan_core)
                    pin_qty_m = re.match(r"([0-9０-９一二三四五六七八九十]+(?:時間|分|回|個|本|枚|人|匹|羽|頭|台|軒|隻|足|話|ページ|杯|冊|セット|ラウンド|周回|ゲーム|メートル|センチ))?", pin_action)
                    pin_qty = pin_qty_m.group(1) or "" if pin_qty_m else ""
                    pin_bare = pin_action[len(pin_qty):] if pin_qty else pin_action
                    if pb and pin_bare and pb != pin_bare and not pq and not pin_qty:
                        plan_new = (plan_in_time or plan_time) + (pm or "") + pin_action + "予定"
                        plan_dates = sorted(event_date_counts(plan_target))
                        return "event_rewrite", topic_for_event(plan_target) or "", plan_target, plan_new, plan_dates[-1] if plan_dates else None, topic_for_event(plan_new) or plan_dest_key(plan_new)
                    if pb and pin_bare and pb == pin_bare and pin_qty and pq != pin_qty:
                        plan_new = (plan_in_time or plan_time) + (pm or "") + pin_qty + pb + "予定"
                        plan_dates = sorted(event_date_counts(plan_target))
                        return "event_rewrite", topic_for_event(plan_target) or "", plan_target, plan_new, plan_dates[-1] if plan_dates else None, topic_for_event(plan_new) or plan_dest_key(plan_new)
            # time substitution (`いや、明後日泳ぐ` after `明日母と泳ぐ予定`): a bare-action'''
if anchor not in text:
    print("ANCHOR MISSING")
else:
    text = text.replace(anchor, insert, 1)
    p.write_text(text)
    print("patch1433 applied")
