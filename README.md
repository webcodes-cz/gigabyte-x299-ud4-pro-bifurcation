# Gigabyte X299 UD4 Pro PCIe bifurcation

A passive two-drive NVMe adapter works in the bottom **PCIEX8** slot as two independent PCIe Gen3 x4 links. The two drives enumerated directly under **BR3A** and **BR3B**, while the original drive under **BR3D** stayed accessible. The tested change was one byte in a nonvolatile UEFI variable. It required no firmware-image flash or PCIe switch.

**Firmware scope.** Reverse engineering used Gigabyte's official **F10d** image. The physical trial and its immediate baseline both reported **F7** in SMBIOS and the Linux kernel log. The setting persisted on the trial board after a full power cycle. This is an F7-reported hardware result. F10d behavior is supported by offline analysis and still needs a physical trial. The cause of the earlier change in the reported BIOS version is unknown.

- [Ready-to-extract service USB and quick start](service-usb/README.md)
- [Measured topology, NVMe links and evidence limits](evidence/README.md)
- [Intel IIO, IOU2 and the F10d analysis](docs/firmware-analysis.md)
- [Rollback, CLR_CMOS and DualBIOS](docs/recovery.md)
- [Proposed 13-NVMe and six-SATA-drive layout](docs/storage-plan.md)

## 1. Check the hardware and establish a baseline

The trial used a Gigabyte X299 UD4 Pro and a Core i9-10900X. The board's bottom connector is physically x16 and electrically x8 with the appropriate CPU. Check the PCB model and revision, the CPU and the reported firmware before working on another board. Use a passive two-NVMe adapter that routes connector lanes 0–3 and 4–7 independently to its two M.2 sockets. Use PCIe NVMe drives in both sockets. [Gigabyte board specifications](https://www.gigabyte.com/Motherboard/X299-UD4-Pro-rev-10/sp) · [Board manual](https://download.gigabyte.com/FileList/Manual/mb_manual_x299-ud4-pro_1001_e.pdf)

**A failed PCIe training or an incorrect variable write can prevent POST.** Arrange local console access and a recovery option before writing. Record boot mode, boot entry, the current SATA/AHCI/RAID mode, Secure Boot, the two x16 slot settings and PCIe link speed. Keep a working boot path and record which disks are already attached. A baseline with the same hardware population before and after gives the strongest comparison. Keep serial-bearing inventory and firmware backups outside any public checkout. [Recovery details](docs/recovery.md)

Capture the baseline in Linux from this repository. Set CAPTURE to an existing, writable directory on a service disk, outside the checkout. Use the same directory for the after snapshots.

~~~sh
sudo dmidecode -s bios-version > "$CAPTURE/before-bios.txt"
lspci -Dtv > "$CAPTURE/before-tree.txt"
lspci -DPP > "$CAPTURE/before-paths.txt"
sudo lspci -Dvv > "$CAPTURE/before-links.txt"
python3 tools/pcie_nvme.py --include-serial > "$CAPTURE/before-nvme.json"
~~~

## 2. Prepare an x86-64 UEFI service USB

For a prepared ZIP and short operating instructions, use the [service USB folder](service-usb/README.md). The following steps show the manual preparation from upstream binaries.

Using the disk utility on a service computer, select a dedicated empty USB drive. Verify the model, removable transport and capacity. Create a partition table and one FAT32 partition if the drive does not already have one. Formatting erases the selected partition. Label it X299UEFI and mount it. For a Linux terminal, lsblk -o NAME,PATH,TRAN,SIZE,MODEL,FSTYPE,MOUNTPOINTS identifies the device and its mounted partition.

Use the full x86-64 TianoCore EDK II Shell so that dmpstore and comp are available. A known build is the x64 Shell_Full.efi from the signed Arch Linux edk2-shell 202608-1 package. On an Arch service system with the distribution keyring, download the package and its detached signature, check the signature, and extract the binary. The two hash lines below identify the exact binaries used in the procedure. [Arch package archive](https://archive.archlinux.org/packages/e/edk2-shell/) · [Arch package metadata](https://archlinux.org/packages/extra/any/edk2-shell/) · [setup_var.efi 0.3.1 release](https://github.com/datasone/setup_var.efi/releases/tag/0.3.1)

~~~sh
base=https://archive.archlinux.org/packages/e/edk2-shell
package=edk2-shell-202608-1-any.pkg.tar.zst
curl -fLO "$base/$package"
curl -fLO "$base/$package.sig"
pacman-key --verify "$package.sig" "$package"
tar -xOf "$package" usr/share/edk2-shell/x64/Shell_Full.efi > BOOTX64.EFI
curl -fLO https://github.com/datasone/setup_var.efi/releases/download/0.3.1/setup_var.efi
sha256sum -c <<'EOF'
a577b322f9c54ff835bf8468acb2ef0468ececa5fe2f2d5c272c5461e3ab8167  BOOTX64.EFI
cbe5777b61276d3f3506a28b34845326e92f6c171bff59177e3912fe20f49840  setup_var.efi
EOF
~~~

Run each verification successfully before proceeding. The setup_var.efi hash is a measured SHA-256 of the official x64 release asset. It does not represent a publisher signature. An equivalent approach is to obtain a full x64 Shell from a trusted source and confirm its dmpstore export is compatible with the verifier. [EDK II Shell source](https://github.com/tianocore/edk2/tree/edk2-stable202608/ShellPkg)

Copy the files to the mounted FAT32 partition in this layout. Create X299UEFI.TXT as a plain text marker with the line X299 UD4 Pro service USB. Safely eject the USB.

~~~text
EFI/BOOT/BOOTX64.EFI
setup_var.efi
X299UEFI.TXT
~~~

On Linux, set USB to the actual mounted FAT32 mountpoint and confirm the source printed by findmnt before copying. The following commands run from the directory containing the two verified binaries.

~~~sh
findmnt --mountpoint "$USB" -o SOURCE,TARGET,FSTYPE,OPTIONS
mountpoint -q "$USB" &&
  mkdir -p "$USB/EFI/BOOT" &&
  cp BOOTX64.EFI "$USB/EFI/BOOT/" &&
  cp setup_var.efi "$USB/" &&
  printf '%s\n' 'X299 UD4 Pro service USB' > "$USB/X299UEFI.TXT"
~~~

Use the board's **F12** boot menu and select the **UEFI** entry for the USB. Skip any Shell startup script with **Esc**. This procedure uses no startup script. The hardware trial used a Shell that could execute both EFI applications. If Secure Boot rejects either one, stop and arrange a trusted boot path consistent with your recovery plan. [UEFI removable media boot path](https://uefi.org/specs/UEFI/2.10/03_Boot_Manager.html#removable-media-boot-behavior) · [Gigabyte boot menu](https://download.gigabyte.com/FileList/Manual/mb_manual_x299-ud4-pro_1001_e.pdf#page=23)

## 3. Identify the variable and back it up

In the Shell, run map -r and check the marker on the USB mapping. The examples use fs2:. Substitute the confirmed alias.

~~~text
map -r
type fs2:\X299UEFI.TXT
fs2:
cd \
dmpstore SocketIioConfig -all -b
dmpstore SocketIioConfig -guid dd84017e-7f52-48f9-b16e-50ed9e0dbe27 -b
~~~

The expected live result is one exactly named instance across all GUIDs, with the following metadata. In the hex dump at offset 00000030, the fifth byte is offset 0x34.

| Field | Trial value |
|---|---|
| Name | SocketIioConfig |
| Vendor GUID | dd84017e-7f52-48f9-b16e-50ed9e0dbe27 |
| Live attributes | 0x00000003 (NV + BS) |
| Payload length | 0x9C0 (2,496 bytes) |
| IOU2 byte | Offset 0x34, original value 0xFF |
| Proposed value | 0x00 |

**Stop if the name is missing, duplicated or has different metadata.** The pinned setup_var.efi targets by name and may assign numeric IDs to duplicate names. This procedure relies on a unique name verified by the GUID-filtered Shell listing. Stop if the original byte differs from 0xFF. The firmware analysis describes why the F10d form declares 0x07 while the live export used 0x03. [setup_var.efi selector implementation](https://github.com/datasone/setup_var.efi/blob/0.3.1/src/utils.rs) · [UEFI variable attributes](https://uefi.org/specs/UEFI/2.11/08_Services_Runtime_Services.html#getvariable)

Read the byte with the upstream tool, with no equals sign. Create a fresh directory on the service USB for two independent complete records. Use unused filenames, since dmpstore -s can replace an existing file.

~~~text
.\setup_var.efi SocketIioConfig:0x34
mkdir IOU2
dmpstore SocketIioConfig -guid dd84017e-7f52-48f9-b16e-50ed9e0dbe27 -s \IOU2\BEFORE-A.DMP
dmpstore SocketIioConfig -guid dd84017e-7f52-48f9-b16e-50ed9e0dbe27 -s \IOU2\BEFORE-B.DMP
dir \IOU2
exit
~~~

Each dump is 2,560 bytes with the specified EDK II Shell. It includes the complete payload, metadata and CRC-32. Once the Shell has exited and the drive is safe to remove, open the files on the service computer. In the following commands USB is the mounted USB path and REPO is the path to this checkout.

~~~sh
python3 "$REPO/tools/verify_backup.py" "$USB/IOU2/BEFORE-A.DMP" "$USB/IOU2/BEFORE-B.DMP"
(cd "$USB/IOU2" && sha256sum BEFORE-A.DMP BEFORE-B.DMP > SHA256SUMS)
~~~

Continue only if the verifier confirms identical records, expected metadata, valid CRC-32 and 0xFF at 0x34. The observed original bytes at 0x32–0x34 were FF FF FF. Copy the two records and SHA256SUMS to independent storage. Run sha256sum -c SHA256SUMS from that copied directory. Keep both copies private. [EDK II export format](https://github.com/tianocore/edk2/blob/edk2-stable202608/ShellPkg/Library/UefiShellDebug1CommandsLib/DmpStore.c)

## 4. Write one byte and validate

Boot the same UEFI USB. Select the verified mapping and repeat both dmpstore lookups from step 3. Read the byte again, export a fresh pre-write record and compare it with the verified baseline in the Shell. Continue only if the full files match and the byte is still 0xFF.

~~~text
.\setup_var.efi SocketIioConfig:0x34
dmpstore SocketIioConfig -guid dd84017e-7f52-48f9-b16e-50ed9e0dbe27 -s \IOU2\PREWRITE.DMP
comp \IOU2\BEFORE-A.DMP \IOU2\PREWRITE.DMP
~~~

Run the following write manually. In upstream version 0.3.1 the omitted width defaults to one byte. The tool uses the existing variable and attributes for the write via UEFI services.

~~~text
.\setup_var.efi SocketIioConfig:0x34=0x00
.\setup_var.efi SocketIioConfig:0x34
dmpstore SocketIioConfig -guid dd84017e-7f52-48f9-b16e-50ed9e0dbe27 -s \IOU2\AFTER.DMP
~~~

Check that the write succeeded, the read returns 0x00 and the GUID-filtered record still has the expected metadata. For a write failure or an unexpected read-back, stop and investigate while the Shell is accessible. On a service computer, compare the after-record with the verified original. The verifier requires every payload byte except 0x34 to match and checks the record CRC separately.

~~~sh
python3 "$REPO/tools/verify_backup.py" "$USB/IOU2/BEFORE-A.DMP" "$USB/IOU2/AFTER.DMP" --expect 0x00
~~~

After a controlled power-off and cold start, return to the Shell and repeat the identity checks and read again. Export a new record named COLD.DMP if you want a full persistence check. Compare it against AFTER.DMP with verify_backup.py and no --expect option. Boot Linux with the passive adapter installed in the bottom PCIEX8 slot. Keep the link-speed policy fixed for the comparison.

~~~sh
sudo dmidecode -s bios-version > "$CAPTURE/after-bios.txt"
lspci -Dtv > "$CAPTURE/after-tree.txt"
lspci -DPP > "$CAPTURE/after-paths.txt"
sudo lspci -Dvv > "$CAPTURE/after-links.txt"
python3 tools/pcie_nvme.py --include-serial > "$CAPTURE/after-nvme.json"
diff -u "$CAPTURE/before-tree.txt" "$CAPTURE/after-tree.txt"
diff -u "$CAPTURE/before-paths.txt" "$CAPTURE/after-paths.txt"
sudo journalctl -k -b | grep -Ei 'AER|PCIe Bus Error|retrain|nvme'
~~~

Success means two distinct NVMe controllers appear behind two direct root ports, both negotiate x4, and any original BR3D drive is still identifiable by its serial. PCI bus numbers and Linux nvme numbers can change. Read both the root port and endpoint LnkSta and use the ACPI path where available. The recorded trial reached 8 GT/s (Gen3) at x4 per drive. No filesystem, RAID, or benchmark work is needed to verify enumeration. [Measured evidence](evidence/README.md)

## 5. Roll back if needed

If POST and the Shell still work, confirm the variable identity again, then restore the exact original byte from your verified file. The example below uses the trial's verified original 0xFF. If a comparison found additional changed bytes, stop and diagnose before attempting recovery.

~~~text
.\setup_var.efi SocketIioConfig:0x34=0xFF
.\setup_var.efi SocketIioConfig:0x34
dmpstore SocketIioConfig -guid dd84017e-7f52-48f9-b16e-50ed9e0dbe27 -s \IOU2\ROLLBACK.DMP
~~~

Compare BEFORE-A.DMP and ROLLBACK.DMP with verify_backup.py and no --expect option, then repeat the check after a cold start. If POST is lost, consult the recovery notes. A full-variable backup is useful for comparison and is separate from a board-specific SPI backup. [Recovery notes](docs/recovery.md)

## Tools and licensing

Both project helpers are adaptations of the available service-tool sources. They use only the Python 3.9+ standard library and require no build or package installation. Run them with python3 as shown above. A clean checkout can verify syntax with python3 -m py_compile tools/verify_backup.py tools/pcie_nvme.py. The inventory helper omits serial numbers by default. The variable verifier never writes firmware or emits a complete payload.

The upstream setup_var.efi application is available under MIT or Apache-2.0. To build its pinned source for x86-64 using a Rust toolchain that supports edition 2024, clone the 0.3.1 tag and use the upstream target. The compiled file is target/x86_64-unknown-uefi/release/setup_var.efi. The release hash above identifies the release binary and can differ from a local build. The separately downloadable service USB ZIP contains the original EFI utilities and their licenses. The Git checkout contains the builder and instructions. [setup_var.efi build and licenses](https://github.com/datasone/setup_var.efi/tree/0.3.1) · [EDK II license](https://github.com/tianocore/edk2/blob/edk2-stable202608/License.txt)

~~~sh
git clone --branch 0.3.1 --depth 1 https://github.com/datasone/setup_var.efi.git
cd setup_var.efi
rustup target add x86_64-unknown-uefi
cargo build --locked --release --target x86_64-unknown-uefi
~~~

Project code and documentation are available under the [MIT License](LICENSE).
