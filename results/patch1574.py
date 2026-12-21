src = open('memory_server.py').read()
old = '''            if plan_frag and not plan_frag.group("adjunct") and plan_in_time and plan_in_time != plan_time:'''
assert src.count(old) == 1
new = '''            # destination restatement redating (`いや、再来週旅行に行く予定` after
            # `来週旅行に行く予定` — scan 1506): the input adjunct chain is the plan's OWN
            # destination restated, not a modification — blocking it forced an independent
            # write and the original survived. adjunct identity with the plan plus a new
            # time is a pure redating: rebuild as new time + the plan's own rest verbatim
            plan_rest_core = plan_rest[:-len("予定")] if plan_rest.endswith("予定") else plan_rest
            plan_rest_adj_m = re.match(r"(?P<adjunct>(?:[^をはがにへと、。]{1,10}(?:に|で|と|へ))+)", plan_rest_core)
            plan_restate_adjunct = bool(plan_frag and plan_frag.group("adjunct") and plan_rest_adj_m and plan_frag.group("adjunct") == plan_rest_adj_m.group("adjunct"))
            if plan_frag and plan_restate_adjunct and plan_in_time and plan_in_time != plan_time:
                rest_action = plan_rest_core[len(plan_rest_adj_m.group("adjunct")):]
                ra_pq, ra_pm, ra_pb = split_event_action_quantity(rest_action)
                if ra_pb and ra_pb == plan_frag.group("action") and not ra_pq:
                    plan_new = plan_in_time + plan_rest_core + "予定"
                    plan_dates = sorted(event_date_counts(plan_target))
                    return "event_rewrite", topic_for_event(plan_target) or "", plan_target, plan_new, plan_dates[-1] if plan_dates else None, topic_for_event(plan_new) or plan_dest_key(plan_new)
            if plan_frag and not plan_frag.group("adjunct") and plan_in_time and plan_in_time != plan_time:'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied1574')
