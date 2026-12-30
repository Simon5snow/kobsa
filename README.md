# Ockham
Protocol emulator you program with the datasheet's timing table. Programs say what they want; the loaded table decides when an edge may leave.

- `docs/ISA.md`: instruction set, laws, relay. `src/`: `ockham_core.v` (engine), `laws.v` (last gate before the pins).
- `model/`: cycle-exact reference model, assembler, protocol programs. `formal/laws.py`: the proof.
- `CLAUDE.md`: state and next steps. `docs/AI_LOG.md`: how AI was used.
- Needs Python 3, pytest, Icarus Verilog and yowasp-yosys.

    python3 -m pytest -q -s verif             # protocols and laws on the model, against external devices (minutes)
    python3 verif/lockstep.py 300              # RTL vs model: random programs, laws and relays
    python3 verif/replay.py                    # real protocols replayed on the RTL
    python3 verif/mutants.py                   # injected bugs must be caught
    python3 verif/invariant.py                 # undecided groups never act
    N=4 python3 formal/laws.py                # no forbidden edge ever leaves

## Status, 29 December 2026
- Proof done with 4 laws. With 16 it did not finish in 5 minutes.
- 35 of 38 injected bugs caught by `mutants.py`. Survivors: `one & ~left & ~haw` changes nothing; `r1=r0` is rejected by the proof; `rl_over` still needs a test there.
- Area after synthesis, IHP typical corner, no layout: 0.398 mm2 of cells (35.6k) plus about 0.138 mm2 of SRAM.
- Logic delay 16.0 ns before wires: 60 MHz will not close as it is.
- Missing: host port, FIFOs, CRC, bit stuffing, Tiny Tapeout top level, layout, FPGA.
