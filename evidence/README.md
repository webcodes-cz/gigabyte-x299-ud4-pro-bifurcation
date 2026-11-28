# Physical experiment evidence

The before snapshot was taken on the unmodified setting and the after snapshot on the cold-started system with the passive two-drive adapter populated in bottom PCIEX8. SMBIOS reported F7 in both snapshots. The trial record confirms that the UEFI read-back of offset 0x34 was 0x00 after a full power cycle. This repository provides the measured PCIe topology and an anonymized NVMe inventory. The complete UEFI exports remain private.

| Evidence | Content |
|---|---|
| [Before topology](pcie-tree-before.txt) and [after topology](pcie-tree-after.txt) | Complete captured lspci -Dtv output |
| [Before paths](pcie-paths-before.txt) and [after paths](pcie-paths-after.txt) | Complete lspci -DPP ancestry for 128 and 132 PCI functions |
| [Full topology diff](pcie-tree.diff) | The one changed subtree |
| [NVMe inventory and negotiated links](nvme-links.tsv) | Device aliases, controller and namespace names, exact capacities, path and speed |
| [IIO link register excerpts](iou2-links.txt) | Original LnkCap, LnkSta and available AER status for the relevant PCIe devices |
| [BIOS versions](bios-versions.tsv) | Anonymized version and release-date fields from the recorded kernel boot messages |

Stable drive aliases were assigned by matching real serial numbers locally. PCI addresses, generic device names, negotiated speeds and capacities come from the measured snapshots. The snapshots differ in firmware setting and adapter population. They demonstrate the resulting end state, while a same-population A/B test would better isolate the setting's effect on initial enumeration.

## What changed

| CPU port | Before | After |
|---|---|---|
| BR3A, port 9 | No enumerated port in the immediate baseline | 0000:b2:00.0 → 0000:b3:00.0, SAMSUNG-B, Gen3 x4 at both ends |
| BR3B, port 10 | No enumerated port | 0000:b2:01.0 → 0000:b4:00.0, SAMSUNG-C, Gen3 x4 at both ends |
| BR3D, port 12 | 0000:b2:03.0 → 0000:b3:00.0, SAMSUNG-A, Gen3 x4 at both ends | 0000:b2:03.0 → 0000:b5:00.0, the same SAMSUNG-A, Gen3 x4 at both ends |

The ACPI paths for the three after-state root functions were \_SB_.PC03.BR3A, \_SB_.PC03.BR3B and \_SB_.PC03.BR3D. The first two are separate CPU root ports connected to the two SSDs on the same passive adapter. There is one direct root-to-endpoint link for each SSD. BR3D remained at the same address as an independent root port, while its secondary bus moved from b3 to b5. BR3C was not enumerated in either snapshot.

Both PCH NVMe roots and endpoints kept their original addresses and links. Linux swapped the two WD controller indices during discovery, which is why physical drive aliases matter. The graphics, USB, SATA and other visible CPU/PCH PCI paths were unchanged. All five NVMe controllers had one namespace and each link negotiated 8 GT/s x4. The two WD endpoints advertise Gen4, while their upstream PCH links are Gen3.

## Error reporting and remaining tests

By the snapshot, the available AER counters for 15 PCI functions and seven root ports were zero. The observed BR3A/B/D status bits were clear. Linux reported no NVMe I/O errors, timeouts or controller resets during the observed post-trial boot interval. ACPI did not grant Linux native AER or DPC control, which limits the visibility of these checks. The existing retraining message on the empty PCH port 0000:00:1c.0 occurred in both trial and older boots. The new BR3A/B links trained at full width. The Samsung SUBNQN messages concern NVMe identifiers and all three namespaces appeared. Sustained load, hardware rollback and both quad adapters operating at once were outside the trial.

Separately, the pinned upstream Shell and setup_var.efi commands were replayed with a synthetic SocketIioConfig in an isolated OVMF test. That test checks the tooling and record format. Physical link behavior is established by the measured board snapshots above.
