# Asociar clientes de demostración

Este procedimiento utiliza exclusivamente cuentas previamente configuradas en Auth0.
No crea cuentas, roles, permisos ni asociaciones por coincidencia de correo.
No requiere Management API, secretos adicionales ni archivos de identidades versionados.

1. Verificar manualmente en Auth0 el sub exacto de dos identidades CUSTOMER ya
   confirmadas y sus permisos existentes read:own-prescriptions, read:own-orders y
   create:own-orders. Usar las conexiones Google/GitHub/usuario-contraseña existentes.
   No inferir una identidad desde el correo: dos conexiones pueden tener sub diferentes.
2. Iniciar sesión con cada cuenta en la aplicación, para que /auth/me sincronice el
   usuario local existente. Comprobar el acceso compartido a Flask/Django con el
   mismo Access Token. No guardar tokens ni contraseñas en el repositorio.
3. El personal autorizado registra o identifica los dos clientes comerciales mediante
   el módulo de Clientes. Confirmar explícitamente qué ID corresponde a cada sub.
4. Ejecutar los comandos siguientes sustituyendo todos los marcadores por los
   valores confirmados; las comillas preservan el carácter | en PowerShell:

```powershell
docker compose exec -T flask flask --app wsgi:app associate-demo-customer --customer-id '<ID_CLIENTE_1>' --auth0-sub '<SUB_CONFIRMADO_1>'
docker compose exec -T flask flask --app wsgi:app associate-demo-customer --customer-id '<ID_CLIENTE_2>' --auth0-sub '<SUB_CONFIRMADO_2>'
```

El comando pertenece a Flask CLI; es un adaptador de inicialización, no un endpoint
ni una interfaz de vinculación. El servicio usa db.session.begin; el repositorio bloquea el usuario
y el cliente. Solo actualiza customers.user_id; no crea usuarios ni clientes.
La misma asociación se puede ejecutar otra vez. Identidad sin sincronizar, cliente
inexistente o asociación diferente producen error, sin reemplazos silenciosos.
La unicidad existente impide asociar una identidad a dos clientes comerciales.

5. Con la primera identidad, consultar sus graduaciones/pedidos y enviar una solicitud.
   Con la segunda, comprobar que sus listas no incluyen esos recursos y que introducir
   sus IDs responde 404. Sin asociación se obtiene 403; sin token, 401. Ningún cliente
   puede usar endpoints administrativos con solo permisos propios.
6. Con personal autorizado, revisar/aceptar/rechazar desde Pedidos. Revisar descuentos
   únicamente con los permisos existentes y confirmar que el cliente ve el resultado.

La implementación se probó con dos sub controlados y JWT/JWKS locales, rol CUSTOMER,
en bases/transacciones de pruebas. No se crearon cuentas reales. La ejecución sobre
la base principal queda pendiente de recibir los dos sub y los ID confirmados; no
se sustituyeron con valores ficticios ni se modificó la configuración externa.
