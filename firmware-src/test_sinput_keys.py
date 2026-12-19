#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Run stock's button chords in the Thumb-1 interpreter of test_longrumble.py, on the image the app builds, and check that
star and square are only paddles with SInput (sinputkeys.s) and keep their stock functions without it.

    PYTHONPATH=. python3 firmware-src/test_sinput_keys.py ultimate-2c-controller-v1.09.dat

The scan task (0xd234) runs as built, every 40 ms of the modelled timer, with the matrix scan (0xc7a4) left out: each pass
reads the raw button word as set here and hands it to the turbo chord (star, 0xcca0) and the paddle-mapping chord
(square, 0xccc4). The turbo table (0x843874, 13 bytes a button) shows what the turbo chord set; stock's per-mode save of
a mapping (0xd880) is modelled and only counted.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from test_longrumble import Controller, check, FAILS   # noqa: E402
from u2c_customfw.firmware import image, recipes       # noqa: E402

SCAN_TASK, MATRIX_SCAN, MAP_SAVE = 0xD234, 0xC7A4, 0xD880
TIMER, RAW, BTN, CABLE = 0x800740, 0x84344C, 0x84342C, 0x843468
TABLE = 0x843874
STAR, SQUARE, R4, A = 1 << 16, 1 << 27, 1 << 25, 1 << 13
BT_POSITION = 1 << 28                                   # the mode switch at Bluetooth, in the button word
PASS_TICKS = 0x9C400 + 1                                # the task's 40 ms, in 16 MHz ticks
SINPUT = ["bt_sinput"]
XBOX = ["bt_xbox"]


class Chords(Controller):
    def __init__(self, img, bluetooth=True, cable=False):
        super().__init__(img)
        self.saves, self.now_ticks = 0, 0
        self.stubs.update({MATRIX_SCAN: lambda r: None, MAP_SAVE: self.save})
        self.wr8(CABLE, 1 if cable else 0)
        self.bluetooth = bluetooth

    def wr8(self, a, v):                                # any RAM; the interpreter's own checks are for its test
        if not 0x840000 <= a < 0x848000:
            raise AssertionError(f"unexpected write to {a:#x}")
        self.ram[a] = v & 0xFF

    def save(self, r):
        self.saves += 1

    def turbo(self):
        return bytes(self.rd8(TABLE + 13 * i + k) for i in range(12) for k in range(8, 12))

    def hold(self, buttons, ms):
        """buttons held for ms: the raw word as pressed, the button word with the mode switch's position too"""
        self.wr(RAW, buttons, 4)
        self.wr(BTN, buttons | (BT_POSITION if self.bluetooth else 0), 4)
        for _ in range(ms // 40):
            self.now_ticks += PASS_TICKS
            self.ram.update({TIMER + i: self.now_ticks >> 8 * i & 0xFF for i in range(4)})
            self.call(SCAN_TASK)
        self.wr(RAW, 0, 4)
        self.wr(BTN, BT_POSITION if self.bluetooth else 0, 4)


def main():
    stock = Path(sys.argv[1]).read_bytes()[0x1C:]
    imgs = {"sinput": recipes.build(stock, SINPUT), "xbox": recipes.build(stock, XBOX)}
    check("the app recognises the SInput build", "bt_sinput" in recipes.identify(imgs["sinput"]).recipes)
    for name, img in imgs.items():
        sinput = name == "sinput"
        for where, kw in (("Bluetooth", {}), ("cable", {"cable": True}), ("2.4 GHz", {"bluetooth": False})):
            only_paddles = sinput and where == "Bluetooth"
            c = Chords(img, **kw)
            before = c.turbo()
            c.hold(STAR | A, 5000)                    # star + A for 5 s: stock's turbo setup
            c.hold(0, 200)
            c.hold(A, 200)
            got = c.turbo() != before
            check(f"{name}, {where}: star + A held 5 s {'sets no turbo' if only_paddles else 'sets turbo, as stock'}",
                  got != only_paddles, c.turbo().hex())
            c = Chords(img, **kw)
            before = c.turbo()
            c.hold(STAR, 5000)                        # star alone, then A: still no turbo state where it's a paddle
            c.hold(A, 200)
            if only_paddles:
                check(f"{name}, {where}: star held 5 s, then A: no turbo", c.turbo() == before, c.turbo().hex())
            c = Chords(img, **kw)
            c.hold(SQUARE, 5000)                      # square alone: nothing to map, nothing saved
            c.hold(SQUARE | R4 | A, 5000)             # square + R4 + A: stock maps R4 to A and saves it for the mode
            check(f"{name}, {where}: square + R4 + A {'maps nothing' if only_paddles else 'maps R4, as stock'}",
                  (c.saves == 0) == only_paddles, f"{c.saves} saves")
    plain = recipes.build(stock, XBOX)
    for at in (0xD266, 0xD270):
        check(f"without SInput the scan task's call at {at:#x} is stock's",
              plain[at - image.BASE:at - image.BASE + 4] == stock[at - image.BASE:at - image.BASE + 4])
    print(f"{len(FAILS)} failed" if FAILS else "all passed")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
