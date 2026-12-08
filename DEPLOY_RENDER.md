# Desplegar MiMultimedia en Render (plan gratuito)

Guía para publicar la aplicación en <https://render.com> desde cero.
Tiempo estimado: **10–15 minutos**.

> El plan gratuito de Render es ideal para **probar** la app con URL pública,
> pero ten presente sus dos limitaciones antes de empezar:
>
> 1. **Datos efímeros**: la base de datos SQLite y las carátulas se **reinician**
>    con cada despliegue nuevo (y tras reinicios del servicio). Perfecto para
>    pruebas; no metas datos que quieras conservar.
> 2. **Se duerme** a los 15 minutos sin visitas; el primer acceso posterior
>    tarda ~1 minuto en despertar.
>
> Tus datos locales (en `db.sqlite3`) **no se suben nunca**: no están en el
> repositorio (están en `.gitignore`). La instancia de Render empieza con su
> propia base de datos vacía.

---

## 1. Subir el proyecto a GitHub

Render despliega desde un repositorio de GitHub.

1. En <https://github.com> crea un repositorio nuevo, p. ej. `MiMultimedia`
   (público o privado, ambos valen para Render).

2. En la carpeta del proyecto (el repositorio Git ya está inicializado y con
   su primer commit):

   ```bash
   git remote add origin https://github.com/TU-USUARIO/MiMultimedia.git
   git push -u origin main
   ```

   Si tu repo de GitHub se llama "main" de otra forma, ajusta el nombre.

## 2. Crear el servicio en Render

1. Crea una cuenta en <https://dashboard.render.com> ("Get Started for
   Free") — conviene **registrarse con GitHub** para que vea tus repos.

2. En el panel, **New → Blueprint**.

3. Elige tu cuenta de GitHub y autoriza, luego selecciona el repositorio
   `MiMultimedia`.

4. Render leerá el archivo `render.yaml` del proyecto y solo te pedirá los
   dos valores sin rellenar:

   | Variable | Qué poner |
   |---|---|
   | `TMDB_API_KEY` | Tu clave de TMDB (puedes dejarla vacía si aún no la tienes) |
   | `DJANGO_SUPERUSER_PASSWORD` | La contraseña que quieres para el usuario `admin` |

5. Pulsa **Apply** y espera el primer despliegue (2–3 minutos). Verás el log
   en vivo: instalación de requisitos, migraciones, collectstatic…

6. Al terminar, arriba tendrás tu URL pública:
   **https://mimultimedia.onrender.com** (o similar).

## 3. Primera prueba

1. Abre la URL → verás la portada de MiMultimedia.

2. Entra en `https://tu-app.onrender.com/admin/` con:
   - usuario: `admin`
   - contraseña: la que pusiste en `DJANGO_SUPERUSER_PASSWORD`

   *(El usuario se crea automáticamente en cada despliegue si no existe.)*

3. Crea un disco de prueba, añade una película a mano… Si pusiste la clave
   de TMDB, prueba también el asistente "Añadir desde internet".

## 4. Hacer cambios y redesplegar

```bash
git add ... && git commit -m "cambio"
git push
```

Render redespliega **automáticamente** al hacer push. Recuerda: el
reinicio de datos (limitación 1 de arriba).

## Problemas frecuentes

| Síntoma | Causa/solución |
|---|---|
| 502 / "está tardando" justo tras abrir | El servicio estaba dormido: espera ~1 min y recarga |
| Error CSRF al entrar en admin | Añade en Render (Environment) `CSRF_TRUSTED_ORIGINS=https://tu-app.onrender.com` y guarda para redesplegar |
| Búsqueda TMDB falla | Revisa que `TMDB_API_KEY` esté bien escrita en Environment (sin espacios) |
| Faltan las carátulas de fichas viejas | Normal tras un reinicio de datos: pulsa "Sincronizar con TMDB" en la ficha o vuelve a añadirlas |

## Probar localmente "en modo producción" (opcional)

Para ver cómo se comportará en el servidor antes de subirlo:

```bash
DEBUG=false .venv/bin/python manage.py migrate --noinput
DEBUG=false .venv/bin/python manage.py collectstatic --noinput
DEBUG=false .venv/bin/python manage.py runserver
```

(`DEBUG=false` en la línea de mandaos tiene prioridad sobre el `.env`, así
que tu configuración local no se toca.)

## Aviso de seguridad

Al ser una URL pública, **cualquiera que la conozca puede ver y editar tu
catálogo** (las vistas no piden login; solo el admin). Para pruebas está
bien, pero:

- no la publiques ni dejes datos personales en esa instancia;
- si quisieras protegerla, se puede añadir `LOGIN_REQUIRED` global (me lo
  pides y lo preparo en un momento).

## El futuro

Si en algún momento quieres una instancia permanente de verdad (datos que
sobreviven), las rutas son: disco persistente de Render (de pago), mover la
base a su Postgres gratuito, o la VM gratuita de Oracle Cloud — el proyecto
ya está casi preparado para cualquiera de las tres.
