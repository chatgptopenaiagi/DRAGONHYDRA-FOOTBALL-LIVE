# Local Qwen

Set a loopback OpenAI-compatible base URL in System, for example http://127.0.0.1:11434/v1 for Ollama or a local llama-server /v1 endpoint. Choose exact model IDs if the names lack a 4b or 30b designator. Opening a page queries model availability and performs no model load.

For private on-demand GGUF inference, set DHFL_LLAMA_SERVER and DHFL_QWEN_4B or DHFL_QWEN_30B to the installed executable and weights. The same keys can be saved in local-models.json under DHFL_HOME. Quick and deep requests use separate model routes. The app starts its own loopback CPU process on an ephemeral port, sends the requested analysis and closes that process. Already running inference servers remain under their owner’s control. No package includes model weights.

Health reports endpoint discovery, active model identities, latency, on-demand availability and last successful analysis. Resource counters that cannot be attributed to an inference process are unknown.

