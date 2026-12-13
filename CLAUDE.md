# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Current state

Nothing is implemented yet. The repository only contains `README.md`, `LICENSE` (MIT), a standard Python `.gitignore` and the control files `TODO.md` and `avances.md`. There are no build, lint or test commands yet; add them to this file once they exist.

Read `avances.md` and then `TODO.md` before starting any task (handover protocol defined in the parent workspace `CLAUDE.md`).

## Product requirements

`freesize` is a small command-line utility, written in Python, that runs on Linux, macOS and Windows PowerShell.

- Running `freesize` prints a readable table with the total, used and available space of every disk/volume connected to the computer.
- The volume that contains the current working directory (where the command was invoked) is always the first row. The rest follow after it.
- The utility detects the operating system at runtime and runs the appropriate logic for it, keeping a single Python code base for all platforms.
- An installer evaluates the machine and chooses the installation method. If Python is already available, installing should only require placing the tool on the `PATH` so that it invokes Python itself.

## Installation mechanisms (suggestions, not decisions)

The user suggested these mechanisms. Final choices belong to the implementation plan and must be recorded in `avances.md` once made.

- Linux and macOS: executable script with a `#!/usr/bin/env python3` shebang, placed in a directory on `PATH`.
- Windows: file association for `.py` plus `PATHEXT` so `freesize` resolves without the extension.

## Open design decisions

These are tracked in `TODO.md` and must be settled when the implementation plan is written:

- Volume enumeration. `shutil.disk_usage` gives sizes on every OS, but the standard library has no cross-platform way to list mounted volumes. Either depend on `psutil` or write per-OS enumeration code (for example `/proc/mounts` on Linux, `mount`/`getmntinfo` on macOS, `GetLogicalDriveStringsW` via `ctypes` on Windows). This choice decides whether the tool stays zero-dependency, which in turn simplifies the "just add it to PATH" install.
- Installer behavior on machines without Python.
- Whether to hide pseudo and system volumes (tmpfs, devfs, snap loops, macOS APFS system/VM volumes, etc.).

## Conventions specific to this repo

- User-facing output (table headers, messages, `--help`) is in English.
- Code, comments and documentation are in English; `TODO.md`, `avances.md` and `lessons.md` are in Spanish.
