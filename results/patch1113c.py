from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# remove the block from the same-topic branch
start=s.index('                # chain adjunct correction (`いや、父と映画を見た` on `映画を母と見て本を読んだ`):')
end=s.index('        if "を" not in raw_rest:')
block=s[start:end]
s=s[:start]+s[end:]
# strip trailing whitespace/newlines of block and re-indent check: keep as-is
block=block.rstrip()+'\n'
# insert before the topic-split, inside the verb_object_write gate
anchor='''            if "を" in adjacent and vo_topic != topic_for_event(adjacent):'''
assert s.count(anchor)==1
# the chain adjunct detection applies regardless of whether the input object is the chain's
# primary: second-clause objects never equal the primary. guard on multi-を so plain
# single-clause surfaces keep their dedicated adjunct_replace path (time honoring etc)
hoisted='''            # chain adjunct correction must run BEFORE the topic split: the input object can
            # be any clause's object, and second-clause objects never equal the chain primary
            chain_pre_rest = adjacent[len(event_time_prefix(adjacent)):] if "を" in adjacent else ""
            if chain_pre_rest.count("を") >= 2:
                vo_parts_pre = object_event_action_parts(vo_topic, vo_event)
                if vo_parts_pre and vo_parts_pre[0] and vo_parts_pre[1] and not event_time_prefix(vo_event) and not event_is_negative(adjacent) and not event_is_negative(vo_event) and "ながら" not in chain_pre_rest and "ずに" not in chain_pre_rest:
                    qty_check = r"[0-9０-９一二三四五六七八九十]+(?:時間|分|回|メートル|m|cm|センチ|個|本|枚|人)"
                    cstem_adj = re.sub(r"(?:ました|た|だ)$", "", vo_parts_pre[1])
                    adjslot_re = r"(?:[^をはがにへでとて、。]{1,10}(?:に|で|と|へ))"
                    cl_adj_matches = list(re.finditer(r"(?:^|[てで]|[ただ]り)(" + re.escape(vo_topic) + r")を((?:" + adjslot_re + r")+)" + re.escape(cstem_adj) + r"(?=[てでただ])", chain_pre_rest))
                    cl_adj_matches = [m for m in cl_adj_matches if m.group(2) != vo_parts_pre[0]]
                    pre_adj_matches = list(re.finditer(r"(?:^|[てで]|[ただ]り)((?:" + adjslot_re + r")+)(" + re.escape(vo_topic) + r")を" + re.escape(cstem_adj) + r"(?=[てでただ])", chain_pre_rest))
                    pre_adj_matches = [m for m in pre_adj_matches if m.group(1) != vo_parts_pre[0]]
                    if not re.search(qty_check, vo_parts_pre[0]):
                        if len(cl_adj_matches) == 1 and not re.search(qty_check, cl_adj_matches[0].group(2)):
                            cam = cl_adj_matches[0]
                            chain_adj_new_rest = chain_pre_rest[:cam.start(2)] + vo_parts_pre[0] + chain_pre_rest[cam.end(2):]
                            chain_adj_new = event_time_prefix(adjacent) + chain_adj_new_rest
                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None
                            rekey_adj = vo_topic if cam.start(1) == 0 else None
                            return "event_rewrite", topic_for_event(adjacent) or "", adjacent, chain_adj_new, target_date, rekey_adj
                        if len(pre_adj_matches) == 1 and not re.search(qty_check, pre_adj_matches[0].group(1)):
                            pam = pre_adj_matches[0]
                            chain_adj_new_rest = chain_pre_rest[:pam.start(1)] + vo_parts_pre[0] + chain_pre_rest[pam.end(1):]
                            chain_adj_new = event_time_prefix(adjacent) + chain_adj_new_rest
                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None
                            return "event_rewrite", topic_for_event(adjacent) or "", adjacent, chain_adj_new, target_date, None
            if "を" in adjacent and vo_topic != topic_for_event(adjacent):'''
s=s.replace(anchor,hoisted,1)
p.write_text(s)
print('patch1113c applied')
