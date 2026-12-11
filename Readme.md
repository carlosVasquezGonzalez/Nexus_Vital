# NexusVital

Plataforma de gestión de documentos médicos entre hospitales, desarrollada mediante una arquitectura distribuida de microservicios y desplegada en AWS.

## Sobre el proyecto

NexusVital tiene como objetivo facilitar la gestión de documentos médicos, exámenes e historiales clínicos, permitiendo centralizar la información y facilitar su consulta.

El sistema está compuesto por cinco microservicios con responsabilidades independientes, desplegados mediante Docker Swarm e integrados con servicios de AWS.

## Microservicios

| Microservicio | Puerto | Endpoint principal |
|---|---|---|
| ms-usuarios | 8081 | /api/usuarios |
| ms-historial | 8082 | /api/historiales |
| ms-autenticacion | 8083 | /api/consentimientos |
| ms-documentos | 8084 | /api/documentos |
| ms-busqueda | 8085 | /api/busqueda |

## Tecnologías utilizadas

- Java 21
- Spring Boot
- Spring Data JPA
- Maven
- MySQL 8.4
- Docker
- Docker Compose
- Docker Swarm
- Docker Hub
- GitHub Actions
- Amazon EC2
- Amazon SQS
- AWS Lambda con Python 3.12
- Amazon API Gateway
- Amazon CloudWatch
- AWS Network Load Balancer (NLB).
- Amazon API Gateway VPC Link.
- Amazon VPC.
- AWS Security Groups.
- Python para pruebas automatizadas de carga e integración.

## Arquitectura del sistema

NexusVital utiliza una arquitectura distribuida de microservicios desplegada sobre tres instancias Amazon EC2 mediante Docker Swarm.

La infraestructura está compuesta por:

- Un nodo Manager.
- Dos nodos Worker.
- Cinco microservicios Java con dos réplicas cada uno.
- Una instancia MySQL con almacenamiento persistente.
- Una red overlay para la comunicación interna.
- Un Network Load Balancer interno.
- API Gateway con VPC Link.
- Amazon SQS y Dead Letter Queue.
- AWS Lambda con conectividad VPC.
- Amazon CloudWatch.
- GitHub Actions para integración y despliegue continuo.

Las solicitudes externas ingresan mediante API Gateway utilizando HTTPS y una API Key.

API Gateway se comunica con el NLB interno mediante VPC Link. El balanceador distribuye las solicitudes hacia los nodos del clúster Docker Swarm.

Los puertos de los microservicios permanecen restringidos al acceso público directo.

### Diagrama de arquitectura original

<img width="1127" height="622" alt="Diagrama de arquitectura NexusVital" src="https://github.com/user-attachments/assets/456efb20-a264-48b5-87a4-409d2fde38a4" />

## Integración asíncrona

El microservicio Documentos publica eventos en Amazon SQS después de registrar los metadatos de un documento.

AWS Lambda consume estos eventos y realiza una solicitud al microservicio Historial mediante el NLB interno.

Flujo implementado:

Cliente → API Gateway → VPC Link → NLB interno → Documentos → Amazon SQS → AWS Lambda → NLB interno → Historial → MySQL.

El procesamiento asíncrono permite generar registros de historial a partir de los eventos publicados por Documentos.

### Validación de integración

- 10 solicitudes concurrentes de registro de documentos.
- 10 documentos persistidos.
- 10 historiales generados.
- 0 duplicados observados durante la verificación.
- Tiempo total de ejecución: 9.06 segundos.

[Evidencia de integración E2E](evidencias/e2e_20261211_153419_3b58dca7.json)
## Integración y despliegue continuo (CI/CD)

El proyecto utiliza GitHub Actions para automatizar las siguientes etapas:

1. Compilación y pruebas automatizadas mediante Maven.
2. Construcción de imágenes Docker.
3. Publicación de imágenes en Docker Hub.
4. Aprovisionamiento y configuración de servicios AWS.
5. Autorización temporal de acceso SSH.
6. Despliegue del stack Docker Swarm.
7. Verificación del número de réplicas.
8. Revocación del acceso SSH temporal.
9. Verificación de las cinco rutas mediante API Gateway.

### Ejecución validada

| Indicador | Resultado |
|---|---|
| Pipeline | CI/CD NexusVital #8 |
| Commit | e7efa43 |
| Estado | Success |
| Duración | 3 minutos y 44 segundos |
| Trabajos exitosos | 13 de 13 |
| Artefactos generados | 10 |

[Documentación del pipeline CI/CD](docs/CI-CD.md)

## Seguridad

La arquitectura incorpora los siguientes mecanismos de protección:

- API Gateway con acceso HTTPS.
- API Key requerida en las rutas de los microservicios.
- Integración privada mediante VPC Link.
- Network Load Balancer interno.
- Restricción del acceso público directo a los puertos 8081 a 8085.
- Security Groups con reglas de acceso restringidas.
- Conectividad privada de AWS Lambda.
- Acceso SSH temporal para GitHub Actions.
- Almacenamiento de credenciales mediante GitHub Secrets.

### Validación de seguridad

| Prueba | Resultado |
|---|---|
| Accesos directos bloqueados | 15 de 15 |
| Solicitudes sin API Key | 5 de 5 rechazadas con HTTP 403 |
| Solicitudes con API Key | 5 de 5 exitosas con HTTP 200 |

La API Key controla el acceso a las rutas, pero no sustituye un mecanismo de autenticación y autorización individual de usuarios.

## Documentación

- [Instalación y ejecución local](Intrucciones.md)
- [Configuración de Docker Swarm](docs/SWARM.md)
- [Pipeline CI/CD](docs/CI-CD.md)
- [Configuración de servicios AWS](docs/AWS.md)
- [Pruebas funcionales e integración E2E](docs/PRUEBAS.md)
- [Función serverless AWS Lambda](lambda/README.md)

## Estado del proyecto

## Estado del proyecto

| Componente | Estado |
|---|---|
| Cinco microservicios Spring Boot | Operativos |
| Persistencia MySQL | Operativa |
| Docker Swarm | Operativo |
| API Gateway | Operativo |
| VPC Link | Operativo |
| Network Load Balancer interno | Operativo |
| Amazon SQS y DLQ | Configurados |
| AWS Lambda | Operativa |
| Amazon CloudWatch | Operativo |
| Pipeline CI/CD | Validado |
| Restricción de acceso público directo | Validada |
| Escalabilidad manual | Validada |
| Pruebas de carga | Ejecutadas |
| Integración E2E simultánea | Validada |

### Resultados de las pruebas

- 3000 solicitudes programadas en cinco escenarios de carga.
- 2992 solicitudes exitosas.
- 99.73 % de éxito acumulado.
- 10 documentos registrados mediante solicitudes concurrentes.
- 10 historiales generados.
- 0 duplicados observados durante la prueba E2E.

Las limitaciones y los resultados detallados se encuentran en [PRUEBAS.md](docs/PRUEBAS.md).

Proyecto académico desarrollado para la asignatura Java: Diseño y Construcción de Soluciones Nativas en Nube, Duoc UC.