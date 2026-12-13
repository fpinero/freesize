# TODO

Cola de trabajo pendiente. Al completar y verificar una tarea, se elimina de aquí y se registra en `avances.md`.

## Próximas tareas

1. Redactar el plan de implementación de `freesize` (estructura del código, detección de SO, formato de tabla, instalador) y validarlo con el usuario.
2. Decidir cómo enumerar los volúmenes montados:
   - Opción A: dependencia `psutil` (`disk_partitions` + `disk_usage`).
   - Opción B: solo librería estándar, con código por SO (`/proc/mounts` en Linux, `mount`/`getmntinfo` en macOS, `GetLogicalDriveStringsW` vía `ctypes` en Windows) y `shutil.disk_usage` para los tamaños.
   - La elección determina si la instalación puede limitarse a añadir el script al `PATH`.
3. Decidir qué hace el instalador cuando el equipo no tiene Python instalado.
4. Decidir si se ocultan volúmenes de sistema y pseudo-sistemas de ficheros (tmpfs, devfs, loops de snap, volúmenes APFS de sistema/VM en macOS).
5. Definir la versión mínima de Python soportada.
6. Implementar el comando `freesize` (unidad actual siempre en primera fila).
7. Implementar el instalador para Linux/macOS (shebang + `PATH`) y Windows (asociación de archivos + `PATHEXT`, o la alternativa que se elija en el plan).
8. Añadir tests y comandos de lint, y documentarlos en `CLAUDE.md` y `README.md`.
