# Desarrollo y producción: Nginx y Certbot

## Alcance y archivos

Implementación en feature/nginx-certbot desde ac042fb. main conserva su commit
0edee63; no se realizó push, PR o merge. No se cambiaron modelos, migraciones,
reglas comerciales, usuarios, roles o permisos. La EC2 no se operó desde esta sesión.

| Grupo | Archivos creados o modificados |
|---|---|
| Orquestación | docker-compose.yml y docker-compose.prod.yml |
| Proxy | nginx/nginx.conf y nginx/nginx.prod.conf |
| Flask | Dockerfile, Dockerfile.prod, requirements.txt, app/config.py y app/__init__.py |
| Django | Dockerfile, Dockerfile.prod, requirements.txt, config/settings.py y config/settings_prod.py |
| React | Dockerfile.prod, nginx.conf, vite.config.js y .dockerignore en frontend |
| Entornos | .env.example, .env.prod.example, .gitignore y .dockerignore |
| Documentación | README.md y este informe |

Gunicorn==27.0.1 es la única dependencia añadida. Se conservaron PostgreSQL
16.11-alpine, Python 3.12.12 y Node 22.22.0. Nginx utiliza 1.30.9-alpine.

El frontend de producción usa un build npm ci/npm run build y un servidor estático
interno, sin puertos publicados. Su pequeña configuración frontend/nginx.conf
solo sirve assets y el fallback React Router. El proxy principal tiene una
configuración por entorno, montada en solo lectura. Certbot queda exclusivamente
en Ubuntu y monta sus certificados completos en el proxy de producción.

## Comprobaciones ejecutadas

Se conservaron los datos/volumen de desarrollo. Para producción se utilizó un
proyecto Docker temporal optica-rio-check, base optica_check, credenciales
aleatorias, puertos loopback 18080/18443 y un certificado autofirmado de un día.
Se utilizaron los mismos datos públicos Auth0 del .env existente. No se emitió
un certificado real ni se inventaron credenciales del proveedor.

| Comando o comprobación | Resultado real |
|---|---|
| docker compose config --quiet y up --build -d --wait | Desarrollo válido; cinco servicios persistentes saludables y migrate terminado |
| Compose producción config --quiet y build, con entorno temporal | Configuración válida e imágenes construidas |
| Arranque local de producción | Cinco servicios persistentes saludables; migrate terminó correctamente |
| nginx -t en desarrollo y producción | Configuraciones válidas |
| pytest tests/test_auth.py de Flask | 34 passed, 1.45 s |
| pytest tests/test_auth.py de Django | 35 passed, 2.85 s |
| tests/integration/test_shared_token.py | 1 passed, 4.59 s; mismo JWT validado y misma identidad en ambos backends |
| Comprobaciones HTTPS temporales | 7 OK, última ejecución 0.188 s |
| Vite a través del proxy | WebSocket 101 y evento HMR recibido tras editar un módulo temporal |
| Recarga backend | Ambos logs confirmaron recarga al actualizar solo el mtime de sus módulos de salud |
| Persistencia PostgreSQL | 31 filas content.django_migrations antes y después de recrear su contenedor de prueba |
| Gunicorn | Master y dos workers por backend, threads=2, timeout=120 y UID 10001 |
| manage.py migrate --check | Sin migraciones pendientes |
| manage.py makemigrations --check --dry-run | No changes detected |
| collectstatic | 163 archivos copiados al volumen de estáticos |
| manage.py check --deploy | Sin errores; advertencias HSTS W005 y W021 |
| bash -n de los bloques nuevos del README | Sintaxis válida; no implica ejecución en Ubuntu |
| Revisión de secretos y git check-ignore | Sin valores privados en los 24 archivos; env, PEM, KEY y PPK excluidos |

Total de pruebas automatizadas distintas ejecutadas: **77** (34 + 35 + 1 + 7).
No se suman las repeticiones ni se presentan como ejecutadas las suites completas
de negocio o Vitest. React se verificó mediante el build de producción y por HTTP.

Los siete casos HTTPS verificaron React compilado/ruta profunda y sus dos URLs API,
redirección HTTP, salud PostgreSQL en ambas API, paso de Authorization y errores 401,
CORS permitido/rechazado, Django Admin/estáticos/cookie Secure y reemplazo de un
X-Forwarded-Proto no confiable. Se verificaron los nombres/SNI con la CA local
explícita, sin desactivar validación TLS. Los archivos del ensayo emularon los
enlaces live → archive de Certbot, montando todo el directorio de certificados.

Los comandos normales y los pasos exactos de EC2 se encuentran en README.md. Para
las suites existentes se ejecutaron:

```bash
docker compose exec -T flask pytest tests/test_auth.py -q -p no:cacheprovider
docker compose exec -T django pytest tests/test_auth.py -q -p no:cacheprovider
docker compose run --rm --no-deps --volume "${PWD}:/workspace:ro" --env PYTHONPATH=/workspace/backend-flask:/workspace/backend-django:/workspace --env DJANGO_SETTINGS_MODULE=config.settings django sh -c "pip install --no-cache-dir -q -r /workspace/tests/integration/requirements.txt && python -m pytest -c /workspace/backend-django/pytest.ini /workspace/tests/integration/test_shared_token.py -q -p no:cacheprovider"
```

## Problemas encontrados

- Windows impidió publicar 8080. Se comprobó disponibilidad y se utilizó 8088;
  se actualizaron CORS, CSRF, plantilla y documentación. Producción conserva 80/443.
- La primera consulta manual de persistencia omitía el esquema content y falló;
  se corrigió la consulta, sin cambiar configuración ni datos de aplicación.
- La primera petición HTTP desde Windows agotó su espera. Se repitió usando IPv4
  local, conexión directa sin proxy del sistema y tiempo límite; las comprobaciones
  HTTP/WebSocket funcionaron.
- Bash no pudo iniciarse dentro del sandbox de Windows para revisar el README.
  Se repitió fuera del sandbox y la comprobación de sintaxis terminó correctamente.
- El build React conserva una advertencia de chunk mayor de 500 kB. No se realizó
  una refactorización general para dividirlo.
- No se activaron HSTS includeSubDomains/preload: solo se administran tres nombres
  dentro de DuckDNS, sin declarar control sobre el dominio compartido completo.

## Criterios y pendientes

Están preparados ambos Compose con seis servicios, Nginx contenerizado, desarrollo
con recarga, producción con Gunicorn/React estático, migración exclusiva Django,
persistencia, logs, healthchecks, restart policies de producción y variables por
entorno. Solo Nginx publica puertos en producción; los bind mounts de ese entorno
son únicamente configuración Nginx y certificados, además del volumen de estáticos.

El README documenta Certbot standalone en Ubuntu antes de iniciar Nginx, un solo
certificado para los tres nombres, renovación con hooks de parada/reanudación del
proxy y recarga. No hay servicio Certbot, generación masiva automática ni backups.

Falta ejecutar sobre EC2: instalar/configurar Docker y Certbot, comprobar swap/DNS,
emitir HTTPS real, comprobar renovación y sus hooks, autorizar la URL de la SPA en
Auth0 y probar login real Google/GitHub/contraseña. La autenticación compartida se
verificó mediante JWT/JWKS de pruebas, no contra cuentas reales en la nueva URL.

No existe un generador masivo en el repositorio: no se inventó un comando ni se
implementó fuera de alcance. El comando associate-demo-customer existente sí está
documentado. La generación de 100.000 registros requiere otro incremento.

Los scripts, claves, entorno y volúmenes temporales de verificación se retiran al
terminar; el Compose de desarrollo queda encendido para revisión.
