src = open('memory_server.py').read()
old = '''            else:
                text, prompt_tokens, completion_tokens, finish_reason = generate(prompt, max_tokens, temperature, memory_text, return_finish_reason=True)'''
assert src.count(old) == 1
new = '''            else:
                # neural fallback audit (issue #12): memory-domain queries should resolve through
                # deterministic machinery; counting generation fallbacks makes saturation
                # regressions measurable instead of anecdotal
                global NEURAL_FALLBACK_COUNT
                NEURAL_FALLBACK_COUNT += 1
                text, prompt_tokens, completion_tokens, finish_reason = generate(prompt, max_tokens, temperature, memory_text, return_finish_reason=True)'''
src = src.replace(old, new)
# module-level counter definition near other globals — put before the Handler or at top after imports
anchor = "checkpoint = torch.load(CHECKPOINT_PATH, map_location=\"cpu\", weights_only=False)"
assert src.count(anchor) == 1
src = src.replace(anchor, "NEURAL_FALLBACK_COUNT = 0\n\n" + anchor)
open('memory_server.py','w').write(src)
print('applied1565')
