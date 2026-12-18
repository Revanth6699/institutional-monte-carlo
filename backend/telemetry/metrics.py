from collections import defaultdict


class Metrics:
    def __init__(self):
        self.counts = defaultdict(int)
        self.latencies = defaultdict(list)

    def record(self, name, seconds):
        self.counts[name] += 1
        self.latencies[name].append(float(seconds))

    def snapshot(self):
        return {
            k: {"count": self.counts[k], "mean_seconds": sum(v) / len(v), "max_seconds": max(v)}
            for k, v in self.latencies.items()
            if v
        }


metrics = Metrics()
