"""FIFO Queue data structure implemented from scratch using a singly linked list."""


class _QueueNode:
    """Internal node representing one element in the linked queue."""

    def __init__(self, value):
        self.value = value
        self.next = None


class Queue:
    """First-In, First-Out (FIFO) Queue for incoming emergency request intake and BFS.

    All core operations (`enqueue`, `dequeue`, `peek`, `is_empty`, `size`) run in O(1) time.
    """

    def __init__(self):
        self._head = None
        self._tail = None
        self._size = 0

    def enqueue(self, item):
        """Add an item to the back of the queue in O(1) time."""
        node = _QueueNode(item)
        if self._tail is None:
            self._head = node
            self._tail = node
        else:
            self._tail.next = node
            self._tail = node
        self._size += 1

    def dequeue(self):
        """Remove and return the front item of the queue in O(1) time."""
        if self.is_empty():
            raise IndexError("Cannot dequeue from an empty Queue.")
        value = self._head.value
        self._head = self._head.next
        if self._head is None:
            self._tail = None
        self._size -= 1
        return value

    def peek(self):
        """Return the front item without removing it, or None if empty."""
        if self.is_empty():
            return None
        return self._head.value

    def is_empty(self):
        """Return True if the queue has no elements."""
        return self._size == 0

    def size(self):
        """Return the number of elements in the queue."""
        return self._size

    def clear(self):
        """Remove all elements from the queue."""
        self._head = None
        self._tail = None
        self._size = 0

    def to_list(self):
        """Return all queued items from front to back as a Python list."""
        items = []
        current = self._head
        while current is not None:
            items.append(current.value)
            current = current.next
        return items

    def __len__(self):
        return self._size

    def __iter__(self):
        current = self._head
        while current is not None:
            yield current.value
            current = current.next

    def __repr__(self):
        return f"Queue(size={self._size}, items={self.to_list()})"
