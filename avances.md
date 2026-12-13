# Avances

Cuaderno de bitácora append-only en orden cronológico inverso (la entrada más reciente arriba). No se modifican ni eliminan entradas anteriores.

## 2026-12-13: Release v0.1.2

- Versión subida a 0.1.2 para publicar la ocultación de la unidad de Google Drive en Windows (PR #5).
- Verificación: tests en local, CI en verde en la PR y `freesize --version` devuelve 0.1.2.

## 2026-12-13: Ocultar la unidad virtual de Google Drive en Windows

- Hito 4 cerrado: el usuario instaló freesize en el Windows del trabajo y confirma que funciona bien.
- Problema que reportó el usuario en el Windows del trabajo: aparece la unidad de Google Drive para escritorio, con un tamaño (478 GB) que no tiene nada que ver con su plan de 2 TB, y no aparece OneDrive.
- Causa:
  - Google Drive monta una unidad virtual que `GetDriveTypeW` reporta como "fixed".
  - OneDrive es una carpeta dentro del perfil y no tiene letra de unidad, así que su espacio local forma parte de `C:`.
- Solución: nuevo hook opcional de backend, `is_hidden_after_describe()`, que `core.collect()` aplica después de `describe()`.
  - En Windows oculta la unidad si la etiqueta contiene "Google Drive", o si es fija y su raíz contiene `.shortcut-targets-by-id`.
  - Sigue visible con `--all` o cuando es la unidad actual.
- Verificación:
  - Tests nuevos en `test_platforms` y `test_core`, en verde con Python 3.15 y 3.9. ruff limpio.
  - La CI de Windows ejecuta el código, pero el runner no tiene Google Drive. La prueba real queda pendiente en el equipo del trabajo (ver `TODO.md`).

## 2026-12-13: Release v0.1.1

- Se añadió al `README.md` la sección "Quick start" con los pasos de instalación (PR #3).
- Versión subida a 0.1.1 en `freesize/__init__.py`, para que el zip de la release incluya el README nuevo y `freesize --version` coincida con la etiqueta.
- Verificación: tests en local, CI en verde en la PR y `freesize --version` devuelve 0.1.1.

## 2026-12-13: Release v0.1.0

- PR #1 (`feature/project-init`) integrada en `main` con merge commit `e9a471b`, tras pasar los 12 checks. La CI de `main` también quedó en verde.
- El usuario probó `freesize` instalado en este Mac desde varias ubicaciones y confirma que funciona bien.
- Se sacan de `TODO.md` el merge y la etiqueta. Esta actualización se integra con su propia PR, y la etiqueta `v0.1.0` y la release de GitHub se crean sobre el `main` resultante.
- Sigue pendiente la prueba en el Windows del trabajo.

## 2026-12-13: Corrección de ctypes en Windows y PR a main

- Corregido: `SendMessageTimeoutW` recibía un `DWORD` de 4 bytes donde Windows de 64 bits escribe un `DWORD_PTR` de 8. Ahora se declaran `argtypes` y se pasa un `c_size_t`. También se declaran `argtypes` en `GetConsoleMode` y `SetConsoleMode`.
- Creado `lessons.md` con las lecciones de esta sesión.
- Verificación: tests y ruff en verde en local (Python 3.15 y 3.9) y CI en verde sobre `f799dc5` (run 49114673778), con el ciclo completo de instalación y desinstalación en Windows.
- Abierta la PR de `feature/project-init` a `main`, sin merge. freesize queda instalado en este Mac con `python3 install.py`.
- No verificado todavía:
  - En Windows, los colores, la activación de VT y el ajuste al ancho de terminal. En CI la salida no es un TTY.
  - La edición real del rc. En este Mac `~/.local/bin` ya estaba en el PATH, así que solo se ha probado en tests unitarios.

## 2026-12-13: Hitos 0 a 4, freesize v0.1.0 funcional en macOS, Linux y Windows

Decisiones (acordadas con el usuario en el plan):
- Solo librería estándar, Python 3.9+. Sin dependencias, para que en el Windows del trabajo baste con clonar y ejecutar `install.py`.
- Por defecto solo discos reales. Con `--all` se ve todo, incluidas las unidades de red. La unidad actual siempre aparece y siempre va primera.
- La v1 lleva colores, barra de uso y desinstalador. No lleva JSON.
- En Windows se usa un `freesize.cmd` en el `Path` de usuario en vez de asociar `.py` y tocar `PATHEXT`. `.cmd` ya está en `PATHEXT`, funciona en PowerShell y cmd y no toca asociaciones del sistema. El `.cmd` se escribe en la página de códigos OEM, por las rutas con "ñ".

Implementado:
- Hito 0: paquete `freesize/`, `pyproject.toml` (metadatos y ruff) y `tests/`.
- Hito 1: backends de macOS (`mount`), Linux (`/proc/self/mounts`) y Windows (`ctypes`), detección de la unidad actual, `core.collect()` y la CLI (`--all`, `--version`).
- Hito 2: tabla Unicode con vuelta a ASCII, barra de uso, colores por umbral (75 % y 90 %), `--no-color`, `NO_COLOR` y VT en Windows.
- Hito 3: `install.py` con instalación y desinstalación por usuario en los tres sistemas, y edición del PATH idempotente (bloque marcado en el rc, `HKCU\Environment` en Windows).
- Hito 4 (parcial): CI de GitHub Actions (ubuntu, macos y windows, con Python 3.9 y 3.x), `README.md` y `CLAUDE.md` con los comandos y la arquitectura reales.

Verificación:
- 59 tests de unittest en verde con Python 3.15 y 3.9 (`/usr/bin/python3`) en este Mac. `ruff check` y `ruff format --check` limpios.
- `python3 -m freesize` en este Mac:
  - Muestra `/` (Macintosh HD) primero y `/Volumes/Ext1Tb` después, sin `/System/Volumes/*`.
  - Las cifras coinciden con `shutil.disk_usage`.
  - Desde `/Volumes/Ext1Tb` la primera fila pasa a ser Ext1Tb.
  - `NO_COLOR` y los pipes quitan los colores, y con 80 columnas desaparece la barra.
- Instalación real en este Mac: `install.py`, `freesize` desde `/tmp` en un zsh nuevo y `install.py --uninstall`. No quedan ficheros y `~/.zshrc` no cambió (`~/.local/bin` ya estaba en el PATH).
- CI en verde (run 49114217592). En Windows instala, ejecuta `freesize` desde PowerShell y cmd resolviéndolo por PATH y PATHEXT, comprueba el `Path` de usuario en el registro y desinstala sin dejar restos.

Incidencias resueltas por el camino:
- Ubuntu 26.04 no tiene Python 3.9 en setup-python, así que se excluyó de la matriz. El 3.9 se cubre en macOS y Windows.
- Dos tests asumían separadores POSIX y fallaban en Windows. `rc_files` usa ahora `posixpath` y los tests que solo tienen sentido en POSIX se saltan en Windows.

Pendiente: merge a `main` (requiere aprobación), etiqueta `v0.1.0` y prueba en el Windows del trabajo (ver `TODO.md`).

## 2026-12-13: Inicialización del repositorio

- Creada la rama `feature/project-init` desde `main`.
- Añadido `CLAUDE.md` con el estado actual, los requisitos del producto, los mecanismos de instalación sugeridos y las decisiones de diseño abiertas.
- Creados `TODO.md` (cola de trabajo) y este `avances.md`.
- No hay código todavía. Verificación: revisión de los ficheros creados, ausencia de guiones largos (U+2014) y estado de la rama con `git status`.
