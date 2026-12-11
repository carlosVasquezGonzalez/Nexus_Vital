# Clúster Docker Swarm de NexusVital

## 1. Topología del clúster

La infraestructura está compuesta por tres instancias Amazon EC2 de tipo t3.small, con Amazon Linux 2023 y Docker Engine 25.x.

| Nodo | Rol | Servicios |
|---|---|---|
| nexus-manager | Manager (Leader) | MySQL y administración del clúster |
| nexus-worker-1 | Worker | Réplicas de los microservicios Java |
| nexus-worker-2 | Worker | Réplicas de los microservicios Java |

El stack de Docker Swarm se denomina `nexus`.

## 2. Distribución de servicios

| Servicio | Réplicas | Puerto |
|---|---|---|
| ms-usuarios | 2 | 8081 |
| ms-historial | 2 | 8082 |
| ms-autenticacion | 2 | 8083 |
| ms-documentos | 2 | 8084 |
| ms-busqueda | 2 | 8085 |
| MySQL | 1 | 3306 interno |

La infraestructura cuenta con seis servicios y once réplicas en total.

## 3. Decisiones técnicas

- **Escalabilidad:** cada microservicio dispone de dos réplicas y permite ajustar su cantidad mediante Docker Swarm.
- **Disponibilidad:** las réplicas se distribuyen entre los dos workers y se configura una política de reinicio ante fallos.
- **Actualizaciones progresivas:** se utiliza `update_config` con `order: stop-first` y `parallelism: 1`, reduciendo el consumo simultáneo de recursos durante las actualizaciones.
- **Comunicación interna:** se utiliza la red overlay `nexus-net`.
- **Optimización de recursos:** cada tarea Java dispone de un límite de memoria de 450 MB.
- **Persistencia:** MySQL utiliza un volumen externo denominado `nexus_mysql-recovery-data`.
- **Mantenibilidad:** el despliegue se administra mediante Docker Compose, scripts y GitHub Actions.
- **Trazabilidad:** las imágenes desplegadas utilizan etiquetas asociadas al commit de GitHub.

## 4. Requisitos de red

## 4. Requisitos de red

El Security Group del clúster controla las comunicaciones entre los nodos y el acceso a los servicios publicados.

| Puerto | Protocolo | Origen autorizado | Finalidad |
|---|---|---|---|
| 2377 | TCP | Security Group del clúster | Administración de Swarm |
| 7946 | TCP y UDP | Security Group del clúster | Comunicación entre nodos |
| 4789 | UDP | Security Group del clúster | Red overlay |
| 22 | TCP | Direcciones IP autorizadas | Administración SSH |
| 8081-8085 | TCP | Security Group del NLB | Acceso a microservicios |

### Seguridad del acceso al backend

Los cinco microservicios mantienen sus puertos publicados mediante Docker Swarm, pero el acceso directo desde Internet se encuentra restringido mediante el Security Group.

API Gateway utiliza VPC Link para comunicarse con el Network Load Balancer interno.

El NLB distribuye las solicitudes hacia los nodos EC2 y Docker Swarm utiliza su routing mesh para dirigirlas hacia las réplicas disponibles.

El 11 de diciembre de 2026 se verificó el bloqueo de los 15 accesos públicos directos evaluados.

### Acceso SSH automatizado

GitHub Actions autoriza temporalmente la dirección IP del runner mediante una regla SSH con máscara /32.

El workflow incorpora una etapa de limpieza para eliminar la regla temporal al finalizar el despliegue.

## 5. Inicializar el nodo Manager

Desde el nodo Manager, con el repositorio clonado:

```bash
chmod +x scripts/*.sh
./scripts/init-manager.sh
```

El script inicializa Docker Swarm utilizando la dirección IP privada del Manager y proporciona los tokens de incorporación de nodos.

Para verificar:

```bash
docker node ls
```

## 6. Incorporar nodos Worker

Desde el Manager, obtener el token correspondiente:

```bash
docker swarm join-token worker
```

Desde cada Worker, con los scripts disponibles:

```bash
./scripts/join-node.sh worker <TOKEN> <IP_PRIVADA_MANAGER>
```

Reemplazar los valores indicados por el token generado y la dirección IP privada del Manager.

Verificar desde el Manager:

```bash
docker node ls
```

Los tres nodos deben encontrarse en estado `Ready` y disponibilidad `Active`.

## 7. Incorporar nodos Manager adicionales

Para obtener el token:

```bash
docker swarm join-token manager
```

Desde el nuevo nodo:

```bash
./scripts/join-node.sh manager <TOKEN> <IP_PRIVADA_MANAGER>
```

En un entorno productivo se recomienda utilizar un número impar de managers para mantener el quórum de Raft.

La implementación académica utiliza un único Manager y dos Workers.

## 8. Configuración del almacenamiento persistente

MySQL utiliza la base de datos `nexusvital_db` y un volumen externo definido en `docker-compose.yml`:

```yaml
volumes:
  mysql-data:
    external: true
    name: nexus_mysql-recovery-data
```

Verificar la existencia del volumen desde el Manager:

```bash
docker volume inspect nexus_mysql-recovery-data
```

En una instalación completamente nueva, se debe crear el volumen antes del despliegue:

```bash
docker volume create nexus_mysql-recovery-data
```

Si existe una instalación anterior, se deben conservar o restaurar sus datos y utilizar las credenciales correspondientes.

No eliminar los volúmenes existentes sin realizar previamente un respaldo.

## 9. Desplegar los servicios

Desde el Manager, con el repositorio clonado, configurar las variables de entorno:

```bash
read -rsp "Contraseña MySQL: " MYSQL_ROOT_PASSWORD
echo
export MYSQL_ROOT_PASSWORD

read -rp "URL de la cola SQS: " SQS_QUEUE_URL
export SQS_QUEUE_URL

read -rp "Etiqueta de imágenes publicada: " TAG
export TAG
```

La etiqueta debe corresponder a una versión disponible de los cinco microservicios en Docker Hub.

Ejecutar:

```bash
./scripts/deploy-stack.sh
```

Docker Stack no carga automáticamente las variables de un archivo `.env`, por lo que deben proporcionarse antes del despliegue.

El despliegue también puede realizarse mediante el pipeline de GitHub Actions.

## 10. Verificar los servicios

```bash
docker node ls
docker stack services nexus
docker stack ps nexus
docker service ps nexus_ms-usuarios
```

Resultado esperado:

| Servicio | Estado esperado |
|---|---|
| nexus_ms-usuarios | 2/2 |
| nexus_ms-historial | 2/2 |
| nexus_ms-autenticacion | 2/2 |
| nexus_ms-documentos | 2/2 |
| nexus_ms-busqueda | 2/2 |
| nexus_mysql | 1/1 |

Verificar el estado de salud de los microservicios:

```bash
for puerto in 8081 8082 8083 8084 8085; do
  echo "Puerto $puerto:"
  curl --connect-timeout 5 --max-time 10 -sS \
    -w '\nHTTP %{http_code}\n' \
    "http://127.0.0.1:$puerto/actuator/health"
done
```

El resultado esperado es un estado `UP` y código HTTP 200.

## 11. Escalabilidad de servicios

Durante las pruebas se modificó dinámicamente el número de réplicas del microservicio Usuarios.

Reducir a una réplica:

```bash
docker service scale nexus_ms-usuarios=1
docker service ps nexus_ms-usuarios
```

Verificar disponibilidad:

```bash
curl --max-time 10 http://127.0.0.1:8081/api/usuarios
```

Aumentar nuevamente a dos réplicas:

```bash
docker service scale nexus_ms-usuarios=2
docker service ps nexus_ms-usuarios
docker stack services nexus
```

Verificar nuevamente el funcionamiento:

```bash
curl --max-time 10 http://127.0.0.1:8081/api/usuarios
```

Esta prueba permite demostrar el ajuste dinámico de réplicas y la continuidad del servicio durante el escalado.

El número máximo de réplicas debe ajustarse a los recursos disponibles en las instancias EC2.

### Pruebas de escalabilidad bajo carga

El 11 de diciembre de 2026 se realizaron pruebas de carga mediante el script `scripts/prueba_carga.py`.

Las solicitudes fueron dirigidas al microservicio Usuarios mediante API Gateway.

| Escenario | Solicitudes | Exitosas | Latencia media (ms) |
|---|---:|---:|---:|
| Carga baja con 2 réplicas | 120 | 120 | 413.63 |
| Carga alta con 2 réplicas | 480 | 480 | 677.25 |
| Carga alta con 1 réplica | 480 | 480 | 678.60 |
| Recuperación | 480 | 480 | 858.32 |
| Escalamiento continuo | 1440 | 1432 | 4445.82 |

Durante las pruebas se modificó el número de réplicas del microservicio Usuarios y se verificó su restauración a dos réplicas.

### Estado final del clúster

| Servicio | Réplicas operativas |
|---|---|
| nexus_ms-usuarios | 2/2 |
| nexus_ms-historial | 2/2 |
| nexus_ms-autenticacion | 2/2 |
| nexus_ms-documentos | 2/2 |
| nexus_ms-busqueda | 2/2 |
| nexus_mysql | 1/1 |

Total: 11 réplicas operativas.

### Alcance de las pruebas

Se obtuvieron 2992 respuestas exitosas de 3000 solicitudes programadas.

La prueba de tráfico continuo registró siete respuestas HTTP 429 y una solicitud sin código HTTP.

No se confirmó el momento exacto de todos los cambios de réplicas durante el tráfico continuo ni el número de réplicas durante la prueba de recuperación.

El escalamiento implementado es manual mediante Docker Swarm.

Los resultados detallados y las evidencias se encuentran en [PRUEBAS.md](PRUEBAS.md).

## 12. Retirar un nodo Worker

Desde el Manager:

```bash
docker node update --availability drain <NODO>
```

Desde el Worker que se desea retirar:

```bash
docker swarm leave
```

Desde el Manager:

```bash
docker node rm <NODO>
```

Antes de retirar un nodo, verificar que los nodos restantes dispongan de recursos suficientes para ejecutar los servicios.

## 13. Consideraciones de AWS Academy

Al reiniciar el laboratorio, se debe verificar:

- Estado de las instancias EC2.
- Direcciones IP públicas y privadas.
- Vigencia de las credenciales temporales de AWS.
- Dirección del Manager configurada en GitHub Secrets.
- Integraciones de API Gateway.
- Variable HISTORIAL_URL de Lambda.
- Estado del disparador SQS asociado a Lambda.
- Estado de los nodos y servicios Docker Swarm.
- Estado del Network Load Balancer interno.
- Estado de salud de los Target Groups.
- Disponibilidad de VPC Link.
- Configuración privada de Lambda.
- Restricción de acceso público directo a los microservicios.
- Ausencia de reglas SSH temporales residuales.

Si cambia la dirección pública del Manager, se deben actualizar las configuraciones que dependan de ella.

## 14. Limitaciones y mejoras futuras

- Implementar alta disponibilidad del plano de control mediante managers adicionales.
- Migrar MySQL a un servicio administrado como Amazon RDS.
- Implementar escalabilidad automática basada en métricas.
- Incorporar monitoreo centralizado del consumo de CPU y memoria.
- Automatizar el registro de los cambios de réplicas durante las pruebas.
- Ampliar las pruebas de rendimiento a los demás microservicios.
- Incorporar mecanismos adicionales de limpieza de reglas SSH temporales.
- Implementar alta disponibilidad en múltiples zonas de disponibilidad.
- Incorporar cifrado TLS en las comunicaciones internas.