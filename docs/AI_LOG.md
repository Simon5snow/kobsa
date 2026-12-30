# How AI was used: raw facts
- 29 Dec 2026, Claude Opus 5.6 (claude.ai): surveyed about 260 public entries; designed the engine, instruction set, laws and relay; wrote the model, RTL, tests and proof.
- Four AI agents explored other ideas in parallel. The laws came from one of them.
- Simon chose the competition, asked for ideas from outside it, and approved the move to laws. He writes the write-up.
- Mistakes caught: a novelty claim withdrawn after finding SPEX and Moirai; program memory in flip-flops filled the chip and moved to SRAM; the relay always copied 4 wires, found by replaying real protocols on the RTL.
- 30 Dec 2026, Claude Opus 5.6 (Claude Code): shortened the critical path in two steps, a one-cycle wait before the laws and swapping state banks by pointer. Found that the 16.0 ns reference could not be reproduced, and that plain abc and buffered abc differ by a third on the same RTL. Wrote a small timing analyser to cross-check abc (not in the repository).
- The added cycle broke two checks: `invariant.py` compared decision and pin in the same cycle, and the I2C hold law (2 cycles) became automatically true. The AI changed both checks; the law is now tested at 3 cycles.
- 30 Dec 2026, Claude Opus 5.6 (Claude Code): wrote the minimal top level, the SRAM wrapper and the chip-level test, and ran the first layouts. Compared the program memory in latches and in SRAM: 0.110 mm2 for 32 words of latches, 0.215 for 64, against 0.121 for the 256-word macros. SRAM kept so far.
- Simon proposed forbidding delay cells, from his ttgf-uart-tx configuration. Measured: 0.544 mm2 instead of 0.516, because buffers replace them. The hold margin was the useful setting; he chose 0, which left 12 violations at the fast corner after routing, so it went to 0.05.
- Mistakes made by the AI and caught by measurement: it blamed timing repair for looking at one corner only (it already used three); the cause was the kit's wire load, half of the extracted one.
