"""Custom Hash Table Dictionary implementation using Separate Chaining."""


class HashDictionary:
    """Dictionary (Hash Map) implemented with separate chaining and dynamic resizing.

    Provides O(1) average-case lookup, insertion, and deletion for disaster areas,
    resource inventory records, and fast lookup indexes.
    """

    def __init__(self, initial_capacity=16):
        self._capacity = max(8, int(initial_capacity))
        self._buckets = [[] for _ in range(self._capacity)]
        self._size = 0

    def _bucket_index(self, key):
        return hash(key) % self._capacity

    def _rehash(self, new_capacity):
        old_items = self.items()
        self._capacity = new_capacity
        self._buckets = [[] for _ in range(self._capacity)]
        self._size = 0
        for key, value in old_items:
            self.put(key, value)

    def put(self, key, value):
        """Insert or update a key-value pair in O(1) average time."""
        if (self._size + 1) / self._capacity > 0.75:
            self._rehash(self._capacity * 2)

        index = self._bucket_index(key)
        bucket = self._buckets[index]
        for idx, (existing_key, _) in enumerate(bucket):
            if existing_key == key:
                bucket[idx] = (key, value)
                return
        bucket.append((key, value))
        self._size += 1

    def get(self, key, default=None):
        """Retrieve value by key in O(1) average time, or `default` if absent."""
        index = self._bucket_index(key)
        for existing_key, value in self._buckets[index]:
            if existing_key == key:
                return value
        return default

    def remove(self, key):
        """Remove key and return its value; raises KeyError if not found."""
        index = self._bucket_index(key)
        bucket = self._buckets[index]
        for idx, (existing_key, value) in enumerate(bucket):
            if existing_key == key:
                bucket.pop(idx)
                self._size -= 1
                return value
        raise KeyError(f"Key {key!r} not found in HashDictionary.")

    def contains(self, key):
        """Return True if `key` exists in the dictionary."""
        index = self._bucket_index(key)
        return any(existing_key == key for existing_key, _ in self._buckets[index])

    def keys(self):
        """Return a list of all stored keys."""
        return [key for bucket in self._buckets for key, _ in bucket]

    def values(self):
        """Return a list of all stored values."""
        return [value for bucket in self._buckets for _, value in bucket]

    def items(self):
        """Return a list of (key, value) tuples."""
        return [(key, value) for bucket in self._buckets for key, value in bucket]

    def clear(self):
        """Remove all entries while preserving bucket structure."""
        self._buckets = [[] for _ in range(self._capacity)]
        self._size = 0

    def to_dict(self):
        """Convert entries to a standard Python dict for JSON serialization."""
        return {key: value for key, value in self.items()}

    def stats(self):
        """Return internal hash table metrics for monitoring and education."""
        non_empty = sum(1 for bucket in self._buckets if bucket)
        collisions = sum(max(0, len(bucket) - 1) for bucket in self._buckets)
        return {
            "size": self._size,
            "capacity": self._capacity,
            "load_factor": round(self._size / self._capacity, 3),
            "non_empty_buckets": non_empty,
            "collisions": collisions,
        }

    def __len__(self):
        return self._size

    def __contains__(self, key):
        return self.contains(key)

    def __getitem__(self, key):
        index = self._bucket_index(key)
        for existing_key, value in self._buckets[index]:
            if existing_key == key:
                return value
        raise KeyError(key)

    def __setitem__(self, key, value):
        self.put(key, value)

    def __repr__(self):
        return f"HashDictionary(size={self._size}, capacity={self._capacity})"
