# 0013 · Local MiniLM comparison

Phase 5.2 uses the Apache-2.0 sentence-transformers/all-MiniLM-L6-v2 model, revision 1110a243fdf4706b3f48f1d95db1a4f5529b4d41. Use the quantized AVX2 ONNX export and matching tokenizer. An explicit installer verifies file digests. The API verifies them before loading and runs on CPU without dynamic model downloads. Git excludes artifacts.

Reuse the authorized lexical corpus. Exact cosine over request-local vectors avoids persisted private embeddings, stale indexes and an extra database extension at this scale. Keep up to 20 candidates per channel for reciprocal rank fusion with k=60. Threshold 0.45 is provisional. Avoid changing qualification scores. The benchmark shows a recall improvement for hybrid with a loss in unsupported-query abstention. Keep keywords as default.

Bound the model path to 128 windows, 256 tokens per input, batches of eight, two intra-op threads, one inference request per process and a six-second soft budget checked between batches. A native call already in progress can run longer. Fallback searches the entire authorized baseline when capacity, validation or availability prevents model use. Larger catalogs require separate indexing, retention and latency work.
