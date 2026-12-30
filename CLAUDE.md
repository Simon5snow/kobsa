# Ockham: hand-off for Claude Code

Entry for the Jane Street protocol emulator ASIC competition. Deadline: 18 January 2027, 11:59pm AoE.
Rules: https://blog.janestreet.com/protocol-emulator-asic-competition/ . Tiny Tapeout, IHP CMOS5L, 8x4 tiles, about 1.0 mm2 nominal.

## The pitch, and what it must not claim
The program says what, the datasheet's timing table says when. Flexibility (protocols nobody planned for) is the judges' main criterion, then originality.
The SPI timing repair is a bonus; the relay is the first block to remove if area is short.
- Proved with 4 laws (`formal/laws.py`). Not yet proved with 16: do not write "proved" for the whole chip until it is.
- Timed automata, racing hypotheses and staying silent when unsure all exist elsewhere (SPEX, Moirai, Wirepun). Do not claim them as new.
- Nearest ideas to the laws: TSE and RelWire check minimum times at compile time. What only hardware does: count from the edge really seen on the wire, and repair another chip's timing.

## Working with Simon
- Answer in French. Be direct and challenge his assumptions. Show him what goes in the final chip, not the attempts.
- Simon writes the write-up himself. Do not write it. Keep facts for it in `docs/AI_LOG.md`: the rules ask how AI was used.
- Never write outbound emails or messages for him.
- He has taken a Tiny Tapeout design to GDS (Simon5snow/ttgf-uart-tx) with a latch memory. Reuse that experience.

## Repository layout
Based on the official template, https://github.com/TinyTapeout/ttihp-verilog-template (main, commit 3b87b05, targets CMOS5L). Keep its structure: the actions depend on it.
- `info.yaml`, `src/`, `test/` (cocotb, run by the actions on RTL and on gates), `docs/info.md`, `.github/workflows/`: Tiny Tapeout.
- `model/`, `verif/`, `formal/`: ours. `verif/` checks the engine against the model; `test/` must check the whole chip through its pins.
- `src/project.v` is still the template's adder, a placeholder to see the actions pass. `ockham_core.v` and `laws.v` are in `src/` but not yet listed in `info.yaml` or `test/Makefile`: add them with the real top level.
- In `ockham_core.v`, `prog_ram` is a behavioural model: for the GDS it becomes a wrapper around IHP SRAM macros. Copy the power step, `pdn_cfg.tcl` and `src/config.json` macro settings from ttihp-cmos5l-sram-example.
- `docs/info.md` must be filled in before submission.

## State
Read `README.md` (status, commands) and `docs/ISA.md`. RTL matches the model on random programs and on replayed protocols.
The model is the reference. Change the model first, then the RTL, then run `lockstep.py`, `replay.py`, `mutants.py` and the proof.

## Next, in this order
1. **Speed.** Done before layout: 11.8 ns with plain abc, 8.4 ns with buffers and sizing (typical corner, no wires, see `README.md`). The target is 60 MHz, 40 MHz is acceptable. Only the layout can confirm it. Requests now wait one cycle in `pv` before the laws judge them; removing that cycle brings back 16.0 ns.
2. **First layout early**, with SRAM macros (256x64 and 256x16) and a minimal top level, before adding features.
   Follow https://github.com/TinyTapeout/ttihp-cmos5l-sram-example for macro power.
3. **Area.** 0.398 mm2 of cells, 35.6k cells. In order:
   - Latches (`sg13cmos5l_dlhq_1`, 31 um2) for static configuration only: law table, `own`, `entry`, relay pin maps, about 690 bits. 64 bits with write enable measure 1974 um2 as latches and 4296 um2 as flip-flops, so expect about 0.025 mm2. Write enables must be glitch-free and data stable around them.
   - Not for `rec` and `pf` as they are: they swap in one cycle, which races through latches.
   - 4 tokens instead of 6 if the layout does not close.
4. Host port (SPI), FIFOs, Tiny Tapeout top level, gate-level simulation.
5. A programmable bit unit: CRC, bit stuffing, NRZI, Manchester. Longer times per state than 0.27 ms.
6. Third-party bus models (cocotbext-uart, -spi, -i2c, sigrok decoders): the present device models were written by the same AI as the engine. No FPGA is available, so gate-level simulation matters.
7. Freeze, then ten protocols drawn at random from a list Simon writes before the bit unit is designed.

Go / no-go: if the first layout does not pass by 10 January, drop to 4 tokens and 40 MHz and stop adding features.

## Flow notes
- `RUN_POST_GRT_DESIGN_REPAIR` and `RUN_POST_GRT_RESIZER_TIMING` run after GLOBAL routing. LibreLane 3.1.1's Classic flow has no resizing step after detailed routing.
- Hold fixing, typical corner, light load: buf_1 gives 0.15 ns for 7.3 um2 (49 um2 per ns), dlygate4sd1 0.22 ns for 14.5 (67), dlygate4sd2 0.27 ns for 14.5 (53), dlygate4sd3 0.46 ns for 16.3 (35). Try `EXTRA_EXCLUDED_CELLS` with sd1 and sd2 and keep sd3, then compare routed area.
- `SYNTH_LATCH_MAP` is how ttgf-uart-tx maps latches.

## Known gaps
Repair works in one direction only. Edges that arrive in the same cycle leave data first. `rl_over` is not covered by `mutants.py`.
