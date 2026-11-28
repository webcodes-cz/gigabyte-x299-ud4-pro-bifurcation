# X299 UD4 Pro service USB quick start

For the **Gigabyte X299 UD4 Pro** with a CPU that provides the bottom PCIEX8 link. The physical result was verified on boots reporting **F7**. The **F10d** findings came from offline analysis. Incorrect firmware settings can prevent POST. Have local console access and a recovery plan before writing. [Full guide and recovery notes](https://github.com/webcodes-cz/gigabyte-x299-ud4-pro-bifurcation/tree/service-usb-v1)

## 1. Boot and read only

Extract the entire ZIP directly to the root of a dedicated FAT32 USB drive. The root contains EFI, setup_var.efi and X299UEFI.TXT. Boot from the USB's **UEFI** entry in the **F12** menu. Press **Esc** if the Shell offers to run any startup script. Identify the correct mapping with map -r. The commands below use fs2: as an example.

~~~text
map -r
type fs2:\X299UEFI.TXT
fs2:
cd \
dmpstore SocketIioConfig -all -b
dmpstore SocketIioConfig -guid dd84017e-7f52-48f9-b16e-50ed9e0dbe27 -b
~~~

Check that there is exactly one variable named **SocketIioConfig** across all GUIDs, its GUID is **dd84017e-7f52-48f9-b16e-50ed9e0dbe27**, its attributes are **NV + BS (0x03)**, and its payload is **0x9C0 bytes**. Stop if any check fails. Then read the fifth byte on the dump row starting at 0x30, or read that byte directly with the command below. The original value in the physical trial was **0xFF**. An already-configured board can report **0x00**. The remaining write procedure assumes the original **0xFF**.

~~~text
.\setup_var.efi SocketIioConfig:0x34
~~~

## 2. Save and verify the original

Use a new IOU2 directory, with unused filenames. Exit the Shell before removing the USB. On a service computer, run the Python verifier from the USB root and save a second copy of both verified records on separate storage. Keep the dumps private.

~~~text
mkdir IOU2
dmpstore SocketIioConfig -guid dd84017e-7f52-48f9-b16e-50ed9e0dbe27 -s \IOU2\BEFORE-A.DMP
dmpstore SocketIioConfig -guid dd84017e-7f52-48f9-b16e-50ed9e0dbe27 -s \IOU2\BEFORE-B.DMP
exit
~~~

~~~sh
python3 tools/verify_backup.py IOU2/BEFORE-A.DMP IOU2/BEFORE-B.DMP
~~~

The verifier prints the SHA-256 of each record and confirms that the records match. Retain those checksums with the independent copy.

## 3. Make the one-byte change only if needed

Reboot the service USB, repeat the identity and original-value checks, capture a fresh record and compare it with the backup. Continue when comp reports no differences and the current value is 0xFF.

~~~text
dmpstore SocketIioConfig -guid dd84017e-7f52-48f9-b16e-50ed9e0dbe27 -s \IOU2\PREWRITE.DMP
comp \IOU2\BEFORE-A.DMP \IOU2\PREWRITE.DMP
~~~

Type the write by hand, then read it back and export the result.

~~~text
.\setup_var.efi SocketIioConfig:0x34=0x00
.\setup_var.efi SocketIioConfig:0x34
dmpstore SocketIioConfig -guid dd84017e-7f52-48f9-b16e-50ed9e0dbe27 -s \IOU2\AFTER.DMP
~~~

Verify the after-record on a service computer. Recheck 0x00 after a cold start. With the passive dual adapter in the bottom PCIEX8 slot, boot Linux and confirm one NVMe at x4 behind each of BR3A and BR3B. If BR3D had an SSD before, check that the same drive remains present.

~~~sh
python3 tools/verify_backup.py IOU2/BEFORE-A.DMP IOU2/AFTER.DMP --expect 0x00
lspci -Dtv
python3 tools/pcie_nvme.py
~~~

## 4. Roll back

If POST and the Shell still work, repeat the identity check and restore the original verified byte. For an original 0xFF, use the following command. Read it back, export a new record, and compare it with the original. Repeat the read after a cold start.

~~~text
.\setup_var.efi SocketIioConfig:0x34=0xFF
.\setup_var.efi SocketIioConfig:0x34
dmpstore SocketIioConfig -guid dd84017e-7f52-48f9-b16e-50ed9e0dbe27 -s \IOU2\ROLLBACK.DMP
~~~

~~~sh
python3 tools/verify_backup.py IOU2/BEFORE-A.DMP IOU2/ROLLBACK.DMP
~~~

If POST fails, consult the [recovery notes](https://github.com/webcodes-cz/gigabyte-x299-ud4-pro-bifurcation/blob/service-usb-v1/docs/recovery.md). The effect of CLR_CMOS on the saved byte and automatic DualBIOS fallback have not been verified for this failure mode.
