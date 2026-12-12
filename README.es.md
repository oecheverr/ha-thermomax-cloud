# Thermomax Cloud para Home Assistant (aerotermia Kosner)

[Read in English](README.md)

Enciende y apaga la **calefacción** de una aerotermia que controlas con la app
**Thermomax** (por ejemplo, las aerotermias **Kosner** que se venden en España)
desde Home Assistant.

> **No es oficial.** Este proyecto no lo hace, ni lo mantiene, ni lo respalda
> Thermomax, Kosner ni ninguna empresa relacionada. Usa la **API de la nube de la
> app Thermomax, que no está documentada** y puede cambiar o dejar de funcionar en
> cualquier momento. Usar programas no oficiales puede ir contra las condiciones de
> uso de la app, y el proveedor podría limitar o cerrar tu cuenta. **Úsalo bajo tu
> propia responsabilidad.**

## Qué hace

- Añade un interruptor por aerotermia: **Calefacción**.
  - Encendido: enciende la calefacción (vuelve a poner las zonas que tenías: zona 1, zona 2 o las dos).
  - Apagado: apaga la calefacción.
- **No toca la máquina ni el agua caliente.**
- Atributos extra: valor de la calefacción (`heating_value`), máquina encendida (`unit_on`) y modo (`mode`).
- Lee el estado de la nube cada 60 segundos.

Uso típico: una automatización que enciende la calefacción cuando el termostato de
casa pide calor y la apaga cuando deja de pedirlo.

## Qué necesitas

- Una aerotermia que funcione con la app **Thermomax** (en Android,
  `com.dotels.overseas.smart`) y que salga conectada en la app.
- La cuenta (correo o teléfono) y la contraseña de la app.
- Home Assistant 2024.11 o posterior, con internet.

## Instalación

### Home Assistant 2026.11 o posterior (Marketplace)

1. Ve a **Ajustes → Marketplace**.
2. Arriba a la derecha: **Añadir desde enlace**.
3. Enlace de GitHub: `oecheverr/ha-thermomax-cloud` → **Añadir**. Si te lo pide, conecta
   una cuenta de GitHub (es gratis y no da acceso a nada privado) y elige el tipo **Integración**.
4. Abre **Thermomax Cloud** e instálala.
5. Reinicia Home Assistant.

### Versiones anteriores, con HACS

HACS era la "tienda" de añadidos de Home Assistant antes del Marketplace.

1. En Home Assistant abre **HACS**.
2. Menú (tres puntos, arriba a la derecha) → **Repositorios personalizados**.
3. Repositorio: `https://github.com/oecheverr/ha-thermomax-cloud`, tipo **Integración** → **Añadir**.
4. Busca **Thermomax Cloud**, ábrelo y pulsa **Descargar**.
5. Reinicia Home Assistant.

### A mano

1. Descarga este repositorio (botón verde **Code** → **Download ZIP**).
2. Copia la carpeta `custom_components/thermomax_cloud` dentro de la carpeta
   `custom_components` de tu configuración de Home Assistant (créala si no existe).
3. Reinicia Home Assistant.

## Alta

1. **Ajustes → Dispositivos y servicios → Añadir integración → Thermomax Cloud**.
2. Escribe la cuenta y la contraseña de la app Thermomax. La contraseña se guarda
   cifrada, igual que la manda la app, nunca en claro.
3. Elige tu aerotermia en la lista.

### Mi aerotermia no sale en la lista

Puede pasar si la aerotermia está en una casa que **otra persona te ha compartido**
(en la app sale como "Joined"), o si en la lista aparece un **alta antigua** de la
misma aerotermia que ya no sirve. Entonces elige **Otro: escribir la clave** y pon
la **clave de 12 caracteres del módulo WiFi** de la aerotermia (letras y números,
sin los dos puntos).

Dónde encontrarla:
- Normalmente es la **dirección MAC del módulo WiFi** sin los dos puntos. La ves
  en la lista de aparatos conectados de tu router.
- También puede salir en la información del equipo dentro de la app Thermomax.

Si en la lista salen dos aerotermias y al encender o apagar da un error de "sin
permiso" (无权限控制该设备), seguramente elegiste el alta antigua: borra la
integración y vuelve a añadirla usando la clave.

## Limitaciones

- Solo por la nube: si se cae internet o la nube de Thermomax, no funciona.
- Solo enciende y apaga la calefacción. Nada de temperaturas, modos ni agua caliente (de momento).
- Si reinicias Home Assistant con la calefacción apagada, "Encender" pone la zona 1
  hasta que vea qué zonas usas.
- Probado en una instalación Kosner. Otros modelos que usen la app Thermomax pueden
  ir distinto: abre una incidencia ("issue") si es tu caso.
- No bajes el tiempo entre consultas: saturar la nube no es justo para el proveedor
  y es la mejor forma de que te bloqueen la cuenta.

## Si algo falla

Activa el registro detallado añadiendo esto a `configuration.yaml`:

```yaml
logger:
  logs:
    custom_components.thermomax_cloud: debug
```

Si abres una incidencia, **quita del registro tu cuenta, los identificadores del
equipo y los nombres de tus casas**.

## Privacidad

La integración solo habla con la nube de Thermomax (`www.thermomax-hp.com`), el
mismo servidor que usa la app. No manda nada a ningún otro sitio.

## Licencia

[MIT](LICENSE). Thermomax y Kosner son marcas de sus dueños y aquí solo se nombran
para explicar con qué funciona.
