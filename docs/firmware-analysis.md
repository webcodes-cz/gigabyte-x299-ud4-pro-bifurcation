# Intel IIO and the IOU2 setting

## Evidence and scope

The static analysis used the official 16,777,216-byte X299UD4Pro.F10d image. Its SHA-256 is a4a0b4bda530e167e1ed9f280ffc06dd244a2ce7b0ca47421998a129659c87ef. The physical experiment used the board with a Core i9-10900X and booted Linux on firmware reporting F7 before and after the change. The preceding logs contain F10d boots. The reason for the version change and the selected physical flash chip were not verified. [Gigabyte F10d archive](https://download.gigabyte.com/FileList/BIOS/mb_bios_x299-ud4-pro_8a0cag0e_f10d.zip) · [Physical evidence](../evidence/README.md)

To reproduce the offline analysis, extract X299UD4Pro.F10d from the vendor archive and verify the hash. Use UEFITool to locate the named firmware files and extract their PE32 or HII section bodies. Search the SocketSetup form for the variable GUID and disassemble the PE32 bodies of UncoreInitPeim, SystemBoardPpi and UbaMainPeim using their PE relative virtual addresses (RVAs). Compare the input variable, policy selection and register programming in the sequence below. RVAs in this document are relative to the relevant module image base. [UEFITool](https://github.com/LongSoft/UEFITool) · [IFRExtractor-RS](https://github.com/LongSoft/IFRExtractor-RS) · [Ghidra](https://github.com/NationalSecurityAgency/ghidra)

## Variable identity

In the F10d SocketSetup form module (file GUID 6b6fd380-2c55-42c6-98bf-cbbc5a9aa666), the socket-0 setup questions expose three one-byte IIO fields. The offsets count from byte zero of the variable payload.

| Field | F10d form evidence and live observation |
|---|---|
| Variable name and vendor GUID | SocketIioConfig, dd84017e-7f52-48f9-b16e-50ed9e0dbe27 |
| Payload length | 0x9C0 (2,496 bytes) in both the form and live exports |
| IOU0 / IOU1 / IOU2 | 0x32 / 0x33 / **0x34**. IOU2 is labelled IIO PCIe Br3, question ID 0x89. |
| F10d IFR attributes | 0x07, the form declaration |
| Live attributes | **0x03** (NON_VOLATILE and BOOTSERVICE_ACCESS) in the examined UEFI exports |
| Defaults and original bytes | F10d StdDefaults and the examined original UEFI exports both showed FF FF FF at 0x32–0x34. |
| Tested byte | Offset 0x34 from 0xFF (Auto) to **0x00** (four x4 groups for IOU2). |

The missing RUNTIME_ACCESS bit in the live attributes explains why this variable is absent from the Linux runtime EFI listing on the trial. The underlying AMI defaults record uses internal NVAR flags 0x82. Internal NVAR record flags and UEFI variable attributes are separate formats. The setup_var.efi write takes the current attributes from UEFI and preserves them. [UEFI GetVariable and SetVariable](https://uefi.org/specs/UEFI/2.11/08_Services_Runtime_Services.html#variable-services) · [UEFITool NVAR structures](https://github.com/LongSoft/UEFITool/blob/new_engine/common/nvram.h) · [Upstream read/write implementation](https://github.com/datasone/setup_var.efi/blob/0.3.1/src/utils.rs)

## How F10d consumes IOU2

Intel's integrated I/O (IIO) provides CPU PCIe ports. An I/O unit (IOU) can group lanes from the same block into different root-port widths. The F10d policy indexes the three CPU groups with base ports 1, 5 and 9. For IOU2 the ports BR3A, BR3B, BR3C and BR3D are numbered 9 through 12. [Intel processor family datasheet, Figure 1-3](https://community.intel.com/cipcp26785/attachments/cipcp26785/processors/55378/1/335899-005.pdf#page=12) · [Gigabyte slot wiring and CPU lane tables](https://www.gigabyte.com/Motherboard/X299-UD4-Pro-rev-10/sp)

1. UncoreInitPeim requests SocketIioConfig using EFI_PEI_READ_ONLY_VARIABLE2_PPI (RVAs 0x3350 and 0x344a). The expected block is 0x9C0 bytes.
2. Early initialization builds a working policy and copies the variable byte at 0x34 into its IOU2 field at 0x130. See UncoreInitPeim 0x91a28–0x91a40 and 0x2476–0x247c.
3. The SystemBoardPpi OEM call at 0x312 reaches the default-policy logic at 0x7a9–0x813. The store at 0x80c–0x813 applies only when the working value is 0xFF. A UbaMainPeim table entry at 0x8b6 contains 00 02 01 (socket 0, IOU2, default 0x01). An explicit 0x00 survives this particular OEM policy step.
4. UncoreInitPeim selects the per-group policy and encodes the low three bits for training. See 0x95bf7, 0x963b4 and 0x95d85–0x95db4. The width and port-mask tables at 0xb2108, 0xb2158 and 0xb2268 agree.

The setup form lists widths from the high-lane end toward the low-lane end. The working policy tables enumerate the ports A through D. In the following table, lanes are relative to IOU2.

| Byte | F10d IFR label | IOU2 lanes 0–7 | IOU2 lanes 8–15 |
|---|---|---|---|
| **0x00** | x4/x4/x4/x4 | BR3A x4 + BR3B x4 | BR3C x4 + BR3D x4 |
| 0x01 | x4/x4/x8 | BR3A x8 | BR3C x4 + BR3D x4 |
| 0x02 | x8/x4/x4 | BR3A x4 + BR3B x4 | BR3C x8, with BR3D merged into that group |
| 0x03 | x8/x8 | One x8 group | One x8 group |
| 0x04 | x16 | One x16 group across both halves | Part of the same x16 group |
| 0xFF | Auto | OEM default selection | OEM default selection |

The F10d table predicts that 0x02 would also split the A/B half but would remove independent BR3D operation. That makes 0x00 the appropriate tested value when preserving BR3D matters. The trial did not write 0x01 or 0x02. Only A, B and D had active links in the post-trial snapshot. C had no enumerated port or endpoint in that population.

## Physical mapping and the two x16 slots

The two SSDs on a single passive card in the bottom PCIEX8 connector enumerated directly under A and B. That is practical evidence that the connector carries both x4 groups with this configuration. An earlier capture on a different hardware population had shown BR3A capable of x8 with BR3D capable of x4. The immediate pre-trial snapshot had no enumerated A or B, and independently identified BR3D. The firmware's slot numbers and the Linux PCI bus numbers do not identify the physical socket on their own. The physical connector associated with the original BR3D drive and the unused BR3C route remain unassigned in this study. [Full before and after topology](../evidence/README.md)

F10d has separate public bifurcation entries for PCIEX16_1 and PCIEX16_2 in its Setup form. Their offsets in the distinct Setup store are 0x1519 and 0x151A. The form offers Auto, PCIE x8x8 and PCIE 4x4 for each x16 slot. The bottom PCIEX8 has no corresponding public setting in that form. The split across distinct policy fields makes independence plausible. Simultaneous operation of both x16 slots in four-way mode alongside bottom-slot bifurcation remains to be tested.

## Related research

- A physical experiment on the ASUS Rampage VI Extreme used this variable family for a different slot. Its BIOS 4401 has a 0x9C2-byte variable and a different IOU2 question ID (0x78). The published GPU experiment used x8/x8 on another IOU. [Rampage VI Extreme experiment](https://review.pastime.ne.jp/personal-computer/pc-parts/asus-rog-rampage-vi-extreme-pcie-bifurcation/) · [ASUS 4401 image](https://dlcdnets.asus.com/pub/ASUS/mb/BIOS/ROG-RAMPAGE-VI-EXTREME-ASUS-4401.zip)
- An earlier Rampage IFR excerpt shows IOU2 at 0x34 and question ID 0x89. It is useful comparative form evidence. [Win-Raid discussion, post 12](https://winraid.level1techs.com/t/request-enable-bifurcation-settings-on-rampage-vi-extreme/33123/12)
- The ASUS Z10PE-D8 WS project documents a distinct IOU2 implementation and socket-dependent routing. [Z10PE-D8 WS project](https://github.com/nesvet/z10pe-d8-ws-bios-unlock)
