@ SPDX-License-Identifier: GPL-3.0-or-later
@ Star and square are only paddles in SInput mode (controller firmware 1.09, with bt_sinput). Linked with sinput.c by
@ build.sh: the code in the packer slot after sinput_write, the two hooks at the scan task's calls.
@
@ Stock's scan task (0xd234) hands the raw button word (0x84344c) to two chords every 40 ms. The turbo chord (0xcca0,
@ through 0xcc8c): star held + a button sets or clears that button's turbo (0xca44); star not held runs the turbo of
@ the buttons that have it (0xcad0). The paddle-mapping chord (0xccc4): square + L4 or R4 + buttons maps that paddle to
@ the buttons and saves it for the mode (0xd880). Nothing else in 1.09 reads star (bit 16) or square (bit 27). In SInput
@ star and square are paddles 2 and 4, so neither chord may fire from them: the task's two calls (0xd266, 0xd270) come
@ here instead. Over Bluetooth, which is SInput with this tweak, the chord gets the word without star and square, so it
@ acts as if neither were held; by cable and over the 2.4 GHz dongle (Xbox and D-input, as stock) the word as it is.
@ Bluetooth as stock tells it (0xc96c, 0xcd6e): no cable (byte 0x843468) and the mode switch's Bluetooth bit (28) in
@ the button word (0x84342c). The report reads 0x84342c, where both bits stay, so the host still gets the paddles.
@ Home and its combos don't go through these chords (0xd0b0), so they work as before.
@
@ Called only from those two places, with r0 the raw word, r1 LT and r2 RT, as the chords take them, and the task's
@ r4 = 0x84340c (RT) and r6 = 0x84344c (the raw word), which give both addresses without a literal each: the packer
@ slot has 48 bytes left. r3 is free (the chords take three arguments) and the chord's address rides on the stack.
@ Checked by test_sinput_keys.py, which runs the scan task as built in an emulator.

	.section .sinputkeys, "ax"		@ in the packer slot after sinput.c's tables (sinput.ld)
	.global	sinput_turbo_chord, sinput_map_chord	@ global: the calls then relocate against the symbols (no addend)
sinput_turbo_chord:
	tloadr	r3, .Lturbo
	tj	.Lchord
sinput_map_chord:
	tloadr	r3, .Lmap
.Lchord:
	tpush	{r3}
	tloadrb	r3, [r6, #0x843468 - 0x84344c]	@ the cable flag
	tcmp	r3, #0
	tjne	.Lgo			@ by cable: as stock
	tloadr	r3, [r4, #0x84342c - 0x84340c]	@ the button word
	tshftl	r3, r3, #3		@ bit 28: the mode switch at Bluetooth
	tjpl	.Lgo			@ the 2.4 GHz dongle: as stock
	tloadr	r3, .Lpaddles
	tand	r0, r3
.Lgo:
	tpop	{r3}
	tjex	r3

	.balign	4
.Lturbo:
	.word	turbo_chord + 1		@ Thumb-style odd, as the stack's callback pointers
.Lmap:
	.word	map_chord + 1
.Lpaddles:
	.word	~(1 << 16 | 1 << 27)	@ all but star and square

@ The scan task's two calls (sinputhooka.bin, sinputhookb.bin), placed by sinput.ld.
	.section .sinputhooka, "ax"
	tjl	sinput_turbo_chord
	.section .sinputhookb, "ax"
	tjl	sinput_map_chord
