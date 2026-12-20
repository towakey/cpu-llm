from pathlib import Path
p = Path('memory_server.py')
src = p.read_text()
# 1. global declaration
old1 = 'DISCOURSE_SM_PREV_WRITE = None'
assert src.count(old1) == 1
new1 = 'DISCOURSE_SM_PREV_WRITE = None\n# parallel write-turn pointer tracking only VERB-carrying event writes: bare eval writes\n# (`泳ぎは面白かった`) update DISCOURSE_SM_PREV_WRITE for eval corrections, but a later\n# verb-change correction (`いや、走った`) cannot pair against a verb-less eval surface —\n# the input then writes as a fresh undated event while the original survives (scan 685\n# triple corruption). verb-change arms fall back to this pointer when adjacent is eval\nDISCOURSE_SM_PREV_VERB_WRITE = None'
src = src.replace(old1, new1, 1)
# 2. update at write-tracking sites
old2 = '''                DISCOURSE_SM_PREV_WRITE = event
                if RECONSOLIDATION_ENABLED:
                    return ""
                return canonical_event_text(topic, experience_index.get(topic, []))'''
assert src.count(old2) == 1
new2 = '''                DISCOURSE_SM_PREV_WRITE = event
                if not re.fullmatch(r"[^を]{1,15}は[^をは]{1,10}(?:かった|い|です|だ)", event[len(event_time_prefix(event)):]):
                    DISCOURSE_SM_PREV_VERB_WRITE = event
                if RECONSOLIDATION_ENABLED:
                    return ""
                return canonical_event_text(topic, experience_index.get(topic, []))'''
src = src.replace(old2, new2, 1)
old3 = '''                if multi_writes[-1][1]:
                    DISCOURSE_SM_PREV_WRITE = multi_writes[-1][1]'''
assert src.count(old3) == 1
new3 = '''                if multi_writes[-1][1]:
                    DISCOURSE_SM_PREV_WRITE = multi_writes[-1][1]
                    mw_last = multi_writes[-1][1]
                    if not re.fullmatch(r"[^を]{1,15}は[^をは]{1,10}(?:かった|い|です|だ)", mw_last[len(event_time_prefix(mw_last)):]):
                        DISCOURSE_SM_PREV_VERB_WRITE = mw_last'''
src = src.replace(old3, new3, 1)
# 3. global declaration inside latest_user_memory_text (the write-tracking function) —
# parse_event_correction only READS the pointer so no declaration is needed there
old4 = '                        global DISCOURSE_SM_PREV_WRITE'
assert src.count(old4) == 1
new4 = '                        global DISCOURSE_SM_PREV_WRITE, DISCOURSE_SM_PREV_VERB_WRITE'
src = src.replace(old4, new4, 1)
# 4. verb-change arm: evaluate against a dedicated effective-adjacent local
old5 = '''            if not it_vo_time:
                it_input_parts = intransitive_event_action_parts(it_topic, it_event)
                it_adj_parts = intransitive_event_action_parts(topic_for_event(it_adjacent) or "", it_adjacent)
                if it_input_parts and it_adj_parts and not it_input_parts[0] and it_adj_parts[1]:'''
assert src.count(old5) == 1
new5 = '''            if not it_vo_time:
                it_input_parts = intransitive_event_action_parts(it_topic, it_event)
                it_adj_parts = intransitive_event_action_parts(topic_for_event(it_adjacent) or "", it_adjacent)
                if it_input_parts and (not it_adj_parts or not it_adj_parts[1]) and DISCOURSE_SM_PREV_VERB_WRITE and DISCOURSE_SM_PREV_VERB_WRITE != it_adjacent:
                    # eval-intervened correction (`昨日母と泳いだ` → `面白かった` → `いや、走った`):
                    # the eval write owns adjacency but carries no verb to pair against —
                    # without the verb-write fallback the input writes as a fresh undated
                    # event while the original survives (the scan 685 triple corruption)
                    it_alt_parts = intransitive_event_action_parts(topic_for_event(DISCOURSE_SM_PREV_VERB_WRITE) or "", DISCOURSE_SM_PREV_VERB_WRITE)
                    if it_alt_parts and it_alt_parts[1]:
                        it_adjacent = DISCOURSE_SM_PREV_VERB_WRITE
                        it_adj_parts = it_alt_parts
                if it_input_parts and it_adj_parts and not it_input_parts[0] and it_adj_parts[1]:'''
src = src.replace(old5, new5, 1)
p.write_text(src)
print('done')
