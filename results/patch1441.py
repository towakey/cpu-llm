# #1441: adjunct-subset leniency in future yes/no verification (`母と泳ぐ？` with
# `明日母と計測館で泳ぐ予定` in memory) — the query verb captures adjunct+verb wholesale
# (`母と泳ぐ`), so composite plans failed the endswith acceptance — false denial lying
# class (scan 985). leniency: decompose the query verb into adjunct+base; accept when the
# base verb matches AND the adjunct string appears verbatim in the surface. self-limiting:
# leniency can only fire when the surface itself carries that exact adjunct — no
# fabrication possible, echo stays verbatim-truthful. same philosophy as #1269 past leniency
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''                                elif not event.endswith(accepted_surfaces) and not yn_chain_hit:
                                    continue'''
new = '''                                elif not event.endswith(accepted_surfaces) and not yn_chain_hit:
                                    # adjunct-subset leniency (#1441): `母と泳ぐ？` captures
                                    # adjunct+verb wholesale as the query verb — a composite
                                    # plan (`明日母と計測館で泳ぐ予定`) never endswith-matches
                                    # and was denied while carrying exactly the asked adjunct.
                                    # decompose and accept when the base verb form matches
                                    # AND the adjunct string is verbatim in the surface —
                                    # self-limiting, no fabrication possible
                                    yn_adj = re.fullmatch(r"([^をはがにへでと、。]{1,6}(?:と|で))([^をはがにへでと、。]{1,10}(?:う|く|ぐ|す|つ|ぬ|ぶ|む|る))", yn_verb)
                                    yn_lenient = False
                                    if yn_adj:
                                        adj_part, base_verb = yn_adj.group(1), yn_adj.group(2)
                                        if adj_part in event:
                                            base_casuals = polite_future_casual_forms(base_verb) or (base_verb,)
                                            base_accepted = (base_verb,) + tuple(form + "予定" for form in base_casuals) + (base_verb + "予定",)
                                            if event.endswith(base_accepted):
                                                yn_lenient = True
                                    if not yn_lenient:
                                        continue'''
assert old in text, "anchor missing"
text = text.replace(old, new, 1)
p.write_text(text)
print("patch1441 applied")
