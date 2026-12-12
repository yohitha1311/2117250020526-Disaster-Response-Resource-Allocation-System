"""Priority Queue implemented from scratch using a Binary Max-Heap."""


class _HeapEntry:
    """Wrapper holding priority score, FIFO tie-breaker sequence, and payload item."""

    def __init__(self, priority, sequence, item):
        self.priority = float(priority)
        self.sequence = int(sequence)
        self.item = item

    def has_higher_priority_than(self, other):
        """Higher numeric priority wins; earlier sequence breaks exact ties (FIFO)."""
        if self.priority != other.priority:
            return self.priority > other.priority
        return self.sequence < other.sequence


class MaxHeapPriorityQueue:
    """Binary Max-Heap Priority Queue for emergency request triage and dispatch.

    - `push`: O(log n)
    - `pop`:  O(log n)
    - `peek`: O(1)
    """

    def __init__(self):
        self._heap = []
        self._sequence = 0

    def push(self, item, priority):
        """Insert an item with the given numeric priority score."""
        entry = _HeapEntry(priority=priority, sequence=self._sequence, item=item)
        self._sequence += 1
        self._heap.append(entry)
        self._sift_up(len(self._heap) - 1)

    def pop(self):
        """Remove and return the highest-priority item (raises IndexError if empty)."""
        if self.is_empty():
            raise IndexError("Cannot pop from an empty Priority Queue.")
        top_entry = self._heap[0]
        last_entry = self._heap.pop()
        if self._heap:
            self._heap[0] = last_entry
            self._sift_down(0)
        return top_entry.item

    def peek(self):
        """Return the highest-priority item without removing it, or None if empty."""
        if self.is_empty():
            return None
        return self._heap[0].item

    def peek_with_priority(self):
        """Return (item, priority) of the top element, or None if empty."""
        if self.is_empty():
            return None
        top = self._heap[0]
        return top.item, top.priority

    def is_empty(self):
        """Return True when the heap has no items."""
        return len(self._heap) == 0

    def size(self):
        """Return the number of elements currently in the heap."""
        return len(self._heap)

    def clear(self):
        """Remove all elements and reset the sequence counter."""
        self._heap = []
        self._sequence = 0

    def to_sorted_list(self):
        """Return all items in descending priority order without mutating the heap."""
        sorted_entries = sorted(
            self._heap,
            key=lambda e: (-e.priority, e.sequence),
        )
        return [
            {"priority": entry.priority, "sequence": entry.sequence, "item": entry.item}
            for entry in sorted_entries
        ]

    def to_heap_array(self):
        """Return internal binary heap array order for inspection/visualization."""
        return [
            {"index": idx, "priority": entry.priority, "item": entry.item}
            for idx, entry in enumerate(self._heap)
        ]

    def _sift_up(self, index):
        """Restore max-heap property moving upward from `index`."""
        while index > 0:
            parent_index = (index - 1) // 2
            if self._heap[index].has_higher_priority_than(self._heap[parent_index]):
                self._heap[index], self._heap[parent_index] = (
                    self._heap[parent_index],
                    self._heap[index],
                )
                index = parent_index
            else:
                break

    def _sift_down(self, index):
        """Restore max-heap property moving downward from `index`."""
        length = len(self._heap)
        while True:
            largest = index
            left = 2 * index + 1
            right = 2 * index + 2

            if left < length and self._heap[left].has_higher_priority_than(self._heap[largest]):
                largest = left
            if right < length and self._heap[right].has_higher_priority_than(self._heap[largest]):
                largest = right

            if largest != index:
                self._heap[index], self._heap[largest] = self._heap[largest], self._heap[index]
                index = largest
            else:
                break

    def __len__(self):
        return len(self._heap)

    def __repr__(self):
        return f"MaxHeapPriorityQueue(size={len(self._heap)})"
