# Proposed layout for 13 NVMe and six SATA drives

**Design only.** The physical experiment established two SSDs on the bottom passive adapter, the original BR3D drive and two native M.2 SSDs. The simultaneous layout below still needs a complete hardware qualification.

| Connector | Proposed device | NVMe | SATA |
|---|---|---:|---:|
| PCIEX16_1 | Passive x16 four-NVMe adapter, with the public four-way x4 setting | 4 | 0 |
| PCIEX4_1 | Passive single-drive PCIe x4-to-M.2 adapter | 1 | 0 |
| PCIEX16_2 | Passive x16 four-NVMe adapter, with the public four-way x4 setting | 4 | 0 |
| PCIEX4_2 | SATA HBA with at least four independent ports and a documented x4-compatible host link | 0 | 4 |
| Bottom PCIEX8 | Passive dual-NVMe adapter, IOU2 byte 0x00 as demonstrated | 2 | 0 |
| M2Q_32G and M2P_32G | Native NVMe sockets | 2 | 0 |
| SATA3 0 and SATA3 1 | Two onboard SATA SSDs | 0 | 2 |
| **Total** | | **13** | **6** |

Four 20 TB HDDs can use the HBA and two 480 GB SATA SSDs can use the motherboard's SATA3 0/1. The two x4 slot roles can be exchanged if necessary for airflow or card clearance. A six-port or larger x4-compatible HBA can carry all six SATA drives if board port sharing or cabling requires it. Use the HBA's documented SATA passthrough mode and appropriate cabling. [Board manual, M.2 and SATA sharing tables](https://download.gigabyte.com/FileList/Manual/mb_manual_x299-ud4-pro_1001_e.pdf#page=20)

## Lane and port assumptions

- The board exposes up to 16 + 16 + 8 CPU lanes at its three CPU expansion connectors for the appropriate CPU. The trial's i9-10900X supports 48 Gen3 lanes. Ten planned NVMe use the 40 exposed CPU-slot lanes. The additional BR3D route seen in the trial is not counted as an extra connector in this layout. [Board slot and CPU tables](https://www.gigabyte.com/Motherboard/X299-UD4-Pro-rev-10/sp) · [Intel i9-10900X specifications](https://www.intel.com/content/www/us/en/products/sku/198019/intel-core-i910900x-xseries-processor-19-25m-cache-3-70-ghz/specifications.html)
- The two native M.2 drives appeared behind the PCH. The two x4 expansion slots are provisionally treated as chipset-fed based on the board layout and CPU-lane budget. Confirm their actual root ancestry after populating them. Chipset traffic shares the DMI 3.0 x4 connection to the CPU, with a theoretical payload limit before protocol overhead of about 3.94 GB/s per direction. Each demonstrated Gen3 x4 link has the same theoretical limit on its own electrical link. [Intel X299 I/O specifications](https://www.intel.com/content/www/us/en/products/sku/122941/intel-x299-chipset/specifications.html)
- The manual shows that an NVMe drive in M2Q_32G disables SATA3 4–7. The SATA3 0 conflict for M2P_32G applies when that socket contains a SATA M.2 device. With both sockets using NVMe, the plan uses SATA3 0 and 1 and requires confirmation on the installed hardware. [Gigabyte M.2 and SATA sharing tables](https://download.gigabyte.com/FileList/Manual/mb_manual_x299-ud4-pro_1001_e.pdf#page=20)
- All five expansion slots are occupied. The i9-10900X has no integrated display adapter. Validate headless cold POST for hardware operation and plan a temporary service GPU and local console before removing it. Keeping a permanent RTX 4090 would require a different layout. [Intel i9-10900X specifications](https://www.intel.com/content/www/us/en/products/sku/198019/intel-core-i910900x-xseries-processor-19-25m-cache-3-70-ghz/specifications.html)

## Qualification before use

1. Confirm the public four-way setting in the active firmware on both x16 slots. Capture four distinct x4 root paths and four expected SSDs per adapter.
2. Confirm both bottom-slot SSDs and the remaining three NVMe while all adapters and the HBA are present. Inventory 13 physical NVMe controllers separately from their namespaces and partitions.
3. Confirm the six expected SATA drives by serial, their correct HBA or onboard port placement, and cold POST without a display adapter.
4. Check power and cooling during simultaneous SSD traffic and HDD spin-up. Verify negotiated links, temperatures, and error counters under representative read workloads before qualifying the full layout.
