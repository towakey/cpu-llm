from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    habitual_verb = re.fullmatch(
        r"(?P<freq>毎日|毎朝|毎晩|毎週|毎月)(?P<te>走って|泳いで|働いて|通って|遊んで|歩いて|飲んで|食べて|読んで|書いて|聞いて|見て)る(?:の)?。?",
        normalized,
    )
    if habitual_verb:'''
new='''    # past habitual (`毎日走った`/`毎日映画を見た`): same design as the progressive frames —
    # stored verbatim with no inference to specific occurrences. indexed under the activity
    # stem (intransitive) or the object. negatives are excluded (`毎日走らなかった` is a
    # habit-interruption claim, different semantics); chains are impossible by shape
    past_habitual = re.fullmatch(
        r"(?P<freq>毎日|毎朝|毎晩|毎週|毎月)(?P<companion>" + EVENT_COMPANION_CORE + r"と)?(?P<action>走った|泳いだ|働いた|遊んだ|歩いた|寝た)(?:の)?。?",
        normalized,
    )
    if past_habitual:
        past_habitual_stem = {"走った": "走り", "泳いだ": "泳ぎ", "働いた": "働き", "遊んだ": "遊び", "歩いた": "歩き", "寝た": "寝"}[past_habitual.group("action")]
        return past_habitual_stem, normalized
    past_habitual_object = re.fullmatch(
        r"(?P<freq>毎日|毎朝|毎晩|毎週|毎月)(?P<companion>" + EVENT_COMPANION_CORE + r"と)?(?P<object>[^をはがにへ？\\s、。]{1,10}?)を(?P<action>[^をはがにへ、。]{1,15}(?:た|だ|ました))(?:の)?。?",
        normalized,
    )
    if (past_habitual_object and len(past_habitual_object.group("object")) >= 2
            and canonical_event_topic(past_habitual_object.group("object")) is not None
            and not re.search(r"(なかった|ませんでした|ずに|ないで)", past_habitual_object.group("action"))):
        return past_habitual_object.group("object"), normalized
    habitual_verb = re.fullmatch(
        r"(?P<freq>毎日|毎朝|毎晩|毎週|毎月)(?P<te>走って|泳いで|働いて|通って|遊んで|歩いて|飲んで|食べて|読んで|書いて|聞いて|見て)る(?:の)?。?",
        normalized,
    )
    if habitual_verb:'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1143 applied')
