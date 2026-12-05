@echo off
rem cpu-llm inference server launcher (run once per boot, or after changing checkpoints)
cd /d %~dp0
set CHECKPOINT=checkpoints/cpu_delta_japanese_wiki_iter14.pt
set CPU_THREADS=8
start "cpu-llm server" /min C:\Users\kyosg\anaconda3\envs\llava\python.exe memory_server.py
echo cpu-llm server starting on http://127.0.0.1:8000 - chat UI: http://localhost/cpu-llm/chat.html
