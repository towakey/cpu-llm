# #1455: weather/occurrence subject-change correction — `昨日雨が降った`+`いや、雪が降った`
# was coexistence+date-losing independent write (scan 1037): the input rewrites the same
# kind of event with a different subject — replacement semantics, retracting the original.
# narrow: same verb+same target shape only; different-verb inputs stay honest-None
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
anchor = '''        # object-desire object-change correction (#1454): `パンが食べたい`+`いや、寿司が'''
assert anchor in text
arm = '''        # weather/occurrence subject-change correction (#1455): `昨日雨が降った`+`いや、雪が
        #降った` was coexistence+date-losing independent write (scan 1037). narrow: same verb
        # only — different-verb inputs are domain shifts and stay honest-None
        weather_target = DISCOURSE_WRITE_ADJACENT_EVENT
        if weather_target and "を" not in raw_rest:
            weather_verbs = "降った|降りました|やんだ|やみました|積もった|積もりました|吹いた|鳴った"
            wt_time = event_time_prefix(weather_target)
            wt_rest = weather_target[len(wt_time):]
            wt = re.fullmatch(r"(?P<subject>[^をはがにへ？\\s、。]{1,10})が(?P<verb>" + weather_verbs + r")", wt_rest)
            wi_time = event_time_prefix(raw_rest)
            wi_body = raw_rest[len(wi_time):] if wi_time else raw_rest
            wi = re.fullmatch(r"(?P<subject>[^をはがにへ？\\s、。]{1,10})が(?P<verb>" + weather_verbs + r")[。]?", wi_body)
            if wt and wi and wt.group("verb") == wi.group("verb") and wt.group("subject") != wi.group("subject"):
                weather_new = (wi_time or wt_time) + wi.group("subject") + "が" + wi.group("verb")
                weather_dates = sorted(event_date_counts(weather_target))
                return "event_rewrite", wt.group("subject"), weather_target, weather_new, weather_dates[-1] if weather_dates else None, wi.group("subject")
        # object-desire object-change correction (#1454): `パンが食べたい`+`いや、寿司が'''
text = text.replace(anchor, arm, 1)
p.write_text(text)
print("patch1455 applied")
