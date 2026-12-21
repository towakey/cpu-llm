src = open('memory_server.py').read()
old = '''    month_listing = re.fullmatch(r"([0-9]{1,2})月(?:に)?(?:って)?は?(?:何か|なにか|何|なに)(?:を)?(?:した|しました|してた|していた|やった|食べた|食べました|食べてた|飲んだ|飲みました|買った|買いました)(?:の|っけ)?(?:か)?？", content)
    if month_listing:
        return month_listing.group(1) + "月", False'''
assert src.count(old) == 1
new = old + '''
    # month plan listing (`1月の予定は？`/`1月に予定ある？`): the standard future regexes
    # require the time particle inside EVENT_TIME_PATTERN, but the casual genitive shape
    # drops に — mirror the past listing above with future=True
    month_plan = re.fullmatch(r"([0-9]{1,2})月(?:に)?(?:の)?予定(?:は|が)?(?:ある|あります)?(?:の)?(?:か)?[?？]", content)
    if month_plan:
        return month_plan.group(1) + "月", True'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied')
