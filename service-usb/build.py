#!/usr/bin/env python3
"""Build the x86-64 FAT32 service USB archive from pinned upstream releases."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
import tomllib
from urllib.request import urlopen
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

SHELL_PACKAGE = (
    "https://archive.archlinux.org/packages/e/edk2-shell/"
    "edk2-shell-202608-1-any.pkg.tar.zst"
)
SHELL_PACKAGE_SHA = "e3147891acbb97cda5dd9bfcb90e0274aca6b85197b9c5f8282b42a1733c5528"
SHELL_SHA = "a577b322f9c54ff835bf8468acb2ef0468ececa5fe2f2d5c272c5461e3ab8167"
SETUP_RELEASE = "https://github.com/datasone/setup_var.efi/releases/download/0.3.1/setup_var.efi"
SETUP_SHA = "cbe5777b61276d3f3506a28b34845326e92f6c171bff59177e3912fe20f49840"
SETUP_SOURCE = "https://raw.githubusercontent.com/datasone/setup_var.efi/0.3.1/"
SETUP_LOCK_SHA = "eaba63509f37da10e0c60cb2413efdc2a46842a75117e5936ac9b3d05de7a696"
SETUP_LICENSES = {
    "LICENSE-APACHE": "c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4",
    "LICENSE-MIT": "92b65cd6d77eab9ddb0942f19795ec313575c661489f66fd1ecd06f04ecae953",
}
RUST_LICENSE_SOURCE = "https://raw.githubusercontent.com/rust-lang/rust/1.85.0/"
RUST_LICENSES = {
    "LICENSE-APACHE": "62c7a1e35f56406896d7aa7ca52d0cc0d272ac022b5d2796e7d6905db8a3636a",
    "LICENSE-MIT": "23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3",
}
NOTICE = re.compile(r"^(LICENSE|COPYING|NOTICE|COPYRIGHT)([._-]|$)", re.I)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify(data, expected, label):
    if digest(data) != expected:
        raise ValueError(f"SHA-256 mismatch for {label}")
    return data


def download(url, expected):
    with urlopen(url, timeout=45) as response:
        return verify(response.read(), expected, url)


def setup_dependency_notices(package):
    name, version = package["name"], package["version"]
    archive_name = f"{name}-{version}"
    source = f"https://static.crates.io/crates/{name}/{archive_name}.crate"
    payload = download(source, package["checksum"])
    notices = {}
    with tarfile.open(fileobj=io.BytesIO(payload), mode="r:gz") as archive:
        for entry in archive.getmembers():
            path = Path(entry.name)
            if (entry.isfile() and len(path.parts) == 2
                    and path.parts[0] == archive_name and NOTICE.search(path.name)):
                notices[f"LICENSES/setup_var-dependencies/{archive_name}/{path.name}"] = (
                    archive.extractfile(entry).read()
                )
    if not notices:
        raise ValueError(f"No upstream license notices found for {archive_name}")
    return notices, f"{archive_name}: {source}"


def collect_files():
    folder = Path(__file__).resolve().parent
    project = folder.parent
    with tempfile.TemporaryDirectory(prefix="x299-usb-") as temp:
        package_file = Path(temp) / "shell.pkg.tar.zst"
        package_file.write_bytes(download(SHELL_PACKAGE, SHELL_PACKAGE_SHA))
        tar = ["tar", "--zstd", "-xOf", str(package_file)]
        shell = subprocess.check_output(tar + ["usr/share/edk2-shell/x64/Shell_Full.efi"])
        shell_license = subprocess.check_output(tar + ["usr/share/licenses/edk2-shell/License.txt"])

    files = {
        "EFI/BOOT/BOOTX64.EFI": verify(shell, SHELL_SHA, "BOOTX64.EFI"),
        "setup_var.efi": download(SETUP_RELEASE, SETUP_SHA),
        "X299UEFI.TXT": b"X299 UD4 Pro service USB\r\n",
        "QUICKSTART.md": (folder / "QUICKSTART.md").read_bytes(),
        "LICENSES/project-MIT.txt": (project / "LICENSE").read_bytes(),
        "LICENSES/edk2-shell.txt": shell_license,
    }
    for tool in ("verify_backup.py", "pcie_nvme.py"):
        files[f"tools/{tool}"] = (project / "tools" / tool).read_bytes()
    for name, expected in SETUP_LICENSES.items():
        files[f"LICENSES/setup_var-{name}"] = download(SETUP_SOURCE + name, expected)
    for name, expected in RUST_LICENSES.items():
        files[f"LICENSES/rust-{name}"] = download(RUST_LICENSE_SOURCE + name, expected)

    lock = tomllib.loads(download(SETUP_SOURCE + "Cargo.lock", SETUP_LOCK_SHA).decode())
    packages = (package for package in lock["package"] if package.get("checksum"))
    sources = [
        "EDK II Shell: https://github.com/tianocore/edk2/tree/edk2-stable202608/ShellPkg",
        f"Arch package: {SHELL_PACKAGE}",
        "setup_var.efi source: https://github.com/datasone/setup_var.efi/tree/0.3.1",
        "Rust library license texts: https://github.com/rust-lang/rust/tree/1.85.0",
        "",
        "Exact upstream source archives for setup_var.efi Cargo dependencies,",
        "including the MPL-2.0-licensed ucs2 source:",
    ]
    with ThreadPoolExecutor(max_workers=6) as executor:
        for notices, source in executor.map(setup_dependency_notices, packages):
            files.update(notices)
            sources.append(source)
    files["LICENSES/SOURCES.txt"] = ("\n".join(sources) + "\n").encode()
    manifest = "".join(f"{digest(data)}  {name}\n" for name, data in sorted(files.items()))
    files["SHA256SUMS"] = manifest.encode()
    return files


def build_archive(files):
    output = io.BytesIO()
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
        for name, data in sorted(files.items()):
            entry = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    return output.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new .zip path")
    args = parser.parse_args()
    output = args.output
    checksum = output.with_suffix(output.suffix + ".sha256")
    if output.suffix.lower() != ".zip":
        parser.error("the output path must end in .zip")
    if any(path.exists() or path.is_symlink() for path in (output, checksum)):
        parser.error("both output paths must be unused")

    try:
        data = build_archive(collect_files())
        with output.open("xb") as archive:
            archive.write(data)
        with checksum.open("x", encoding="utf-8") as manifest:
            manifest.write(f"{digest(data)}  {output.name}\n")
    except (OSError, ValueError, subprocess.CalledProcessError, tarfile.TarError) as error:
        print(f"USB build failed: {error}", file=sys.stderr)
        return 1
    print(output)
    print(checksum)
    return 0


if __name__ == "__main__":
    sys.exit(main())
