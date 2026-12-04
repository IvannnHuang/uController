"""Deterministic opponent RNG for cross-language comparisons; parent: Pico plan."""

class Random:
    """Instance-local reproducible generator, independent of platform random APIs."""
    def __init__(self, seed=None):
        self.state = (1 if seed is None else seed) & 0xffffffff or 1

    def random(self):
        value = self.state
        value ^= (value << 13) & 0xffffffff
        value ^= value >> 17
        value ^= (value << 5) & 0xffffffff
        self.state = value & 0xffffffff
        return self.state / 4294967296.0

    def uniform(self, low, high):
        return low + (high - low) * self.random()

    def choice(self, values):
        return values[int(self.random() * len(values))]
