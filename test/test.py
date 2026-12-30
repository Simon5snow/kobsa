# SPDX-FileCopyrightText: © 2026 Simon Perrin
# SPDX-License-Identifier: Apache-2.0
"""La puce entière, par ses broches : chargement série, puis UART émis et relu, une loi, le relais."""
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../model"))
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge
from isa import *
from programs import uart_tx, uart_rx

B = 16


class Chip:
    def __init__(s, dut):
        s.d = dut; s.ui = 0b100; s.log = []

    async def run(s):
        """Fil externe : la sortie UART (uio 0) revient sur l'entrée 8 (ui_in[4])."""
        while True:
            await FallingEdge(s.d.clk)
            o = int(s.d.uio_out.value) if s.d.uio_out.value.is_resolvable else 1
            s.log.append(o)
            s.d.ui_in.value = s.ui & ~16 | ((o & 1) << 4)

    async def set(s, m, v, n=4):
        s.ui = s.ui & ~m | (m if v else 0)
        await ClockCycles(s.d.clk, n)

    async def cmd(s, c, a=0, x=0):
        """Envoie une commande ; renvoie l'état capturé au début de l'échange."""
        w = c << 85 | a << 77 | x; r = 0
        await s.set(4, 0, 6)
        for i in range(88, -1, -1):
            r = r << 1 | (str(s.d.uo_out.value[4]) == "1")          # un octet jamais reçu est indéfini
            await s.set(2, w >> i & 1, 1); await s.set(1, 1); await s.set(1, 0)
        await s.set(4, 1, 8)
        return r

    async def load(s, g, prog, base, own):
        for i, x in enumerate(prog.link(base)): await s.cmd(1, base + i, encode(x))
        await s.cmd(2, g, 1 << 24 | own << 8 | base)


@cocotb.test()
async def test_chip(dut):
    cocotb.start_soon(Clock(dut.clk, 40, unit="ns").start())
    c = Chip(dut); dut.ena.value = 1; dut.ui_in.value = 4; dut.uio_in.value = 0; dut.rst_n.value = 0
    await ClockCycles(dut.clk, 10)
    dut.rst_n.value = 1
    cocotb.start_soon(c.run()); await ClockCycles(dut.clk, 10)
    await c.cmd(3, 0, 0x000F << 16 | 0x0001)                      # broches 0-3 en sortie, UART au repos
    for i in range(16): await c.cmd(4, i, 0)
    await c.cmd(4, 0, 1 << 35 | enc_law(law((2, FALL), (2, RISE), 40, obs=0)))
    await c.cmd(5, 0, 1 << 36 | 3 << 16 | 9)                      # relais : entrée 9 -> sortie 3
    await c.load(0, uart_tx(0, B), 0, 1)
    await c.load(1, uart_rx(8, B), 16, 0)
    p = Prog(); p("a", t=5, drv=[(2, TOGGLE)], to="a")
    await c.load(2, p, 32, 4)
    assert int(dut.uio_oe.value) == 0x0F

    for byte in (0x55, 0xC3, 0x00):
        await c.cmd(6, 0, byte); await ClockCycles(dut.clk, 12 * B)
        r = await c.cmd(0); rxf, got = r >> 85, r >> 61 & 255
        dut._log.info(f"envoyé {byte:02x}, relu {got:02x}")
        assert rxf & 2 and got == byte
        assert r >> 41 & 0xFFF == 0 and r >> 57 & 1 == 0          # ni lost/undecided/late, ni débordement
        await c.cmd(7, 0, 15)

    b = [o >> 2 & 1 for o in c.log[-3000:]]; e = [i for i in range(1, len(b)) if b[i] != b[i - 1]]
    low = [j - i for i, j in zip(e, e[1:]) if b[i] == 0]; high = [j - i for i, j in zip(e, e[1:]) if b[i] == 1]
    dut._log.info(f"loi : bas {min(low)} à {max(low)} cycles, haut {min(high)} à {max(high)}")
    assert min(low) == 40 and max(high) < 40                      # la loi retient la remontée, et elle seule

    for v in (1, 0, 1, 0):
        await c.set(32, v, 12); assert int(dut.uio_out.value) >> 3 & 1 == v
