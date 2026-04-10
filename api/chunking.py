import time
from collections import defaultdict, deque
from typing import Dict, Any

class ChunkingDetector:
    def __init__(self):
        # Maps destination -> deque of (timestamp, size)
        self.history = defaultdict(deque)
        self.WINDOW_SECONDS = 60
        self.MIN_PACKETS = 5
        self.SIZE_TOLERANCE_BYTES = 100

    def analyze_packet(self, destination: str, size: int) -> Dict[str, Any]:
        now = time.time()
        q = self.history[destination]
        q.append((now, size))
        
        # Prune old packets outside the 60 sec window
        while q and now - q[0][0] > self.WINDOW_SECONDS:
            q.popleft()
            
        if len(q) < self.MIN_PACKETS:
            return {"is_attack": False, "reason": "Not enough packets in window"}
            
        # Check size uniformity
        sizes = [pkt[1] for pkt in q]
        
        # Uniformity defined as diff max and min being within 2x tolerance (so +/- tolerance)
        max_size = max(sizes)
        min_size = min(sizes)
        
        if max_size - min_size <= (self.SIZE_TOLERANCE_BYTES * 2):
            return {
                "is_attack": True, 
                "reason": f"Chunking attack detected: {len(q)} uniform packets of size ~{int(sum(sizes)/len(sizes))}B to {destination} in under 60s."
            }
            
        return {"is_attack": False, "reason": "Packet sizes are not uniform"}
