/* SPDX-License-Identifier: GPL-3.0-or-later
 * SInput over Bluetooth, linked on its own by build.sh. The code goes in the stock packer slot 0xb908-0xbad4 with
 * pack_sinput first (the stock caller 0xa2e4 calls 0xb908); the tables go in the unused tail of the Report Map region
 * 0x18274-0x1838f (the Xbox tweak's 283 bytes, zero in stock), after the SInput Report Map's 99 bytes, followed
 * there by sinput_link (the packer slot is full); only src[] stays in the packer slot after the code. */
SECTIONS
{
	.sinput 0xb908 : { *(.text.pack_sinput) *(.text.*) *(.rodata.src) }
	.sinputdata 0x182d8 : { *(.rodata*) . = ALIGN(4); *(.sinputcode) }
	/DISCARD/ : { *(.comment) }
}
ASSERT(pack_sinput == 0xb908, "pack_sinput is not first in the slot")
ASSERT(sinput_write == 0xba6c, "sinput_write moved: update SINPUT_WRITE in recipes.py")
ASSERT(SIZEOF(.sinput) <= 0xbad4 - 0xb908, "SInput code overflows the stock packer slot")
ASSERT(0x18274 + 99 <= 0x182d8, "the SInput tables overlap the Report Map")
ASSERT(0x182d8 + SIZEOF(.sinputdata) <= 0x18274 + 283, "the SInput tables overflow the Report Map region")
