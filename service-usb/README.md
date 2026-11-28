# Service USB

[Download the ready-to-extract USB ZIP](https://github.com/webcodes-cz/gigabyte-x299-ud4-pro-bifurcation/releases/download/service-usb-v1/x299-ud4-pro-service-usb.zip) · [ZIP SHA-256](https://github.com/webcodes-cz/gigabyte-x299-ud4-pro-bifurcation/releases/download/service-usb-v1/x299-ud4-pro-service-usb.zip.sha256)

1. Save the ZIP and its checksum together. On Linux, run the command below with both files in the current directory.
2. Extract the ZIP **into the root** of a dedicated FAT32 USB partition. Confirm that EFI/BOOT/BOOTX64.EFI is at that exact path on the USB.
3. Boot the USB's **UEFI** entry from **F12** on the X299 UD4 Pro. Follow [QUICKSTART.md](QUICKSTART.md) for the read-only check, backup, optional write, verification and rollback.

~~~sh
sha256sum -c x299-ud4-pro-service-usb.zip.sha256
~~~

The archive includes the full x86-64 TianoCore EDK II Shell, upstream setup_var.efi 0.3.1, a USB identification marker, this quick-start procedure, both Python helpers, and the license files and checksums. It starts in the Shell and has no startup script. Writing a UEFI setting requires typing an explicit command. Firmware images and live UEFI exports are kept outside the package.

## Rebuild the archive

From the repository checkout on Linux, use Python 3.11+, GNU tar and zstd. Internet access is needed for the pinned upstream files. The script verifies their hashes, packages the unchanged EFI binaries and their license notices, and writes the ZIP plus its checksum beside it. It uses no private input and never touches a USB device or firmware.

~~~sh
python3 service-usb/build.py x299-ud4-pro-service-usb.zip
sha256sum -c x299-ud4-pro-service-usb.zip.sha256
~~~

Sources are the [TianoCore EDK II Shell](https://github.com/tianocore/edk2/tree/edk2-stable202608/ShellPkg), the [Arch Linux shell package archive](https://archive.archlinux.org/packages/e/edk2-shell/), and [setup_var.efi 0.3.1](https://github.com/datasone/setup_var.efi/tree/0.3.1). The firmware procedure and risks are covered in the [full repository guide](../README.md) and [recovery notes](../docs/recovery.md).
