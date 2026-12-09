#!/usr/bin/env bash
# Restaura AdventureWorks2025 (OLTP) y AdventureWorksDW2025 (DW) desde los .bak
# dentro del contenedor "aw-sqlserver" (ver docker-compose.yml).
#
# Uso:  ./scripts/restore_databases.sh
set -euo pipefail

cd "$(dirname "$0")/.."
set -a; [ -f .env ] && . ./.env; set +a

CONTAINER="${CONTAINER:-aw-sqlserver}"
PW="${MSSQL_PASSWORD:-AdventureWorks2025!}"
SQLCMD="/opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P $PW -C -b"

run_sql() { docker exec "$CONTAINER" $SQLCMD -Q "$1"; }

echo ">> Esperando a que SQL Server acepte conexiones..."
for i in $(seq 1 60); do
  if docker exec "$CONTAINER" $SQLCMD -Q "SELECT 1" -o /dev/null 2>/dev/null; then
    echo "   listo (${i}x5s)"; break
  fi
  [ "$i" -eq 60 ] && { echo "SQL Server no respondió a tiempo"; docker logs --tail 40 "$CONTAINER"; exit 1; }
  sleep 5
done

restore_db() {
  local db="$1" bak="/var/opt/mssql/backup/$2"
  echo ">> Restaurando $db desde $bak"

  # Lista de archivos lógicos dentro del respaldo: LogicalName|PhysicalName|Type
  local moves=""
  while IFS='|' read -r logical physical type _; do
    [ -z "$logical" ] && continue
    local base="${physical##*\\}"; base="${base##*/}"
    moves+=" MOVE N'${logical}' TO N'/var/opt/mssql/data/${base}',"
  done < <(docker exec "$CONTAINER" $SQLCMD -h -1 -W -s '|' \
            -Q "SET NOCOUNT ON; RESTORE FILELISTONLY FROM DISK = N'${bak}'" | grep -v '^$')

  run_sql "RESTORE DATABASE [${db}] FROM DISK = N'${bak}' WITH ${moves} REPLACE, STATS = 25"
  run_sql "ALTER DATABASE [${db}] SET RECOVERY SIMPLE"
}

restore_db "${MSSQL_OLTP_DB:-AdventureWorks2025}"   "AdventureWorks2025.bak"
restore_db "${MSSQL_DW_DB:-AdventureWorksDW2025}"   "AdventureWorksDW2025.bak"

echo ">> Verificación:"
run_sql "SELECT name, state_desc, compatibility_level FROM sys.databases WHERE name LIKE 'AdventureWorks%'"
run_sql "USE [${MSSQL_OLTP_DB:-AdventureWorks2025}]; SELECT COUNT(*) AS tablas_oltp FROM sys.tables"
run_sql "USE [${MSSQL_DW_DB:-AdventureWorksDW2025}]; SELECT COUNT(*) AS tablas_dw FROM sys.tables"
