# Informe de auditoría de seguridad
## Biblioteca Aurora

Autora: Nerea Nogales Sanz
Proyecto: Práctica final de evaluación
Opción C: Biblioteca Aurora

## 1. Objetivo

El objetivo de esta auditoría es identificar las vulnerabilidades
del código original, analizar su impacto, aplicar correcciones
y comprobar el funcionamiento de las medidas de seguridad.

Todas las pruebas se han realizado en un entorno de laboratorio
virtualizado y segmentado mediante UTM.

## 2. Metodología

- Revisión manual del código fuente.
- Análisis de entradas y operaciones sensibles.
- Identificación de vulnerabilidades.
- Corrección del código.
- Pruebas manuales de seguridad.
- Pruebas unitarias y de integración.
- Control de versiones mediante Git.

## 3. Vulnerabilidades identificadas

### V01. Acceso a socios sin autenticación

Gravedad: Alta.
Localización: app.py, función socios().

El código original permitía consultar nombres y correos
electrónicos sin presentar credenciales.

Impacto: exposición de información personal.

Corrección: validación obligatoria del token de sesión
y restricción del origen de las peticiones.

Verificación: petición sin token rechazada con HTTP 401.
Prueba automatizada: test_socios_sin_token.
Commit: f373c29.

### V02. Contraseñas en texto plano

Gravedad: Alta.
Localización: app.py, login() y confirmar_reset().

Las contraseñas se comparaban y almacenaban directamente
sin aplicar funciones criptográficas.

Impacto: exposición de credenciales si se accede a la base
de datos.

Corrección: uso de generate_password_hash y
check_password_hash de Werkzeug con scrypt.

Verificación: test_password_hash y test_login_correcto.
Commit: f373c29.

### V03. Tokens de sesión inseguros

Gravedad: Alta.
Localización: app.py, login() y token_actual().

Los tokens originales se construían utilizando el identificador
y el correo electrónico del usuario. No existía una validación
real de la sesión en token_actual().

Impacto: posibilidad de suplantación si se confía en estos tokens.

Corrección: tokens aleatorios generados mediante secrets,
almacenamiento en Redis y caducidad de 3600 segundos.

Verificación: pruebas de token válido, inválido, ausente,
caducado y cierre de sesión.
Commit: f373c29.

### V04. Ausencia de protección contra fuerza bruta

Gravedad: Alta.
Localización: app.py, login().

No existía un límite de intentos de autenticación.

Impacto: posibilidad de realizar intentos repetidos
para descubrir contraseñas.

Corrección: limitación de cinco peticiones de login por IP
cada 900 segundos mediante Redis.

Verificación: respuesta HTTP 429 al superar el límite.
Pruebas: test_login_bloqueado y test_rate_limiting.
Commit: f373c29.

### V05. Acceso a préstamos sin autenticación

Gravedad: Alta.
Localización: app.py, prestamo() y vencidos().

Los préstamos podían consultarse sin una sesión válida.

Impacto: exposición de información de socios y préstamos.

Corrección: autenticación obligatoria y restricción de red.

Verificación: revisión del código corregido y pruebas
de integración de préstamos vencidos.
Pendiente: prueba negativa específica de ambos endpoints.
Commit: f373c29.

### V06. Deserialización insegura

Gravedad: Alta.
Localización: app.py, leer_preferencias().

El código original utilizaba pickle.loads sobre datos
recuperados desde Redis.

Impacto: posible ejecución de código si un atacante
consigue introducir datos serializados maliciosos en Redis.

Corrección: sustitución de Pickle por JSON y establecimiento
de una caducidad de 3600 segundos.

Verificación: test_preferencias_json y
test_preferencias_caducidad.

No se ha demostrado ejecución de código mediante Pickle.
Commit: f373c29.

### V07. Preferencias sin autorización

Gravedad: Alta.
Localización: app.py, preferencias() y leer_preferencias().

Era posible consultar y modificar preferencias sin autenticación.

Corrección: exigencia de una sesión válida.

Verificación: revisión del código corregido.

Limitación: un usuario autenticado todavía puede indicar
el correo de otro socio. Se recomienda definir y aplicar
permisos específicos sobre cada registro.

Estado: mitigación parcial.
Commit: f373c29.

### V08. SSRF

Gravedad: Alta.
Localización: app.py, importar_catalogo().

La URL recibida desde el usuario se utilizaba directamente
en requests.get().

Impacto: posibilidad de realizar peticiones desde el servidor
hacia recursos internos o externos no autorizados.

Corrección: lista de URLs permitidas, desactivación de
redirecciones, timeout y validación del rol bibliotecaria.

Verificación: URL interna rechazada con HTTP 400.
Pruebas: test_ssrf y test_rol_restringido.
Commit: f373c29.

### V09. Tokens de recuperación débiles

Gravedad: Alta.
Localización: app.py, pedir_reset().

Los códigos se generaban utilizando random.getrandbits(32)
y se almacenaban directamente en la base de datos.

Impacto: reducción de la seguridad del proceso de recuperación.

Corrección: generación criptográfica mediante secrets
y almacenamiento del hash SHA-256 del token.

Verificación: test_reset_token_hash.
Commit: f373c29.

### V10. Recuperación sin caducidad ni uso único

Gravedad: Alta.
Localización: app.py, confirmar_reset().

Los códigos originales no tenían caducidad comprobada
ni se eliminaban después de utilizarlos.

Corrección: caducidad de 15 minutos, consumo del token
mediante una transacción, eliminación de tokens anteriores,
hash de la nueva contraseña e invalidación de sesiones.

Verificación manual: recuperación válida, rechazo de
códigos incorrectos y rechazo de reutilización.
Commit: f373c29.

### V11. Manipulación de rutas de archivos

Gravedad: Alta.
Localización: app.py, subir_portada().

El nombre del archivo procedía de la cabecera
X-Nombre-Fichero y se utilizaba para construir la ruta
de escritura mediante os.path.join().

Impacto: posible escritura fuera de la ubicación prevista,
dependiendo de los permisos del proceso.

Corrección: generación de un nombre fijo a partir del
identificador numérico del socio y eliminación del uso
de la cabecera para determinar la ruta.

Verificación: revisión del código corregido.
Pendiente: prueba negativa específica de manipulación de ruta.
Commit: f373c29.

### V12. Subida insegura de archivos

Gravedad: Alta.
Localización: app.py, subir_portada().

No existía validación del contenido ni del tamaño.

Corrección: autenticación, rol bibliotecaria, comprobación
de la cabecera binaria JPEG y límite de 2 MiB.

Verificación: archivo inválido rechazado con HTTP 400
y archivo demasiado grande rechazado con HTTP 413.

Pruebas: test_archivo_invalido y test_archivo_grande.

Limitación: la cabecera JPEG no garantiza que toda la imagen
sea válida. El tamaño se comprueba después de leer el cuerpo.
Se recomienda validar la imagen completa y limitar el tamaño
antes de cargarla en memoria.
Commit: f373c29.

### V13. Modo debug activado

Gravedad: Media.
Localización: app.py, bloque principal.

El servidor Flask original utilizaba debug=True.

Impacto: exposición potencial de información interna
cuando se ejecuta directamente el servidor de desarrollo.

Corrección: debug=False y despliegue mediante Gunicorn.

Verificación: revisión del código y Dockerfile.
Commits: f373c29 y b24b7e8.

### V14. Ejecución insegura de código

Gravedad: Crítica.
Localización: scripts/informe_prestamos.py.

El script original utilizaba exec() para ejecutar
el contenido de extra.py desde una carpeta temporal
compartida con la aplicación.

Impacto: ejecución de código con los permisos del proceso
que ejecuta el informe.

Corrección: eliminación completa de la ejecución dinámica
y utilización de una consulta SQL fija.

Verificación: revisión del script corregido y generación
correcta del informe de préstamos vencidos.

No se ha demostrado ejecución maliciosa en el sistema.
Commit: 72d039f.

### V15. Tarea programada con privilegios excesivos

Gravedad: Alta.
Localización: configuración original de cron.

La arquitectura original contemplaba la ejecución
del script de informes como root.

Impacto: una vulnerabilidad en el script podría afectar
a todo el sistema.

Corrección: ejecución mediante el usuario dedicado
aurora-informes, sin necesidad de privilegios de root.

Verificación: configuración de cron, permisos del script
y registros de ejecución automática.
Commit del script: 72d039f.

### V16. Secretos escritos en el código

Gravedad: Alta.
Localización: config.py.

El archivo original contenía contraseñas de base de datos,
credenciales SMTP y la clave secreta de Flask.

Impacto: exposición de credenciales mediante acceso
al código fuente o al repositorio.

Corrección: variables de entorno, archivo .env protegido
y exclusión de archivos sensibles mediante .gitignore
y .dockerignore.

Verificación: revisión de config.py y permisos de .env.

Limitación: los secretos originales permanecen en el
historial heredado del repositorio. No deben reutilizarse
en el despliegue corregido.
Commits: eb4b5af y f373c29.

### V17. Carpeta compartida insegura

Gravedad: Alta.
Localización: config.py y script de informes.

La API y el script original compartían una carpeta
utilizada para subir archivos y cargar código adicional.

Impacto: combinación de vulnerabilidades de escritura
de archivos y ejecución de código con privilegios elevados.

Corrección: separación de directorios, eliminación de exec(),
usuario dedicado, permisos restrictivos y escritura
del CSV mediante un archivo temporal y os.replace().

Verificación: revisión de permisos, ejecución del cron
y generación correcta del CSV.
Commits: 72d039f y b24b7e8.

## 4. Medidas adicionales de seguridad

- Segmentación de las redes.
- Firewall con política restrictiva por defecto.
- API accesible únicamente desde los orígenes autorizados,
  salvo el endpoint de salud.
- Restricción de acceso a MariaDB y Redis.
- HTTPS mediante Nginx.
- Restricción del acceso SSH.
- Contenedor backend ejecutado sin privilegios de root.
- Eliminación de capacidades Linux innecesarias.
- Activación de no-new-privileges.
- Red interna de Docker para el servicio de correo.
- Protección de secretos y archivos sensibles.
- Registro y rotación de logs.

## 5. Resultados de las pruebas

Se ha utilizado Python 3.12.3 y pytest 9.2.0.

Resultados:

- Pruebas unitarias: 9 superadas.
- Pruebas de API: 13 superadas.
- Pruebas de recuperación: 6 superadas.
- Pruebas de integración: 6 superadas.
- Pruebas de reconexión: 3 superadas.
- Total: 37 pruebas superadas.
- Fallos: 0.
- Tiempo de ejecución registrado: 0,97 segundos.

Las pruebas de integración utilizan instancias aisladas
de MariaDB y Redis, independientes de los datos reales.

La evidencia se encuentra en:

evidencias/resultado_tests.txt

Commits: 2fa6d27 (suite inicial) y 461204d (validación All-in-One).

No se ha calculado un porcentaje de cobertura de código.
Las 37 pruebas no garantizan la ausencia de vulnerabilidades.

## 6. Control de versiones

eb4b5af - Protección de secretos.
f373c29 - Correcciones del backend y base de datos.
72d039f - Bastionado del script de informes.
b24b7e8 - Despliegue Docker seguro.
2fa6d27 - Suite de pruebas unitarias y de integración.
12060d6 - Bastionado de cron y Redis.

e9567dc - Reconexión automática a MariaDB y gestión de errores 503.

74514c4 - Panel de administración y gestión de errores.

461204d - Adaptación a All-in-One y validación de 37 pruebas.

Repositorio:

https://github.com/nereanogalessnz/findeval-biblioteca-aurora

## 7. Mejoras pendientes

- Validación completa de imágenes.
- Autorización individual sobre los registros de socios.
- Validación uniforme de las entradas JSON.
- Autenticación SSH exclusivamente mediante claves.
- Certificados TLS emitidos por una autoridad de confianza.
- Sistema de archivos del contenedor de solo lectura.
- Sustitución del correo de laboratorio por SMTP seguro.
- Mejora de la gestión de conexiones a la base de datos.
- Medición de cobertura y ampliación de pruebas negativas.
- Reescaneo final y comprobación de secretos antes de publicar.

## 8. Conclusión

La auditoría ha permitido identificar y corregir numerosas
vulnerabilidades presentes en la aplicación original.

Se han aplicado medidas de seguridad tanto en el código
como en la infraestructura, reduciendo la superficie de ataque
y separando los servicios según su función.

Las 37 pruebas superadas respaldan el funcionamiento de las
medidas verificadas. Las limitaciones y comprobaciones
pendientes se documentan para no afirmar que el sistema
es completamente seguro.

## Actualización de la arquitectura All-in-One

Se ha migrado la infraestructura a una única máquina virtual
con seis contenedores y redes Docker segmentadas.

Esta decisión reduce el consumo de recursos y facilita
la gestión del laboratorio, manteniendo el aislamiento
entre los servicios.

Como limitación, la máquina virtual constituye un punto
único de fallo.

Commit 461204d: adaptación de la IP de administración,
actualización de los tests y verificación de las 37 pruebas.

Las 37 pruebas han sido superadas sin errores.
