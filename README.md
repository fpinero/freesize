# freesize

Small command-line utility that shows the total, used and free space of the drives attached to the computer, as an easy to read table. The drive that contains the current directory is always listed first.

```
┌─────────────────┬──────────────┬──────┬───────────┬───────────┬───────────┬──────┬──────────────────────┐
│ Drive           │ Name         │ Type │      Size │      Used │      Free │ Use% │ Usage                │
├─────────────────┼──────────────┼──────┼───────────┼───────────┼───────────┼──────┼──────────────────────┤
│ / *             │ Macintosh HD │ apfs │ 460.4 GiB │ 368.9 GiB │  91.5 GiB │  80% │ ████████████████░░░░ │
│ /Volumes/Ext1Tb │ Ext1Tb       │ hfs  │ 931.3 GiB │ 155.0 GiB │ 776.3 GiB │  17% │ ███░░░░░░░░░░░░░░░░░ │
└─────────────────┴──────────────┴──────┴───────────┴───────────┴───────────┴──────┴──────────────────────┘
* current drive
```

It runs on macOS, Linux and Windows (PowerShell and cmd), needs Python 3.9 or newer and has no third-party dependencies.

## Quick start

Requirement: Python 3.9 or newer. Check it with `python3 --version` (macOS and Linux) or `python --version` (Windows). No other prior installation is needed.

1. Get the code: `git clone https://github.com/fpinero/freesize.git`, or download and unzip the source code from the [latest release](https://github.com/fpinero/freesize/releases/latest).
2. Enter the folder: `cd freesize` (`freesize-<version>` if you downloaded the zip)
3. Run the installer:
   - macOS and Linux: `python3 install.py`
   - Windows: `python install.py` (or `py install.py` if only the `py` launcher works)
4. Open a new terminal and run `freesize`.

Keep that folder: running `install.py --uninstall` from it removes freesize later.

## Installation

Clone the repository and run the installer with the Python you want freesize to use. Nothing is installed system wide and no administrator rights are needed.

### macOS and Linux

```sh
git clone https://github.com/fpinero/freesize.git
cd freesize
python3 install.py
```

The package is copied to `~/.local/share/freesize/` and a launcher with a `#!/usr/bin/env python3` shebang is created in `~/.local/bin/freesize`. If `~/.local/bin` is not on your `PATH`, the installer adds a marked block to your shell startup file (`~/.zshrc`, `~/.bashrc` on Linux, `~/.bash_profile` for bash on macOS, `~/.profile` otherwise). Open a new terminal afterwards.

### Windows

```powershell
git clone https://github.com/fpinero/freesize.git
cd freesize
python install.py
```

The package is copied to `%LOCALAPPDATA%\Programs\freesize\` and a `freesize.cmd` shim is created in its `bin` folder, which is added to your user `Path`. Open a new PowerShell or cmd window afterwards. The shim points to the Python interpreter that ran the installer: run `python install.py` again if you replace that Python installation.

Running the installer again upgrades an existing installation.

## Usage

```
freesize            # real disks, current drive first
freesize --all      # also system, virtual and network volumes
freesize --no-color # plain output (NO_COLOR=1 works too)
freesize --version
```

Sizes use binary units (1 GiB = 1024^3 bytes). `Use%` is computed like `df`: used / (used + available). Colors: green below 75 %, yellow up to 90 %, red above. Colors are disabled automatically when the output is not a terminal.

What is hidden by default:

- macOS: internal system volumes (`/System/Volumes/*`), `devfs`, `autofs` and network shares.
- Linux: pseudo filesystems (`proc`, `tmpfs`, `overlay`...), snap loop devices, `/boot` partitions, network filesystems and duplicated bind mounts or btrfs subvolumes.
- Windows: optical and network drives, and the Google Drive for desktop virtual drive (its size reflects Google's virtual disk, not your storage plan). OneDrive is a folder inside your profile, not a drive, so its local space counts as part of `C:`.

The drive of the current directory is always shown, even when it would otherwise be hidden.

## Uninstallation

From the cloned repository:

```sh
python3 install.py --uninstall   # python on Windows
```

This removes the package, the launcher and the `PATH` entry that the installer added.

## Development

```sh
python3 -m freesize                         # run from the repository without installing
python3 -m unittest discover -s tests -v    # tests
pipx run ruff check . && pipx run ruff format --check .   # lint
```

CI runs the tests, the tool and a full install and uninstall cycle on Linux, macOS and Windows.

## License

MIT
