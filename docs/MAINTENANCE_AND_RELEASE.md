# Mantenimiento y publicación de YOM DENTAL

## Punto de entrada y versión

- Aplicación Windows: `desktop/yornis_desktop_v01592.py`.
- Versión de esta línea de trabajo: `0.16.10`.
- Motor cefalométrico: `desktop/classic_engine.py` (Python legible; no ejecutar código comprimido).
- Instalador activo: `desktop/Yornis_v01592.iss`.
- Flujo de compilación: `.github/workflows/build-yornis-v01592.yml`.

Los módulos con sufijos históricos se mantienen mientras formen parte de la cadena de compatibilidad/importación. No eliminar módulos versionados solo por su antigüedad: primero comprobar imports y pruebas. Los instaladores `.iss` antiguos y los recursos duplicados generados se retiraron del árbol activo; el historial Git conserva su procedencia.

## Recursos visuales y audio

Las fuentes originales están en `assets/bird-palettes/`:
- `icons/`: trece imágenes fuente de aves.
- `brand-logos/`: trece logotipos de paleta.
- `sounds/`: trece grabaciones originales.

El flujo de Windows elimina y vuelve a crear `desktop/assets/birds` y `desktop/assets/brand-logos` antes de copiar los recursos necesarios. No guardar fuentes únicas dentro de esas carpetas generadas. El modo fuente utiliza los recursos canónicos; PyInstaller recibe los recursos ya preparados.

## Ventanas y diálogos

`yornis_window_layout_v0170.py` centraliza ajuste al tamaño de pantalla, centrado respecto al propietario y registro de ventanas singleton. Referencias y Asistente reutilizan una ventana abierta en lugar de crear otra. Los atajos del lanzador se registran una sola vez; el checklist de investigación usa Ctrl+Shift+K para no competir con el Asistente (Ctrl+K).

Los cuadros nativos del sistema operativo pueden conservar el comportamiento de Windows; las ventanas Tk creadas por la aplicación pasan por la capa de geometría cuando declaran tamaño.

## Protección de investigación

La base activa permanece en el directorio local de datos de Yornis. Antes de una migración de esquema, la aplicación crea una instantánea SQLite consistente, valida `PRAGMA integrity_check` y conserva hasta diez instantáneas previas en `migration_backups/`. Si no puede proteger la base antes de una migración, debe detener el cambio en vez de continuar silenciosamente.

Los respaldos de investigación incluyen la base SQLite, los archivos del estudio, un manifiesto SHA-256 y una comprobación de integridad. La interfaz genera respaldos cifrados AES. La contraseña no se almacena en la aplicación: debe conservarse aparte para poder recuperar el respaldo.

## Trazabilidad de compilación

Cada compilación Windows escribe `desktop/build_info.json` y `BUILD_SOURCE_REF.txt` con versión, commit, referencia Git, ejecución y reintento del workflow. El manifiesto se incluye en el ejecutable, en el paquete de distribución y como `BUILD_INFO.json` independiente.

El workflow calcula SHA-256 para instalador, portable y manifiesto. La publicación de la versión `v0.16.10` se crea desde el commit exacto que disparó el build. Si la etiqueta ya existe y apunta a otro commit, la publicación debe detenerse; no se deben sobrescribir assets de una etiqueta antigua con un ejecutable de otro commit.

El instalador ofrece selección explícita de idioma inglés o español. La interfaz conserva su selector de idioma interno.

## Verificación mínima antes de publicar

1. Compilar todos los módulos Python.
2. Ejecutar `python -m unittest discover -s desktop/tests -p "test_*.py" -v`.
3. Verificar las 106 mediciones y 17 tablas de referencia.
4. Ejecutar las pruebas de calibración, identidad de radiografía y revisión de geometría.
5. Ejecutar smoke test de interfaz en HiDPI y pantallas pequeñas.
6. Compilar el instalador y probar el selector de idioma en Windows.
7. Verificar arranque sin conexión, artefactos y manifiesto SHA-256.
8. Comprobar que el tag de publicación apunta al mismo commit del manifiesto.

Las pruebas automatizadas no sustituyen la revisión visual manual de todos los diálogos en Windows ni la validación clínica independiente de las referencias y fórmulas.
