# Pinned local build

Build inventory. Spring Boot and PostgreSQL JDBC were rechecked in the packaged JAR on 30 December 2026.

| Component | Version |
|---|---|
| Java | Temurin 21.0.13+9, archive SHA-256 checked against release metadata |
| Maven wrapper | 3.9.11, wrapper scripts 3.3.4 |
| Spring Boot | 4.2.1 |
| Spring AI | 2.1.1 |
| MCP Java SDK | 2.2.1 (BOM-managed) |
| PostgreSQL image | postgres:16-alpine (observed server 16.15) |
| Flyway | 12.11.0 (Boot-managed) |
| PostgreSQL JDBC | 42.7.15 (Boot-managed) |
| Testcontainers | 1.21.3 |
| WireMock standalone | 3.13.1 |
| JNA | 5.18.1 |

Spring Boot manages Spring Framework 7.1.1 and Reactor Core 3.9.1.
The application uses Jackson 2.21.9 for its persisted models. The MCP SDK uses
Jackson 3.1.9. The adapter passes plain maps and lists to the SDK. The packaged
client checks that structured content matches the JSON text on success and failure.

See the [dependency review](security-dependency-review.md) and [build configuration](../pom.xml).
The PostgreSQL image tag can change. Record the image digest for each release.

## Local fixture benchmark environment, 3 December 2026

| Component | Observed environment |
|---|---|
| Operating system | Windows 11 Home Single Language 10.0.26300, build 26300 |
| Processor | AMD Ryzen 7 7735HS, 8 physical cores and 16 logical processors |
| Visible memory | 15,982,976 KiB |
| JVM | Eclipse Temurin 21.0.13+9-LTS |
| Container engine | Docker 29.9.1 |
| Local PostgreSQL image | postgres:16-alpine at postgres@sha256:0cefaabd882e42bcb2a2f3dc56d3ce4770560ba62fd7f197f1a2e008fd5731ab |

The ranking test writes its measured timing and labeled fixture results to
`target/evidence/ranking-evaluation.json`. See [ranking evidence](ranking-review.md) for label review and scope.
