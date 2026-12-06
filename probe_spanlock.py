import os, sys
from pathlib import Path
import torch
sys.path.insert(0, str(Path(__file__).parent))
import arch_compare as ac
import test_memory_scaling as ms
import tokutil
from ingest_wiki_facts import parse_topics

c = torch.load('checkpoints/japanese_greedy640_mem64_v7_seed1337.pt', map_location='cpu', weights_only=False)
ms.QUERY_UPDATE = c.get('query_update', True)
meta = c['meta']; stoi, itos = meta['stoi'], meta['itos']
m = ac.TinyConvGqaNextMemory(
    meta['vocab_size'], memory_dim=c.get('memory_dim', 32),
    alpha_scale=c.get('alpha_scale', 0.001), theta_scale=c.get('theta_scale', 0.2),
    adaptive=c.get('adaptive', True), token_key=c.get('token_key', False),
    memory_after_attention=c.get('memory_after_attention', False),
    ngram_key=c.get('ngram_key', False), trigram_key=c.get('trigram_key', False),
    token_value=c.get('token_value', False), sparse_key=c.get('sparse_key', False),
    random_key_dim=c.get('random_key_dim', 0), multiscale_key=c.get('multiscale_key', False),
    sparse_order=c.get('sparse_order', 2), hybrid_key=c.get('hybrid_key', False),
    repeat_key=c.get('repeat_key', False), copy_dim=c.get('copy_dim'),
    context_key=c.get('context_key', False), length_key=c.get('length_key', False),
    token_lengths=[len(itos[i]) for i in range(meta['vocab_size'])],
    copy_cache=c.get('copy_cache', False), cache_gate=c.get('cache_gate', False),
    hidden_key=c.get('hidden_key', False), hidden_key_dim=c.get('hidden_key_dim'),
    split_key_score=c.get('split_key_score', False), memory_kind=c.get('memory_kind', 'fast'),
)
m.load_state_dict(c['model_state'])
for b in m.blocks:
    if hasattr(b, 'copy_chain_boost'):
        b.copy_chain_boost = 2.0
        b.copy_direct_boost = 16.0
        b.copy_direct_threshold = 0.5
        b.copy_direct_hidden_min = 0.18
m.eval()
state = None
for topic, aspects in parse_topics(int(os.environ.get('WIKI_TOPICS', '20'))).items():
    state = ms.update(m, 'ユーザー: 好きな' + topic + 'は？\n応答: ' + 'と'.join(aspects) + 'です。◆\n', stoi, state)
block = m.blocks[4]
ids = ms.encode('ユーザー: ' + os.environ.get('QUERY', 'ソクラテスについて教えて') + '\n応答: ', stoi)
bias, match = ac.prompt_span_episode_bias(state, ids, stoi.get('◆'), 4.0, stoi.get('は？\n応答: '), return_match=True)
print('match', match)
block.copy_episode_bias = bias
block.copy_direct_byte_token_ids = ac.byte_token_ids(itos)
block.chain_prev_batched = match['answer_start']
if os.environ.get('SKIP_PROBE') != '1':
    out = []
    for step in range(8):
        x = torch.tensor([ids[-ac.BLOCK_SIZE:]], dtype=torch.long)
        logits = m(x, memory_state=state, update_memory=False)
        nxt = int(torch.argmax(logits[0, -1]))
        direct = getattr(block, 'copy_direct_last', None)
        print(step, nxt, itos[nxt], 'chain', block.chain_prev_batched, 'direct', direct, 'direct_tok', itos[direct[0]] if direct else None, 'top', round(float(logits[0,-1,nxt]),2), 'target', round(float(logits[0,-1,direct[0]]),2) if direct else None)
        out.append(nxt); ids.append(nxt)
    print('out', repr(tokutil.decode(out, itos)))
print('ms_generate', repr(ms.generate(m, stoi, itos, os.environ.get('QUERY', 'ソクラテスについて教えて'), state, max_tokens=120)))
