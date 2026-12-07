# server-side hierarchical memory test: knowledge_index reconsolidates an evicted canonical episode
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/server_reconsolidation.json")
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "test_reconsolidation_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "test_reconsolidation_knowledge.json")
os.environ["IMPORTANCE_PATH"] = str(ROOT / "results" / "test_reconsolidation_knowledge_importance.json")
Path(os.environ["IMPORTANCE_PATH"]).unlink(missing_ok=True)
os.environ["EXPERIENCE_PATH"] = str(ROOT / "results" / "test_reconsolidation_experience.jsonl")
os.environ.setdefault("COPY_EPISODE_PROMPT_BOOST", "4")
for path in (os.environ["MEMORY_PATH"], os.environ["KNOWLEDGE_PATH"], os.environ["EXPERIENCE_PATH"]):
    Path(path).unlink(missing_ok=True)

sys.path.insert(0, str(ROOT))
import memory_server as srv

topic = "日本語"
aspects = ["かつての日本領だった国"]
srv.knowledge_index[topic] = list(aspects)
srv.save_knowledge(srv.knowledge_index)
srv.memory_state = None

first = srv.reconsolidate_topic(topic)
prompt_ids = srv.encode(f"ユーザー: 好きな{topic}は？\n応答: ")
present = srv.cache_has_prompt(srv.memory_state, prompt_ids)
second = srv.reconsolidate_topic(topic)
actual, _, _ = srv.generate(f"ユーザー: 好きな{topic}は？\n応答: ", max_tokens=80, temperature=0.0, memory_text="")
expected = aspects[0] + "です。"

write_messages = [{"role": "user", "content": "好きな食べ物はすしです"}]
write_text = srv.latest_user_memory_text(write_messages)
knowledge_write_ok = srv.knowledge_index.get("user:食べ物") == ["すし"] and "応答: すしです。◆" in write_text
srv.latest_user_memory_text([{"role": "user", "content": "いや、好きな食べ物はすしではなく刺身です"}])
personal_correction_index_ok = srv.knowledge_index.get("user:食べ物") == ["刺身"]

import threading
import urllib.request
from http.server import ThreadingHTTPServer

server = ThreadingHTTPServer(("127.0.0.1", 0), srv.Handler)
thread = threading.Thread(target=server.serve_forever, daemon=True)
thread.start()
port = server.server_address[1]

def post(content):
    body = json.dumps({"messages": [{"role": "user", "content": content}], "temperature": 0.0}, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))["choices"][0]["message"]["content"]

http_topic = "映画"
post(f"{http_topic}は家族で見るものです。")
srv.memory_state = None
http_actual = post(f"{http_topic}とは？")
http_alt_actual = post(f"{http_topic}は何？")
http_want_actual = post(f"{http_topic}について知りたい")
http_explain_actual = post(f"{http_topic}を説明して")
http_casual_actual = post(f"{http_topic}って何？")
http_kind_actual = post(f"{http_topic}はどんなもの？")
http_know_actual = post(f"{http_topic}を知ってる？")
http_meaning_actual = post(f"{http_topic}ってどういう意味？")
http_no_koto_actual = post(f"{http_topic}のこと教えて")
http_curious_unknown = post("未知語が気になる")
http_meaning_unknown = post("未知語ってどういう意味？")
http_unknown = post("未知語とは？")
http_alt_unknown = post("未知語は何？")
http_want_unknown = post("未知語を知りたい")
http_casual_unknown = post("未知語って何？")
post("音楽は静かなものです。")
post("いや、音楽は騒がしいものです。")
correction_before_evict = post("音楽とは？")
srv.memory_state = None
correction_after_evict = post("音楽とは？")
post("本とは知識を得るものだ。")
srv.memory_state = None
natural_actual = post("本とは？")
post("花は赤いものです。")
srv.knowledge_index["花"] = ["青いもの"]
srv.save_knowledge(srv.knowledge_index)
conflict_actual = post("花とは？")
srv.knowledge_index["野菜"] = ["食用の草本植物の総称"]
srv.save_knowledge(srv.knowledge_index)
post("好きな野菜はトマトです")
namespace_wiki_actual = post("野菜について教えて")
namespace_personal_actual = post("好きな野菜は？")
namespace_wiki_after_actual = post("野菜について教えて")
server.shutdown()
server.server_close()

result = {
    "first_reconsolidated": first,
    "prompt_present": present,
    "second_reconsolidated": second,
    "expected": expected,
    "actual": actual,
    "exact": actual == expected,
    "knowledge_write_ok": knowledge_write_ok,
    "personal_correction_index_ok": personal_correction_index_ok,
    "http_expected": "家族で見るものです。",
    "http_actual": http_actual,
    "http_exact": http_actual == "家族で見るものです。",
    "http_alt_actual": http_alt_actual,
    "http_alt_exact": http_alt_actual == "家族で見るものです。",
    "http_want_actual": http_want_actual,
    "http_want_exact": http_want_actual == "家族で見るものです。",
    "http_explain_actual": http_explain_actual,
    "http_explain_exact": http_explain_actual == "家族で見るものです。",
    "http_casual_exact": http_casual_actual == "家族で見るものです。",
    "http_kind_exact": http_kind_actual == "家族で見るものです。",
    "http_know_exact": http_know_actual == "家族で見るものです。",
    "http_meaning_exact": http_meaning_actual == "家族で見るものです。",
    "http_no_koto_exact": http_no_koto_actual == "家族で見るものです。",
    "http_curious_unknown_ok": http_curious_unknown == "未知語についてはまだ知りません。教えてもらえれば覚えます。",
    "http_meaning_unknown_ok": http_meaning_unknown == "未知語についてはまだ知りません。教えてもらえれば覚えます。",
    "extra_query_forms_ok": all(
        srv.FACT_QUERY_RE.fullmatch(form.format(topic=http_topic))
        for form in (
            "{topic}とは何？",
            "{topic}は何なの？",
            "{topic}って何なの？",
            "{topic}はどういう意味？",
            "{topic}ってどういうこと？",
            "{topic}はどういうこと？",
            "{topic}のことを教えて",
            "{topic}について教えてほしい",
            "{topic}を教えてほしい",
            "{topic}のこと知ってる？",
            "{topic}のことを知ってる？",
        )
    ),
    "http_unknown": http_unknown,
    "http_unknown_ok": http_unknown == "未知語についてはまだ知りません。教えてもらえれば覚えます。",
    "http_alt_unknown": http_alt_unknown,
    "http_alt_unknown_ok": http_alt_unknown == "未知語についてはまだ知りません。教えてもらえれば覚えます。",
    "http_want_unknown": http_want_unknown,
    "http_want_unknown_ok": http_want_unknown == "未知語についてはまだ知りません。教えてもらえれば覚えます。",
    "http_casual_unknown_ok": http_casual_unknown == "未知語についてはまだ知りません。教えてもらえれば覚えます。",
    "correction_before_evict": correction_before_evict,
    "correction_after_evict": correction_after_evict,
    "correction_expected": "騒がしいものです。",
    "correction_exact": correction_before_evict == "騒がしいものです。" and correction_after_evict == "騒がしいものです。",
    "correction_index_ok": srv.knowledge_index.get("音楽") == ["騒がしいもの"],
    "natural_actual": natural_actual,
    "natural_exact": natural_actual == "知識を得るものです。",
    "natural_index_ok": srv.knowledge_index.get("本") == ["知識を得るもの"],
    "conflict_actual": conflict_actual,
    "conflict_exact": conflict_actual == "青いものです。",
    "namespace_wiki_exact": namespace_wiki_actual == "食用の草本植物の総称です。",
    "namespace_personal_exact": namespace_personal_actual == "トマトです。",
    "namespace_wiki_after_exact": namespace_wiki_after_actual == "食用の草本植物の総称です。",
}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
