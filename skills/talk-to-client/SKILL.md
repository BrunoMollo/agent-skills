---
name: talk-to-client
description: >-
  Usar al crear documentos, resúmenes de cambios o mensajes para el cliente final (Docs, .docx,
  etc.). Impone lenguaje no técnico, nombre de archivo limpio y formato de capturas bajo
  "Modificaciones hechas".
---

# Talk to Client

Reglas para cualquier documento o resumen dirigido al cliente final:

- **Cero tecnicismos:** no incluir nombres de archivos, funciones, clases CSS, rutas internas (`/ruta/...`), SQL, bases de datos, tests, repositorios, PRs ni issues. Hablar solo del beneficio visible y usar nombres amigables de pantallas.
- **Nombre de archivo limpio:** descriptivo del cambio (ej. `Resumen_Cambios_Redondeo.docx`), nunca con `PR_...` ni números de issue.
- **Estructura para resúmenes con capturas:**
  1. Título principal sobre la mejora + subtítulo del sistema.
  2. **Qué se mejoró:** un párrafo breve con el problema visible.
  3. **Resumen de cambios:** bullets cortos enfocados en el resultado para el usuario.
  4. Salto de línea + título grande **`Modificaciones hechas`** (tamaño título, negrita).
  5. Debajo, el texto: *"Adjuntamos a continuación las capturas de los lugares donde se hicieron las correcciones."* seguido de las imágenes.
  6. Al final del documento, incluir la **fecha de emisión** (ej. `Fecha de emisión: DD/MM/AAAA`).
- **Verificación:** al generar o editar `.docx`, revisar el texto extraído para confirmar que no quedó contenido viejo, duplicado ni tecnicismos.
