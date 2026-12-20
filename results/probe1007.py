import sys; sys.path.insert(0,"/home/ubuntu/repos/cpu-llm")
import memory_server as srv
for x in ['明日映画を見に行く','明日映画見に行く','明日映画を見に行く予定','明日映画見に行く予定','明日映画を見に行った','昨日映画見に行った','明日買い物に行く','明日映画見に行ってくる']:
 print(x,'=>',srv.parse_event_write(x))
