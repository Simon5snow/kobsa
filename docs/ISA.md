# Ockham instruction set (v0.3)

A program is a set of up to 256 **states**. A **token** is one hypothesis about the bus, sitting in one state. There are 6 tokens, shared by 4 independent **groups** (one protocol per group).

## The four rules
1. **Wrong timing kills.** A token whose state sees an edge outside its window is removed, unless the state sets `ign`.
2. **Act on agreement.** A group may request an edge, pop its TX FIFO or push its RX FIFO only when one non-watcher token is left, when all of them ask for the same action in the same cycle, or when a token fires with `win` (the program then takes responsibility for the choice). A refused action is dropped and raises `undecided`.
3. **Nothing is missed silently.** If the program memory delays a state past an edge it was waiting for, or past its deadline, `late` is raised for that group. No free token raises `overflow`. A group that loses its last hypothesis raises `lost`; an empty enabled group restarts at its entry state.

4. **The timing table has the last word.** An edge leaves only when no loaded law forbids it. Until then it stays pending, and the group's next edge waits behind it. Every requested edge is pending for at least one cycle: it reaches the pin two clock edges after the decision, and a group drives at most every other cycle. An `ev` state that drives in the cycle right after another edge of its group cannot wait, and raises `late`.

## Laws
16 rows of 35 bits. A law reads: after edge A, edge B is forbidden for `min` cycles.

| field | bits | meaning |
|---|---|---|
| tp, te | 4+2 | edge A: pin, rise / fall / any |
| bp, be | 4+2 | edge B |
| min | 12 | cycles, 1 to 4095 (68 us at 60 MHz) |
| cp, ct, cb | 4+2+2 | condition pin, level needed when A happens, level needed when B is asked for (0 none, 1 low, 2 high) |
| own, obs | 1+1 | count A when the chip makes it, when it is seen on the wire, or both |
| judge | 1 | report B in `law_viol` when somebody else breaks the law |

`law_hit` shows which laws held an edge back. Laws give minimum times only. A maximum time is still a token's window.
Observed edges are seen two cycles late, so a law that counts them is at least as long as asked, never shorter.

## Relay
Copies up to 4 input wires to 4 output pins, one edge at a time, in order, through the laws. Wires that change in the same cycle leave lowest channel first: put data before clock. 16 entries; `rl_over` means the source is faster on average than its table allows. One direction only.

## Token registers
`pc` 8, `t` 14 (cycles since entering the state, first cycle = 1, saturates), `sr` 16, `cnt` 5, group 2, watcher 1.

## State word (77 bits, LSB first)
| field | bits | meaning |
|---|---|---|
| ev, pa | 2+4 | edge waited for on pin `pa`: none, rise, fall, any |
| q, pb | 2+5 | qualifier: none, low, high, on `pb` (0-15 pins, 16 sr[15], 17 sr[0], 18 TX ready, 19 one, 20 zero) |
| tmin, tmax, e | 8+8+2 | window, in units of 4^e cycles. tmax=255: no limit. tmin>tmax: any edge is fatal until tmax |
| ign | 1 | ignore edges that do not match; for timed states, wait for the qualifier instead of dying; pull without blocking |
| mode, ne, nt | 2+8+8 | next state, see below |
| smp, dir | 1+1 | shift `pb` into sr. dir 0 = MSB first, 1 = LSB first |
| pull, emit | 1+1 | load sr from TX FIFO; push a byte to RX FIFO |
| win | 1 | kill every other token of the group |
| ld, n | 1+5 | load cnt |
| da/oa, db/ob | 4+3 each | two pin actions: nop, low, high, release, data, open-drain data, toggle |
| wat | 1 | in FORK, the new token is a watcher |
| sy | 1 | wait until the group's pending edges have left |

## Firing
- `ev`=none: fires when t >= tmax.
- `ev` set: fires on a matching edge inside the window. At tmax without an edge: EVT goes to `nt` with no action; a tmin>tmax state fires; any other mode dies.
- EVT -> ne. FORK -> ne, plus a new token at nt. LOOP -> ne and cnt-1 while cnt != 0, else nt. BR -> nt if `pb` is high, else ne.

## Timing
Pins pass two synchronisers. Entering a state that is current, prefetched, or just left costs nothing. Otherwise the memory needs 2 cycles when idle, more under contention; `t` keeps counting, so deadlines do not drift.

## Not implemented yet
CRC, bit stuffing, hardware NRZI/Manchester, host loading port, FIFOs, Tiny Tapeout top level.
