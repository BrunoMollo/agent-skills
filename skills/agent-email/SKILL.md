---
name: agent-email
description: >-
  Usar siempre al redactar y enviar un correo electrónico (Gmail / MCP).
  Aplica la skill $unslop al redactar, agrega el footer sutil estándar con
  aclaración de agente, modelo, nivel de razonamiento y thread de T3 Code,
  y devuelve el link directo al mail enviado.
---

# Envío de mails por agente

Siempre que envíes un correo electrónico:

## 1. Redacción con `$unslop`

- Leer y aplicar la skill `$unslop` al redactar asunto y cuerpo del mail para evitar texto robótico o relleno típico de IA.
- Enviar en formato HTML (`body_format: "html"`).

## 2. Obtener metadata del agente

1. Para obtener el `threadId` de T3 Code, leer directamente la variable de entorno `$T3CODE_THREAD_ID` (ej. `echo "$T3CODE_THREAD_ID"`). **No correr `env | grep -i t3`**, ya que imprime todo el `PATH` y desperdicia tokens.
2. Si además necesitás consultar el modelo activo o el nivel de razonamiento (o `$T3CODE_THREAD_ID` no está definida) y `t3_thread_configure` está disponible, llamarla sin `threadId`.
3. Usar el **nombre legible del modelo** y su nivel de razonamiento (por ejemplo, `Gemini 4 Neon (razonamiento: Low)`).

## 3. Footer obligatorio

Agregar al final del cuerpo HTML un pie de página sutil:

```html
<div style="margin-top:24px;padding-top:12px;border-top:1px solid #e5e7eb;font-size:11px;line-height:1.5;color:#6b7280;font-family:sans-serif;">
  Enviado automáticamente por un agente de IA · Modelo: <Nombre legible del modelo> (razonamiento: <Nivel>) · T3 Code Thread: <code><threadId></code>
</div>
```

Si no estás corriendo dentro de T3 Code (no hay `threadId`), omitir el segmento del thread:

```html
<div style="margin-top:24px;padding-top:12px;border-top:1px solid #e5e7eb;font-size:11px;line-height:1.5;color:#6b7280;font-family:sans-serif;">
  Enviado automáticamente por un agente de IA · Modelo: <Nombre legible del modelo> (razonamiento: <Nivel>)
</div>
```

## 4. Link al mail enviado

Tras enviar el correo, incluir siempre en la respuesta al usuario el link directo usando el `Message ID` devuelto por la herramienta:

```
https://mail.google.com/mail/u/0/#sent/<message_id>
```
