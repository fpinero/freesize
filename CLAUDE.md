# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

`freesize` is a stdlib-only Python (3.9+) CLI that prints a table with total, used and free space of the connected drives, always starting with the drive that contains the current directory. Targets: macOS, Linux and Windows (PowerShell and cmd). Zero runtime dependencies is a hard requirement: installation must stay "copy files and put them on PATH", without pip or network access (it must work on a restricted work PC).

Read `avances.md` and then `TODO.md` before starting any task (handover protocol defined in the parent workspace `CLAUDE.md`).

## Commands

```sh
python3 -m freesize [--all] [--no-color]                      # run from the repo without installing
python3 -m unittest discover -s tests -v                      # all tests
python3 -m unittest tests.test_platforms.LinuxTest.test_all   # a single test
/usr/bin/python3 -m unittest discover -s tests                # Python 3.9 on this Mac (minimum version)
pipx run ruff check . && pipx run ruff format --check .       # lint and format (config in pyproject.toml)
python3 install.py / python3 install.py --uninstall           # real per-user install and removal
```

There is no build step. `pyproject.toml` only holds metadata and ruff settings.

## Architecture

- `freesize/core.py` `collect()` is the pipeline: `backend.read_mounts()`, then `backend.find_current()`, then `backend.select()`, then `backend.describe()` plus `volumes.measure()`, and finally sorting with the current drive first. A current drive missing from the mount list (UNC path, filtered volume) is injected so it always shows.
- `freesize/platforms/` has one backend per OS, chosen by `get_backend(sys.platform)`. Each one exposes the same four functions, and is split so that parsing and filtering are pure functions that tests run on any OS. Only `read_mounts()` and `describe()` touch the system.
  - macOS: parses `/sbin/mount` output. Hides volumes with the `nobrowse` option (all `/System/Volumes/*`), plus devfs, autofs and network filesystems. The root label comes from the `/Volumes` symlink pointing to `/`.
  - Linux: parses `/proc/self/mounts` (octal escapes) with an allowlist of real filesystems. Drops `/dev/loop*` and `/boot*`, and dedupes by device (bind mounts, btrfs subvolumes).
  - Windows: `ctypes` Win32 calls (`GetLogicalDriveStringsW`, `GetDriveTypeW`, `GetVolumeInformationW`). The drive type is stored in `MountEntry.options[0]`. `SetErrorMode` suppresses the "no disk" dialog. Google Drive for desktop reports its virtual drive as fixed, so it is hidden through the optional backend hook `is_hidden_after_describe()` (label "Google Drive" or a `.shortcut-targets-by-id` folder in the root), which `core.collect()` applies after `describe()`. OneDrive is a folder, not a drive.
- `freesize/current.py`: longest mountpoint prefix of `realpath(cwd)` on POSIX (this handles macOS firmlinks: `/Users/...` maps to `/`), and `splitdrive` on Windows.
- `freesize/render.py`: box-drawing table with an ASCII fallback when the stream encoding cannot encode it. Colors follow TTY, `--no-color`, `NO_COLOR` and `TERM=dumb`, and on Windows enable VT processing through `ctypes`. The bar column is dropped when the table is wider than the terminal.
- `install.py` (repo root, not part of the package):
  - macOS/Linux: copies the package to `~/.local/share/freesize/` and writes a shebang launcher to `~/.local/bin/freesize`. If needed, it adds a `# >>> freesize >>>` block to the shell rc file.
  - Windows: copies to `%LOCALAPPDATA%\Programs\freesize\` and writes a `bin\freesize.cmd` shim that calls `freesize_launcher.py`. The shim is encoded in the OEM code page; cmd.exe reads batch files that way, which matters for paths with "ñ". The `bin` folder is added to the user `Path` in `HKCU\Environment`.
  - The `.py` file association and `PATHEXT` were deliberately rejected: `.cmd` works in both PowerShell and cmd without touching system associations.
  - PATH editing is split into pure string functions (unit tested) and editor classes (`PosixPathEditor`, `WindowsPathEditor`) that are injected into `install()` and `uninstall()`. Tests use a fake editor and never touch the real registry or rc files.

## Verification

Windows cannot be tested from this Mac. CI (`.github/workflows/ci.yml`) is the source of truth for it: unit tests, `python -m freesize`, and a real install, run (PowerShell and cmd) and uninstall cycle with registry checks on ubuntu, macos and windows. Push the working branch (never `main`) and check it with `gh run watch` / `gh run view`. Python 3.9 is not available on the Ubuntu runner, so it is only tested on macOS and Windows.

## Conventions specific to this repo

- User-facing output (table, messages, `--help`) is in English.
- Code, comments and documentation are in English; `TODO.md`, `avances.md` and `lessons.md` are in Spanish.
- Keep every module importable on every OS: Windows-only modules (`ctypes.windll`, `winreg`) are imported inside functions.
