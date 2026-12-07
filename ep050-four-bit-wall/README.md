# EP050: the 4-bit wall, measured token by token

Qwen3-4B (official Q8_0 + Q4_K_M from Qwen/Qwen3-4B-GGUF; Q3_K_M and Q2_K made with `llama-quantize --allow-requantize` from Q8_0),
llama.cpp `llama-perplexity --kl-divergence` vs the 8-bit reference, on a math text (GSM8K) and a coding-agent session (EP049 transcripts).
Results and caveats: [DATA.md](DATA.md). Raw tool output: `kld/*.log`. Texts: `kld/chat.txt`, `kld/agent.txt`.
Video: Tokenwright on YouTube (episode 50).
