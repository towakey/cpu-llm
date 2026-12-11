# parser coverage benchmark: categorized realistic Japanese daily-conversation sentences,
# scored as parse / honest-reject / silent-corruption risk. unlike the regression suites this
# measures coverage breadth, so unknowns are reported not failed. usage:
#   source evalenv.sh && python probe_parser_coverage.py
import sys

sys.path.insert(0, ".")
import memory_server as srv

# (sentence, expect) — expect is "event" (should parse), "reject" (honest fallback correct),
# or "unknown" (not yet classified). corruption = parses to something wrong; detected manually
# from the printed surface, so the report prints surfaces for review.
CASES = [
    # daily activities
    ("昨日映画を見た", "event"), ("昨日カレーを作った", "event"), ("昨日ジムに行った", "event"),
    ("昨日5キロ走った", "event"), ("昨日残業した", "event"), ("昨日は休みだった", "event"),
    ("昨日一日中寝ていた", "event"), ("昨日働いていた", "event"), ("昨日寝すぎた", "event"),
    ("昨日うっかり財布を忘れた", "event"), ("昨日思い出し笑いした", "event"),
    # social
    ("昨日友達とランチに行った", "event"), ("昨日久しぶりに高校の友達に会った", "event"),
    ("昨日娘と公園に行った", "event"), ("昨日母と映画を見た", "event"),
    # plans
    ("明日歯医者に行く", "event"), ("来週末実家に帰る", "event"), ("明日友達とランチする", "event"),
    ("来週健康診断がある", "event"), ("明日の午後に歯医者に行く", "event"),
    # health
    ("昨日頭痛がした", "event"), ("昨日歯が痛かった", "event"), ("昨日なかなか寝られなかった", "event"),
    ("昨日病院に行った", "event"), ("昨日薬を飲んだ", "event"),
    # states/impersonal
    ("昨日雨が降った", "event"), ("昨日バスが遅れた", "event"), ("昨日荷物が届いた", "event"),
    ("昨日仕事が忙しかった", "event"), ("昨日は雨だった", "event"),
    # quantities/durations
    ("昨日2時間歩いた", "event"), ("昨日3回泳いだ", "event"), ("昨日30分間走った", "event"),
    # casual variants
    ("昨日映画見た", "event"), ("さっきメールを送った", "event"), ("昨日ついカレーを食べちゃった", "event"),
    ("あそうだ、来週末実家に帰る", "event"), ("昨日のことだけど、昼にラーメン食べた", "event"),
    ("そういや、昨日映画を見た", "event"),
    # negatives
    ("昨日映画を見なかった", "event"), ("昨日寝なかった", "event"), ("昨日走らなかった", "event"),
    # progressive/excess
    ("昨日読んでいた", "event"), ("昨日食べすぎた", "event"),
    # deliberate rejections (honest fallback is CORRECT)
    ("昨日の夜空を見た", "reject"),  # 夜空 compound — daypart collision
    ("昨日またたびを使った", "event"),  # またたび must survive as noun
    ("明日また映画を見る", "reject"),  # また stripping deliberately rejected
    ("昨日あまり寝られなかった", "reject"),  # negative scope modifier
    ("昨日全然眠れなかった", "reject"),
    ("一昨日から風邪をひいている", "reject"),  # continuing state — documented design
    ("昨日の夜更かしした", "reject"),  # daypart collision correct reject
    # known gaps (honest fallback, not yet supported)
    ("昨日会議が3件あった", "unknown"),  # counted existence
    ("週末テニスをした", "unknown"),  # bare 週末 tense-dependent
    ("それおいしかった", "unknown"),  # anaphora evaluation
    ("昨日はなんだか疲れた", "unknown"),
]

results = {"event_ok": [], "event_fail": [], "reject_ok": [], "reject_fail": [], "unknown_parse": [], "unknown_reject": []}
for sentence, expect in CASES:
    parsed = srv.parse_event_write(sentence)
    if expect == "event":
        results["event_ok" if parsed else "event_fail"].append((sentence, parsed[1] if parsed else None))
    elif expect == "reject":
        results["reject_ok" if not parsed else "reject_fail"].append((sentence, parsed[1] if parsed else None))
    else:
        results["unknown_parse" if parsed else "unknown_reject"].append((sentence, parsed[1] if parsed else None))

total = len(CASES)
supported = len(results["event_ok"])
correct_rejects = len(results["reject_ok"])
print(f"supported: {supported}/{total - sum(1 for _, e in CASES if e != 'event')} event cases")
print(f"correct rejects: {correct_rejects}")
print()
if results["event_fail"]:
    print("EVENT GAPS (should parse):")
    for sent, _ in results["event_fail"]:
        print("  ", sent)
if results["reject_fail"]:
    print("REJECT FAILURES (parsed but should reject — REVIEW FOR CORRUPTION):")
    for sent, surface in results["reject_fail"]:
        print("  ", sent, "->", surface)
print()
print("surface spot check (verify truthfulness):")
for sent, surface in results["event_ok"][:12]:
    print("  ", sent, "->", surface)
coverage = supported / sum(1 for _, e in CASES if e == "event")
print(f"\nevent coverage: {supported}/{sum(1 for _, e in CASES if e == 'event')} = {coverage:.0%}")
print("reject correctness:", correct_rejects, "/", sum(1 for _, e in CASES if e == "reject"))
