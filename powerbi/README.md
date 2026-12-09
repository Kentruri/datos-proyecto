# Power BI · AdventureWorks

Aquí están los dos proyectos de Power BI del tablero:

| Proyecto | Modo | ¿Necesita PostgreSQL? | Uso |
|---|---|---|---|
| `AdventureWorks/AdventureWorks.pbip` | Importación | No, abre con la caché incluida | Exposición rápida y navegación |
| `AdventureWorks_TiempoReal/AdventureWorks.pbip` | DirectQuery | Sí | Demostrar cambios en la base en vivo |

La caché del tablero principal está incluida en el proyecto para que abra sin depender de PostgreSQL. El archivo `localSettings.json` no se versiona porque guarda configuración local de credenciales.

![Vista previa](preview.png)

## Abrir rápido en Windows

- **Tablero principal:** doble clic en `abrir_principal.cmd`.
- **Tablero en vivo:** doble clic en `abrir_vivo.cmd` (levanta PostgreSQL si ya existe el contenedor).

También puedes abrir directamente:

```text
powerbi/AdventureWorks/AdventureWorks.pbip
powerbi/AdventureWorks_TiempoReal/AdventureWorks.pbip
```

## Para la versión en vivo

Solo la primera vez, en una terminal dentro de esta carpeta:

```powershell
docker compose up -d
cmd /c "docker exec -i aw-postgres pg_restore -U postgres -d adventureworks_dw --no-owner < database\adventureworks_dm.dump"
```

En Linux/macOS/WSL:

```bash
docker compose up -d
docker exec -i aw-postgres pg_restore -U postgres -d adventureworks_dw --no-owner < database/adventureworks_dm.dump
```

Verificar que cargaron los datos:

```bash
docker exec -it aw-postgres psql -U postgres -d adventureworks_dw -c "SELECT canal, venta_usd, margen_usd FROM dm.vw_kpi_canal;"
```

Credenciales si Power BI las pide:

| Campo | Valor |
|---|---|
| Servidor | `localhost:5433` |
| Base de datos | `adventureworks_dw` |
| Usuario | `postgres` |
| Contraseña | `postgres` |
| Cifrado | Aceptar conexión no cifrada |

> Si ya tienes un contenedor `aw-postgres` en el puerto `5433`, no ejecutes `docker compose up -d`; usa el que ya está corriendo y solo restaura el respaldo si hace falta.

## Qué hay dentro del modelo

- Esquema `dm` de PostgreSQL: 10 dimensiones, 3 tablas de hechos y la tabla `_Medidas`.
- Grano: una fila por línea de pedido.
- Medidas principales: ventas, costo, margen, % margen, pedidos, unidades, ticket, YoY, YTD y participación.
- Seis páginas: Resumen, Internet, Revendedores, Productos, Territorios y Detalle.
- La versión en vivo tiene actualización de página cada 5 segundos en Vista de lectura.

## Números de control

| Indicador | Valor |
|---|---:|
| Ventas totales | $109.846.381,42 |
| Ventas Internet | $29.358.677,22 |
| Ventas Revendedores | $80.487.704,20 |
| Margen bruto | 11,4% |
| Pedidos | 31.465 |

## Nota

`aw_datamart_powerbi.xlsx` es la exportación anterior del datamart y se conserva como referencia. Los proyectos `.pbip` son el tablero actual y usan el esquema `dm` de `adventureworks_dw`.
