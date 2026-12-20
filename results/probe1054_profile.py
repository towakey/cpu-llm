exec(open('results/bench1050_target.py').read().split("post('こんにちは')")[0])
post('こんにちは')
srv.experience_index.clear();srv.knowledge_index.clear();post('昨日長編映画を2時間見た');srv.memory_state=None
import cProfile,pstats,io
pr=cProfile.Profile();pr.enable();post('いや、見た');pr.disable()
s=io.StringIO();pstats.Stats(pr,stream=s).sort_stats('cumulative').print_stats(18);print(s.getvalue())
server.shutdown()
