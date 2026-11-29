---
name: security-dependency-update
description: >-
  Usar en updates de dependencias por seguridad (npm audit, CVE, GHSA, transitivas o major bumps).
  Exige revisar documentación oficial de migración, mapear flujos afectados, subir evidencia antes y después con agent-browser y verificar con tinker.
---

# Actualización de dependencias por seguridad

## 1. Documentación oficial antes de editar

1. Revisar release notes, `CHANGELOG.md`, guía de migración y `compare` oficial entre versión actual y destino.
2. Verificar breaking changes de API, versión mínima de Node en `engines`, `peerDependencies`, `@types/*` y binarios nativos o empaquetado.
3. Comprobar que links oficiales devuelvan HTTP 200. Documentar en PR cada cambio relevante, si es breaking change y si impacta proyecto con evidencia del repo (`.node-version`, workflows CI/deploy).

## 2. Flujos afectados en la aplicación

Buscar usos directos e indirectos en `src/`, scripts, seeds, tests y workflows. Listar en PR cada flujo afectado: UI, backend, scripts y tests.

## 3. Evidencia antes y después

1. Capturar camino feliz de flujos UI afectados con `agent-browser` antes del update (o en rama base) y después del update. Usar mismos datos, ruta y viewport.
2. Seguir skill `pr-visual-evidence` para subir a GitHub (`.mp4` en flujos interactivos o `.png` apiladas).
3. Sin flujos UI afectados: aclararlo en PR y probar con `tinker` y tests que no haya breaking changes y que el cambio haya hecho efecto.

## 4. Verificaciones con tinker y checks

1. Si proyecto tiene `npm run tinker`, probar servicios reales que usan librería: camino feliz, caso de error y borrado de registros temporales en DB.
2. Verificar eliminación de cadena vulnerable (`npm ls <paquete>`, `npm audit`).
3. Ejecutar `npm ci`, `npm run format:check`, `npm run lint`, `npm run check` y tests relevantes.

## 5. Contenido obligatorio en la PR

Incluir: resumen (paquete, versiones, CVE/GHSA), tabla de cambios oficiales e impacto con links, lista de flujos afectados, evidencia visual antes y después, resumen de validaciones incluyendo `tinker`, y firma de `agent-github-signature`.
