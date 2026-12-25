import cProfile
import hashlib
import json
import platform
import pstats
import statistics
import sys
import time
import tracemalloc

from haystack import Document
from haystack.components.preprocessors import DocumentSplitter


def chunks(text):
    return [text[i:i + 1000] for i in range(0, len(text), 1000)]


results = {"python": platform.python_version(), "platform": platform.platform(), "cases": []}
for size in (1_000_000, 4_000_000, 8_000_000):
    text = ("A paragraph about document indexing.\n" * 100 + "\f")
    doc = Document(content=(text * (size // len(text) + 1))[:size])
    splitter = DocumentSplitter(split_by="function", splitting_function=chunks)
    splitter.run([doc])
    timings = []
    for _ in range(5):
        start = time.perf_counter()
        output = splitter.run([doc])["documents"]
        timings.append(time.perf_counter() - start)
    digest = hashlib.sha256(json.dumps([d.to_dict() for d in output], sort_keys=True).encode()).hexdigest()
    tracemalloc.start()
    splitter.run([doc])
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    results["cases"].append({"characters": size, "chunks": len(output), "median_seconds": statistics.median(timings), "peak_bytes": peak, "digest": digest})
    if size == 4_000_000:
        profile = cProfile.Profile()
        profile.runcall(splitter.run, [doc])
        pstats.Stats(profile).sort_stats("tottime").print_stats(8)
with open(sys.argv[1], "w") as handle:
    json.dump(results, handle, indent=2)
print(json.dumps(results, indent=2))
