src = open('memory_server.py').read()
old = '''            if plan_in_body.startswith("は"):
                plan_in_body = plan_in_body[1:]'''
assert src.count(old) == 1
new = old + '''
            # explicit 予定 marker in the correction input (`いや、来週映画を見る予定` — scan
            # 1496): the fragment regexes key on bare action endings, so marker-carrying inputs
            # fell through to an independent plan write and the original survived. strip for
            # structure comparison, mirroring the canonical surface design
            if plan_in_body.endswith("予定"):
                plan_in_body = plan_in_body[:-len("予定")]'''
src = src.replace(old, new)
old2 = '''            if plan_obj_frag and "を" in plan_rest and plan_rest.endswith("予定"):
                pl_object, pl_actionseg = plan_rest.split("を", 1)
                pl_core = pl_actionseg[:-len("予定")]
                pq, pm, pb = split_event_action_quantity(pl_core)
                if pb and pb == plan_obj_frag.group("action") and pl_object != plan_obj_frag.group("object"):
                    plan_new = (plan_in_time or plan_time) + plan_obj_frag.group("object") + "を" + pl_actionseg
                    plan_dates = sorted(event_date_counts(plan_target))
                    return "object_replace", topic_for_event(plan_target) or "", plan_target, plan_obj_frag.group("object"), plan_dates[-1] if plan_dates else None'''
assert src.count(old2) == 1
new2 = old2 + '''
                # same-object redating (`いや、来週映画を見る予定` after `明日映画を見る予定`):
                # the object-explicit input carries a new time but the same object+action —
                # single-attribute minimal edit, same license as the verb-only arm
                elif pb and pb == plan_obj_frag.group("action") and pl_object == plan_obj_frag.group("object") and plan_in_time and plan_in_time != plan_time:
                    plan_new = plan_in_time + pl_object + "を" + pl_actionseg
                    plan_dates = sorted(event_date_counts(plan_target))
                    return "event_rewrite", topic_for_event(plan_target) or "", plan_target, plan_new, plan_dates[-1] if plan_dates else None, topic_for_event(plan_new) or plan_dest_key(plan_new)'''
src = src.replace(old2, new2)
open('memory_server.py','w').write(src)
print('applied1571')
