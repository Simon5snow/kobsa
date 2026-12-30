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
- 43 of 48 injected bugs caught by `mutants.py` (30 programs each). Survivors: `one & ~left & ~haw` changes nothing; `r1=r0` is rejected by the proof; the two `hfa[k]` ones need more programs (120) or programs full of forks; the `rl_over` one edits the reset line, so it injects nothing and must be rewritten.
- Speed and area after synthesis, 30 December 2026. IHP typical corner, no wires, no layout, yosys 0.72. Clock-to-Q, setup and 3.3 ns of SRAM access are counted.

| | before | after |
|---|---|---|
| plain `abc -liberty` | 18.0 ns, 0.379 mm2 | 11.8 ns, 0.387 mm2 |
| abc with buffers, sizing and the PDK's excluded cells | 12.2 ns, 0.389 mm2 | 8.4 ns, 0.396 mm2 |

- The earlier figures (16.0 ns, 0.398 mm2, 35.6k cells) could not be reproduced. The recipe moves the result more than most RTL changes: always compare with the same one. abc noise is about 7%: deleting an unused register moved 11.0 ns to 11.8 ns.
- Cost: one cycle from decision to pin. SPI at 60 MHz, target and time-programmed controller, drops from 10 to 7.5 MHz.
- SRAM macros add about 0.138 mm2.
- Missing: host port, FIFOs, CRC, bit stuffing, Tiny Tapeout top level, layout, FPGA.
