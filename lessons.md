# Lecciones aprendidas

## 2026-12-13: aserciones de rutas en tests multiplataforma

- Qué pasó: dos tests daban por hecho separadores POSIX (`os.path.join` en `rc_files`, un symlink a `/`). Pasaban en el Mac y fallaron en el runner de Windows, lo que costó dos vueltas de CI.
- Lección: antes de dar por buenos los tests que comparan rutas, pasar la CI de Windows. Las funciones que solo aplican a POSIX usan `posixpath`, y los tests que solo tienen sentido en un sistema llevan `skipIf`.
- Relacionado: con `ctypes`, declarar `argtypes` y usar tipos del tamaño de un puntero (`c_size_t` para `DWORD_PTR`). Un desbordamiento pequeño no hace fallar la CI, pero corrompe memoria en el equipo real.
