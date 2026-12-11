# Pruebas funcionales y de integración - NexusVital

## 1. Objetivo

Verificar el funcionamiento de los microservicios, la infraestructura distribuida, el pipeline CI/CD y la integración de los servicios AWS utilizados en NexusVital.

Todas las pruebas fueron realizadas utilizando datos ficticios en un entorno académico.

## 2. Pruebas locales de Docker

Se verificó la ejecución individual de los cinco microservicios mediante contenedores Docker y su conexión con MySQL.

| Microservicio | Puerto | Estado de salud | Resultado |
|---|---|---|---|
| Usuarios | 8081 | UP | HTTP 200 |
| Historial | 8082 | UP | HTTP 200 |
| Autenticación | 8083 | UP | HTTP 200 |
| Documentos | 8084 | UP | HTTP 200 |
| Búsqueda | 8085 | UP | HTTP 200 |

Se comprobó la conectividad con la base de datos y el funcionamiento de los endpoints.

## 3. Pruebas funcionales

| Microservicio | Operaciones verificadas |
|---|---|
| Usuarios | Creación, consulta, actualización y eliminación |
| Historial | Creación, consulta general, consulta por usuario y eliminación |
| Autenticación | Registro y consulta de consentimientos |
| Documentos | Registro y consulta de documentos |
| Búsqueda | Registro de índices y búsqueda por nombre y RUT |

Las operaciones verificadas respondieron correctamente según los códigos HTTP correspondientes.

## 4. Pruebas de Docker Compose

Se utilizó el archivo `docker-compose.local.yml` para ejecutar conjuntamente los cinco microservicios y MySQL.

```bash
docker compose -p nexusvital-local -f docker-compose.local.yml up -d
docker compose -p nexusvital-local -f docker-compose.local.yml ps
```

Resultados:

- Seis contenedores operativos.
- Cinco microservicios disponibles.
- Conexión correcta con MySQL.
- Consultas funcionales exitosas.
- Persistencia de datos después de detener y reiniciar los contenedores.

## 5. Pruebas de Docker Swarm

Desde el nodo Manager se verificó la disponibilidad del clúster:

```bash
docker node ls
docker stack services nexus
docker stack ps nexus
```

Resultados:

| Componente | Resultado |
|---|---|
| Manager | Ready / Active |
| Worker 1 | Ready / Active |
| Worker 2 | Ready / Active |
| Microservicios Java | 10 de 10 réplicas |
| MySQL | 1 de 1 réplica |
| Total | 11 de 11 réplicas |

## 6. Pruebas de escalabilidad

Se modificó dinámicamente el número de réplicas del microservicio Usuarios.

```bash
docker service scale nexus_ms-usuarios=1
docker service ps nexus_ms-usuarios
```

Posteriormente, se restauraron las dos réplicas:

```bash
docker service scale nexus_ms-usuarios=2
docker service ps nexus_ms-usuarios
```

Resultados:

| Prueba | Resultado |
|---|---|
| Reducción de réplicas | 2 a 1 |
| Aumento de réplicas | 1 a 2 |
| Disponibilidad del endpoint después del escalado | HTTP 200 |
| Distribución de réplicas | Dos nodos Worker |

Se comprobó el escalado manual de servicios sin necesidad de reconstruir las imágenes Docker.

### Pruebas de carga del 11 de diciembre de 2026

Se implementó un script Python para generar solicitudes concurrentes al microservicio Usuarios mediante API Gateway.

El script se encuentra en:

`scripts/prueba_carga.py`

Las pruebas utilizan una API Key obtenida mediante variables de entorno y registran los códigos HTTP y las latencias de cada solicitud.

### Escenarios evaluados

| Escenario | Solicitudes por segundo programadas | Duración | Solicitudes |
|---|---:|---:|---:|
| Carga baja con 2 réplicas | 2 | 60 s | 120 |
| Carga alta con 2 réplicas | 8 | 60 s | 480 |
| Carga alta con 1 réplica | 8 | 60 s | 480 |
| Recuperación | 8 | 60 s | 480 |
| Escalamiento continuo | 8 | 180 s | 1440 |

### Resultados obtenidos

| Escenario | Exitosas | Errores | Éxito | Latencia media (ms) | P95 (ms) |
|---|---:|---:|---:|---:|---:|
| Carga baja con 2 réplicas | 120 | 0 | 100 % | 413.63 | 637.47 |
| Carga alta con 2 réplicas | 480 | 0 | 100 % | 677.25 | 3314.21 |
| Carga alta con 1 réplica | 480 | 0 | 100 % | 678.60 | 3349.35 |
| Recuperación | 480 | 0 | 100 % | 858.32 | 7289.71 |
| Escalamiento continuo | 1432 | 8 | 99.44 % | 4445.82 | 19466.05 |

Las métricas de latencia corresponden a las solicitudes exitosas.

El percentil 95 representa el tiempo dentro del cual finalizó el 95 % de las solicitudes exitosas.

### Escalamiento de réplicas

Para modificar el número de réplicas del microservicio Usuarios se utilizaron los siguientes comandos desde el nodo Manager:

```bash
docker service scale nexus_ms-usuarios=1
docker service scale nexus_ms-usuarios=2
```

Para verificar el estado del servicio:

```bash
docker service ls
docker service ps nexus_ms-usuarios
```

Durante las pruebas se verificó la reducción del servicio a una réplica y su posterior restauración a dos réplicas.

En la prueba de tráfico continuo se programaron 1440 solicitudes durante 180 segundos.

Se obtuvieron los siguientes resultados:

- 1432 respuestas HTTP 200.
- 7 respuestas HTTP 429.
- 1 solicitud sin código HTTP registrado.
- 99.44 % de solicitudes exitosas.
- Estado final del microservicio Usuarios: 2/2 réplicas.

### Resultados acumulados

- Solicitudes programadas: 3000.
- Solicitudes exitosas: 2992.
- Solicitudes con errores: 8.
- Tasa de éxito acumulada: 99.73 %.

### Evidencias

- [Carga baja con dos réplicas](../evidencias/carga_baja_2_replicas.csv)
- [Carga alta con dos réplicas](../evidencias/carga_alta_2_replicas.csv)
- [Carga alta con una réplica](../evidencias/carga_alta_1_replica.csv)
- [Prueba de recuperación](../evidencias/carga_recuperacion_2_replicas.csv)
- [Escalamiento continuo](../evidencias/carga_escalamiento_continuo.csv)

### Alcance de las mediciones

Las tasas de solicitudes por segundo corresponden a la programación del generador de carga y no necesariamente a la tasa efectiva de llegada al servidor.

Las mediciones incluyen el recorrido completo desde el cliente hasta API Gateway y el backend.

No se dispone de una marca temporal exacta para todos los cambios de réplicas durante la prueba continua ni de una comprobación contemporánea del número de réplicas durante la prueba de recuperación.

Las respuestas HTTP 429 son compatibles con mecanismos de limitación de solicitudes, aunque no se confirmó su origen exacto.

## 7. Pruebas de API Gateway

Se verificó el acceso a las rutas principales mediante API Key.

| Ruta | Sin API Key | Con API Key |
|---|---|---|
| /api/usuarios | HTTP 403 | HTTP 200 |
| /api/historiales | HTTP 403 | HTTP 200 |
| /api/autenticacion | HTTP 403 | HTTP 200 |
| /api/documentos | HTTP 403 | HTTP 200 |
| /api/busqueda | HTTP 403 | HTTP 200 |

Las pruebas confirmaron que API Gateway exige una API Key válida.

También se identificó que los endpoints directos de los microservicios permanecen accesibles públicamente, lo que constituye una limitación de seguridad pendiente de mejora.

### Validación de seguridad posterior a la integración privada

El 11 de diciembre de 2026 se realizaron nuevas pruebas después de configurar VPC Link, el NLB interno y la restricción de acceso público directo.

| Microservicio | Sin API Key | Con API Key válida |
|---|---|---|
| Usuarios | HTTP 403 | HTTP 200 |
| Historial | HTTP 403 | HTTP 200 |
| Autenticación | HTTP 403 | HTTP 200 |
| Documentos | HTTP 403 | HTTP 200 |
| Búsqueda | HTTP 403 | HTTP 200 |

### Verificación del acceso directo

Se realizaron solicitudes externas a los puertos publicados de los microservicios en las tres instancias EC2.

| Puerto | Microservicio | Accesos directos bloqueados |
|---|---|---|
| 8081 | Usuarios | 3 de 3 |
| 8082 | Historial | 3 de 3 |
| 8083 | Autenticación | 3 de 3 |
| 8084 | Documentos | 3 de 3 |
| 8085 | Búsqueda | 3 de 3 |

Resultados:

- 15 de 15 accesos públicos directos bloqueados.
- 5 de 5 solicitudes sin API Key rechazadas.
- 5 de 5 solicitudes con API Key válida exitosas.
- 25 de 25 comprobaciones con el resultado esperado.

Los microservicios permanecieron disponibles mediante API Gateway después de eliminar la regla de acceso público directo.

## 8. Pruebas de Amazon SQS

Se verificó la existencia y configuración de las siguientes colas:

- nexus-historial-queue.
- nexus-historial-dlq.

Se realizaron pruebas de envío manual de mensajes y posteriormente pruebas de publicación automática desde el microservicio Documentos.

Se comprobó que los mensajes fueron consumidos por Lambda y que, después del procesamiento exitoso, la cola principal no mantenía mensajes pendientes.

## 9. Pruebas de AWS Lambda

Se realizaron las siguientes verificaciones:

- Ejecución manual mediante un evento de prueba.
- Ejecución automática mediante mensajes enviados a SQS.
- Procesamiento de eventos generados por Documentos.
- Registro automático en el microservicio Historial.
- Consulta de registros de ejecución en CloudWatch.

Resultado esperado en CloudWatch:

```text
historial respondio 200
```

## 10. Pruebas del pipeline CI/CD

Se verificó la ejecución de las etapas automatizadas mediante GitHub Actions.

| Etapa | Resultado |
|---|---|
| Pruebas Maven de los cinco microservicios | Success |
| Construcción de imágenes Docker | Success |
| Publicación en Docker Hub | Success |
| Aprovisionamiento AWS | Success |
| Despliegue en Docker Swarm | Success |
| Verificación de API Gateway | Success |

Evidencia de ejecución:

- Workflow: CI/CD NexusVital.
- Ejecución: número 7, segundo intento.
- Commit: 12b6d54.
- Duración: 2 minutos y 59 segundos.
- Trabajos completados: 13.
- Artefactos generados: 10.

### Validación del pipeline número 8

| Indicador | Resultado |
|---|---|
| Fecha | 11 de diciembre de 2026 |
| Commit | e7efa43 |
| Rama | feature/seguridad-api-gateway |
| Estado | Success |
| Duración | 3 minutos y 44 segundos |
| Trabajos exitosos | 13 de 13 |
| Artefactos | 10 |

Se verificó el despliegue de los cinco microservicios, la disponibilidad de API Gateway, la conectividad privada de Lambda y la eliminación de la regla SSH temporal.

Las pruebas de carga y de integración simultánea se realizaron posteriormente desde un cliente externo.

## 11. Prueba de integración de extremo a extremo

### Objetivo

Comprobar el flujo completo desde el ingreso de un documento mediante API Gateway hasta la generación automática de un registro en Historial.

### Preparación

Desde el nodo Manager, configurar la URL de API Gateway y obtener la API Key mediante AWS CLI:

```bash
read -rp "URL base de API Gateway: " BASE_URL

API_KEY_ID=$(aws apigateway get-api-keys \
  --name-query nexus-key \
  --region us-east-1 \
  --query "items[?name=='nexus-key'].id | [0]" \
  --output text)

API_KEY=$(aws apigateway get-api-key \
  --api-key "$API_KEY_ID" \
  --include-value \
  --region us-east-1 \
  --query 'value' \
  --output text)
```

No mostrar el valor de la API Key durante las pruebas o grabaciones.

### Paso 1: Consultar el historial inicial

```bash
curl --max-time 15 -sS \
  -H "x-api-key: $API_KEY" \
  -w '\nHTTP %{http_code}\n' \
  "$BASE_URL/api/historiales/usuario/994"
```

Resultado obtenido:

```json
[]
```

Código HTTP: 200.

### Paso 2: Registrar un documento

```bash
curl --max-time 15 -sS \
  -X POST "$BASE_URL/api/documentos" \
  -H "x-api-key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "usuarioId": 994,
    "nombreArchivo": "prueba_final_cicd.pdf",
    "tipoDocumento": "Examen de prueba CI/CD",
    "urlAlmacenamiento": "https://example.com/prueba_final_cicd.pdf"
  }' \
  -w '\nHTTP %{http_code}\n'
```

Resultado obtenido:

```json
{
  "fechaSubida": "2026-11-28",
  "id": 5,
  "nombreArchivo": "prueba_final_cicd.pdf",
  "tipoDocumento": "Examen de prueba CI/CD",
  "urlAlmacenamiento": "https://example.com/prueba_final_cicd.pdf",
  "usuarioId": 994
}
```

Código HTTP: 200.

### Paso 3: Procesamiento asíncrono

El microservicio Documentos publica un evento en Amazon SQS.

AWS Lambda consume el mensaje y realiza una petición HTTP POST al microservicio Historial.

### Paso 4: Consultar el historial actualizado

```bash
curl --max-time 15 -sS \
  -H "x-api-key: $API_KEY" \
  -w '\nHTTP %{http_code}\n' \
  "$BASE_URL/api/historiales/usuario/994"
```

Resultado obtenido:

```json
[
  {
    "diagnostico": "Documento cargado: prueba_final_cicd.pdf",
    "fechaAtencion": "2026-11-28",
    "id": 8,
    "tratamiento": "Tipo: Examen de prueba CI/CD",
    "usuarioId": 994
  }
]
```

Código HTTP: 200.

### Paso 5: Verificar CloudWatch

```bash
aws logs tail /aws/lambda/registra-historial \
  --since 15m \
  --region us-east-1
```

Resultados obtenidos:

| Indicador | Resultado |
|---|---|
| Ejecución de Lambda | Exitosa |
| Respuesta del microservicio Historial | HTTP 200 |
| Duración | 475 ms aproximadamente |
| Memoria asignada | 128 MB |
| Memoria máxima utilizada | 50 MB |

### Resultado final

La prueba E2E fue exitosa y permitió comprobar el siguiente flujo:

Cliente → API Gateway → Documentos → Amazon SQS → AWS Lambda → Historial → MySQL.

El registro del historial fue generado automáticamente, sin necesidad de enviar manualmente un mensaje a SQS ni ejecutar directamente la función Lambda.

Para repetir esta prueba se recomienda utilizar un identificador de usuario ficticio diferente y verificar previamente que no tenga registros asociados.

### Prueba E2E con solicitudes simultáneas

El 11 de diciembre de 2026 se ejecutó una prueba automatizada de integración utilizando diez solicitudes concurrentes de registro de documentos.

Script utilizado:

`scripts/prueba_e2e.py`

Identificador del lote:

`20261211_153419_3b58dca7`

### Procedimiento automatizado

1. Verificar la existencia del usuario de prueba.
2. Generar diez nombres de documentos únicos.
3. Enviar diez solicitudes POST concurrentes mediante API Gateway.
4. Registrar los códigos HTTP y los identificadores generados.
5. Consultar periódicamente el microservicio Historial.
6. Comprobar la existencia de un historial por cada documento.
7. Verificar la persistencia de los documentos.
8. Registrar los resultados en un archivo JSON.

### Resultados

| Indicador | Resultado |
|---|---|
| Solicitudes concurrentes | 10 |
| Respuestas HTTP 200 | 10 |
| Documentos persistidos | 10 |
| Identificadores de documentos únicos | 10 |
| Historiales generados | 10 |
| Documentos faltantes | 0 |
| Historiales faltantes | 0 |
| Duplicados observados | 0 |
| Latencia mínima de registro | 1707.83 ms |
| Latencia máxima de registro | 1905.30 ms |
| Duración total | 9.06 segundos |
| Resultado de la prueba | APROBADO |

### Verificación de los componentes asíncronos

Después de finalizar la prueba se verificó:

- Diez ejecuciones de Lambda registradas en CloudWatch.
- Diez respuestas HTTP 200 del microservicio Historial.
- Cero mensajes pendientes observados en la cola principal SQS.
- Cero mensajes observados en la Dead Letter Queue.
- Consumo máximo de memoria de Lambda de 50 MB.

### Evidencia de ejecución

[Resultado de la prueba E2E simultánea](../evidencias/e2e_20261211_153419_3b58dca7.json)

### Alcance de la prueba

Se utilizaron usuarios ficticios y registros de metadatos de documentos, sin cargar archivos PDF reales.

No se observaron duplicados durante el periodo de verificación.

Amazon SQS utiliza un modelo de entrega al menos una vez, por lo que esta prueba no garantiza la ausencia de duplicados en futuras ejecuciones.

## 12. Verificación de persistencia

Durante el despliegue se identificó una incompatibilidad entre las credenciales de MySQL y el volumen existente.

Se realizó un respaldo y se recuperó la base de datos mediante un volumen independiente.

Después del despliegue exitoso se verificó que los registros anteriores de Documentos e Historial permanecían disponibles.

## 13. Resumen de resultados

| Prueba | Estado |
|---|---|
| Contenedores Docker individuales | Exitosa |
| Endpoints funcionales | Exitosa |
| Docker Compose | Exitosa |
| Persistencia de datos | Exitosa |
| Docker Swarm | Exitosa |
| Escalabilidad manual | Exitosa |
| Publicación de eventos SQS | Exitosa |
| Consumo de mensajes mediante Lambda | Exitosa |
| Protección de rutas API Gateway | Exitosa |
| Pipeline CI/CD | Exitosa |
| Integración E2E | Exitosa |
| Verificación mediante CloudWatch | Exitosa |
| Protección de acceso directo | 15 de 15 accesos bloqueados |
| Integración privada mediante VPC Link | Operativa |
| Lambda con conectividad VPC | Operativa |
| Pipeline CI/CD número 8 | Exitoso |
| Pruebas de carga | 2992 de 3000 solicitudes exitosas |
| Prueba E2E simultánea | 10 de 10 documentos procesados |
| Persistencia de documentos | 10 de 10 verificados |
| Generación de historiales | 10 de 10 verificados |
| Duplicados durante la prueba E2E | 0 observados |

## 14. Pruebas pendientes y mejoras futuras

- Incorporar las pruebas de carga y E2E al pipeline CI/CD.
- Registrar automáticamente los cambios de réplicas durante las pruebas de carga.
- Ampliar las pruebas de rendimiento a los demás microservicios.
- Evaluar el comportamiento ante cargas prolongadas.
- Investigar el origen de las respuestas HTTP 429.
- Implementar y validar mecanismos de idempotencia.
- Realizar pruebas controladas de recuperación ante fallos.
- Incorporar monitoreo automatizado de métricas y alarmas.

## 15. Conclusión

Las pruebas realizadas en NexusVital permitieron verificar el funcionamiento de la arquitectura distribuida, la comunicación entre los microservicios y la integración con los servicios de AWS.

Las pruebas de seguridad confirmaron el bloqueo del acceso público directo a los microservicios. Las pruebas de carga alcanzaron una tasa de éxito del 99,73 %, mientras que la prueba de integración simultánea permitió registrar diez documentos y generar sus respectivos historiales sin duplicados observados.
