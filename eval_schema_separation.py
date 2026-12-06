# schema separation eval (open-questions Q26): can favorite-schema (personal) and generic-schema
# (encyclopedic) episodes coexist without interference? measures per-schema retrieval and cross-contamination
import json
import os
from pathlib import Path
import torch
from eval_echo_modellevel import build_model, update, gen_raw

ROOT = Path(__file__).parent
CHECKPOINT = os.environ.get("CHECKPOINT", "checkpoints/japanese_gen05_seed1337.pt")
RESULT = ROOT / os.environ.get("RESULT", "results/schema_separation.json")

ckpt = torch.load(CHECKPOINT, map_location="cpu", weights_only=False)
model, meta = build_model(ckpt)
stoi, itos = meta["stoi"], meta["itos"]

def expect_hit(out, value):
    return f"{value}です" in out

rows = []
def case(name, writes, query, expect):
    state = None
    for w in writes:
        state = update(model, w, stoi, state)
    out = gen_raw(model, stoi, itos, query, state)
    hit = expect_hit(out, expect)
    rows.append({"case": name, "query": query, "expect": expect, "actual": out[:40], "exact": hit})
    print(("PASS" if hit else "FAIL"), name, "->", repr(out[:30]))

# random-ish kana names to avoid trained CATEGORY_KINDS overfit; use novel kinds
K1, V1 = "けひこ", "さにょ"      # personal target
K2, V2 = "はもつ", "りぬめ"      # generic target

# 1. generic schema alone: write generic fact, query とは form
case("generic-alone-toha", [f"ユーザー: {K2}は{V2}です。\n"], f"{K2}とは？", V2)
# 2. generic schema, 何ですか form
case("generic-alone-nanika", [f"ユーザー: {K2}は{V2}です。\n"], f"{K2}は何ですか？", V2)
# 3. favorite schema baseline control
case("favorite-alone", [f"ユーザー: 好きな{K1}は{V1}です。\n"], f"好きな{K1}は？", V1)
# 4. SEPARATION: same topic token in both schemas — personal 好きなX vs encyclopedic X
# (the real-world collision shape: 好きな野菜=トマト vs 野菜=食用の草本植物)
KT, VP, VG = "むめろ", "たす", "へきらぬ"
both = [f"ユーザー: 好きな{KT}は{VP}です。\n", f"ユーザー: {KT}は{VG}です。\n"]
case("separation-favorite-query", both, f"好きな{KT}は？", VP)
case("separation-generic-query", both, f"{KT}とは？", VG)
# 5. cross-contamination probes: does one schema's query pull the other's value?
rows2 = []
state = None
for w in both:
    state = update(model, w, stoi, state)
out_fav = gen_raw(model, stoi, itos, f"好きな{KT}は？", state)
out_gen = gen_raw(model, stoi, itos, f"{KT}とは？", state)
cross = {"favorite_has_generic": VG in out_fav, "generic_has_favorite": VP in out_gen,
         "fav_out": out_fav[:30], "gen_out": out_gen[:30]}
print("cross-contamination:", cross)

summary = {}
for r in rows:
    summary[r["case"]] = int(r["exact"])
out = {"checkpoint": CHECKPOINT, "cases": summary, "cross": cross,
       "pass": sum(summary.values()), "total": len(rows)}
RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"pass": out["pass"], "total": out["total"]}, ensure_ascii=False))
