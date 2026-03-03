(APIServer pid=116) INFO 03-03 21:33:56 [loggers.py:259] Engine 000: Avg prompt throughput: 0.0 tokens/s, Avg generation throughput: 81.6 tokens/s, Running: 24 reqs, Waiting: 0 reqs, GPU KV cache usage: 36.7%, Prefix cache hit rate: 22.1%, MM cache hit rate: 22.3%
(APIServer pid=116) INFO 03-03 21:34:06 [loggers.py:259] Engine 000: Avg prompt throughput: 0.0 tokens/s, Avg generation throughput: 79.2 tokens/s, Running: 24 reqs, Waiting: 0 reqs, GPU KV cache usage: 37.0%, Prefix cache hit rate: 22.1%, MM cache hit rate: 22.3%
(APIServer pid=116) INFO 03-03 21:34:16 [loggers.py:259] Engine 000: Avg prompt throughput: 0.0 tokens/s, Avg generation throughput: 72.0 tokens/s, Running: 24 reqs, Waiting: 0 reqs, GPU KV cache usage: 37.4%, Prefix cache hit rate: 22.1%, MM cache hit rate: 22.3%
(APIServer pid=116) INFO 03-03 21:34:26 [loggers.py:259] Engine 000: Avg prompt throughput: 0.0 tokens/s, Avg generation throughput: 74.4 tokens/s, Running: 24 reqs, Waiting: 0 reqs, GPU KV cache usage: 37.7%, Prefix cache hit rate: 22.1%, MM cache hit rate: 22.3%
(APIServer pid=116) INFO 03-03 21:34:36 [loggers.py:259] Engine 000: Avg prompt throughput: 0.0 tokens/s, Avg generation throughput: 74.4 tokens/s, Running: 24 reqs, Waiting: 0 reqs, GPU KV cache usage: 38.0%, Prefix cache hit rate: 22.1%, MM cache hit rate: 22.3%

~/vllm/spark-vllm-docker/launch-cluster.sh --solo exec vllm serve QuantTrio/Qwen3-VL-32B-Instruct-AWQ \
  --quantization awq_marlin \
  --gpu-memory-utilization 0.85 \
  --max-model-len 7168 \
  --max-num-seqs 40 \
  --max-num-batched-tokens 98304 \
  --enable-prefix-caching \
  --enable-chunked-prefill \
  --trust-remote-code \
  --dtype bfloat16 \
  --attention-backend flashinfer \
  --uvicorn-log-level info

MAX_PARALLEL_REQUESTS = 24   

✅ Screenshot from 2026-03-01 12-00-21.png: processed in 342.02s
💾 41/146 (43.24 s/img)  ↓ Resizing 1343×1028 → 1024×783
❌ Worker failed: Request timed out.
❌ Worker failed: Request timed out.
❌ Worker failed: Request timed out.
❌ Worker failed: Request timed out.
❌ Worker failed: Request timed out.
✅ service-pnp-ppmsca-42100-42106r.png: processed in 316.33s


