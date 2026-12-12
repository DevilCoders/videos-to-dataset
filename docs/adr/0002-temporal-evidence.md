# ADR 0002 • Timed OCR evidence

Accepted for 0.2. Preserve each visible observation with its timestamp, screen bounds, word boxes and a provisional track. A single frame can contain independent decisions. Dividing by observed whitespace requires no new model, stays offline and supports later replacement by a layout detector. A geometry match cannot establish that two windows represent the same file or session. Never concatenate their text automatically.

Retain crops in the existing preview table. Timeline seeking queries stored observations and never opens a potentially changed source file. Carry only the previous observed visual state, with its original timestamp, while speech and captions follow their explicit bounds. Track filters are source-local. When OCR detects sensitive full-frame text, do not partition it into fragments. Review and export gates are unchanged.

The sample cap and grayscale probe trade recall for predictable OCR cost. Compare against held-out moving panels and low-resolution footage before treating these heuristics as reliable. The generated benchmark is a regression fixture.
