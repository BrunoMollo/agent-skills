---
name: security-dependency-update
description: >-
  Usar siempre que se actualice una dependencia o paquete por motivos de seguridad
  (npm audit, CVE, GHSA, vulnerabilidades transitivas o major bumps de seguridad).
  Exige revisar y adjuntar la documentación oficial de migración, mapear los flujos
  afectados en la aplicación, capturar evidencia visual de antes y después con
  agent-browser sobre las áreas afectadas y verificar el comportamiento con tinker.
---

# Actualización de dependencias por seguridad

Procedimiento estándar para actualizar paquetes por vulnerabilidades de seguridad (directas o transitivas) asegurando trazabilidad técnica, cero regresiones funcionales y evidencia verificable en la Pull Request.

## 1. Revisar documentación oficial de migración (antes de editar)

Antes de actualizar la versión del paquete, investigar y verificar la documentación oficial de la librería entre la versión instalada y la versión destino:

1. Consultar **Release notes**, **`CHANGELOG.md`**, **guía de migración oficial** y el diff de versiones (`compare/vX...vY`) en el repositorio oficial.
2. Verificar explícitamente:
   - **Breaking changes de API pública** (firmas, retornos, errores, defaults, formatos).
   - **Breaking changes de entorno o packaging** (versión mínima de Node.js en `engines`, `peerDependencies`, cambio de binarios nativos o toolchain como `node-pre-gyp` → `node-gyp-build`, compatibilidad con CI/Docker/deploy).
   - **Compatibilidad de tipos** (`@types/<paquete>` o tipos embebidos).
3. Validar que los links a la documentación oficial respondan `HTTP 200` y documentar en la PR una tabla comparativa con cada cambio relevante, si es *breaking change* y **si impacta o no en este proyecto** (justificando con archivos concretos del repo como `.node-version`, `.github/workflows/*`, etc.).

## 2. Identificar áreas de funcionalidad afectadas

Mapear todos los puntos del repositorio que usan la librería (directa o indirectamente):

1. Buscar todas las importaciones y usos en `src/`, scripts, seeds, tests y workflows de CI/deploy.
2. Clasificar los flujos afectados en:
   - **Flujos interactivos en UI** (pantallas, formularios, acciones del usuario).
   - **Servicios de backend / lógica interna** (jobs, integraciones, helpers).
   - **Scripts operativos y tests** (seeds, `tinker`, suites de Vitest/Playwright).
3. Listar explícitamente estas áreas afectadas en la descripción de la PR.

## 3. Evidencia de antes y después sobre el área afectada

Demostrar que el camino feliz de las áreas funcionales afectadas sigue funcionando igual tras el update:

1. **Antes de aplicar el update** (o desde la rama base), capturar con `agent-browser` el camino feliz de los flujos de UI afectados usando los mismos datos, ruta y viewport.
2. **Después de aplicar el update**, repetir exactamente el mismo flujo con los mismos datos y capturar el resultado.
3. Seguir la skill `pr-visual-evidence` para la captura y subida a GitHub (video `.mp4` para flujos interactivos o capturas `.png` apiladas una debajo de la otra).
4. Si la librería no tiene ningún flujo visible en UI, indicarlo explícitamente en la PR y respaldar con las verificaciones de backend/`tinker` y tests automatizados.
5. No es necesario grabar la terminal en video/GIF; para pruebas de consola alcanza con el resumen verificable de los comandos y resultados.

## 4. Verificaciones con `tinker` y validaciones del proyecto

1. **Pruebas funcionales con `tinker`** (cuando el repositorio disponga de `npm run tinker`):
   - Ejercitar los servicios reales que consumen la librería actualizada cubriendo el **camino feliz** y al menos un **caso de error / borde**.
   - Si la prueba crea registros temporales en la base de datos local, **eliminarlos al finalizar** para dejar la DB limpia.
2. **Validación de la vulnerabilidad y del árbol de dependencias:**
   - Confirmar que el paquete o cadena vulnerable fue eliminado o actualizado (`npm ls <paquete>`, `npm audit`).
   - Validar instalación limpia (`npm ci`).
3. **Checks del repositorio:**
   - Ejecutar `npm run format:check`, `npm run lint`, `npm run check` y los tests automatizados relacionados al área afectada.

## 5. Estructura obligatoria en la Pull Request

Incluir las siguientes secciones en el cuerpo de la PR (cerrando con la firma de `agent-github-signature`):

```markdown
## Resumen
- Paquete actualizado (`<pkg>`: `<old>` → `<new>`) y vulnerabilidad resuelta (CVE/GHSA).

## Documentación oficial y análisis de impacto (`<old>` → `<new>`)
- Enlaces oficiales verificados (Release notes, CHANGELOG, guía de migración / diff).

| Cambio en `<pkg>@<new>` | ¿Es breaking change? | Impacto en el proyecto |
| --- | --- | --- |
| ... | Sí / No | Sin impacto / Requiere ajuste (motivo concreto) |

## Flujos afectados en la aplicación
1. **UI:** ...
2. **Backend / Scripts / Tests:** ...

## Evidencia visual (antes y después)
#### Antes
...
#### Después
...

## Validaciones ejecutadas (incluyendo `tinker`)
- `npm ls <paquete-vulnerable>` → ...
- `npm ci`, `npm run format:check`, `npm run lint`, `npm run check` → OK
- `npm run tinker` → resumen de los casos probados (éxito, error y limpieza)
- Tests relevantes → resultado
```
