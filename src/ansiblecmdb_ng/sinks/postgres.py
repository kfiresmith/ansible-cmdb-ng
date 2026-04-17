from dataclasses import dataclass

from ansiblecmdb_ng.sink import SinkResult, SinkWarning
from ansiblecmdb_ng.sinks.base import BaseSink


@dataclass(frozen=True)
class PostgresConnectionParams:
    dsn: str | None = None
    host: str | None = None
    port: int | None = None
    dbname: str | None = None
    user: str | None = None
    schema: str = "public"
    sslmode: str | None = None


@dataclass(frozen=True)
class PostgresImportOptions:
    import_label: str | None = None
    upsert_mode: str = "merge"
    dry_run: bool = True
    create_schema: bool = False
    fail_fast: bool = False


def _connection_summary(connection_params):
    if connection_params.dsn:
        return {"dsn_configured": True, "schema": connection_params.schema}
    return {
        "dsn_configured": False,
        "host": connection_params.host,
        "port": connection_params.port,
        "dbname": connection_params.dbname,
        "user": connection_params.user,
        "schema": connection_params.schema,
        "sslmode": connection_params.sslmode,
    }


class PostgresSink(BaseSink):
    kind = "postgres"

    def __init__(self, connection_params=None, import_options=None):
        self.connection_params = (
            PostgresConnectionParams() if connection_params is None else connection_params
        )
        self.import_options = (
            PostgresImportOptions() if import_options is None else import_options
        )

    def write_inventory(self, inventory):
        if not self.import_options.dry_run:
            raise NotImplementedError(
                "Live PostgreSQL writes are not implemented yet; use dry_run=True for planning."
            )

        content = (
            "PostgreSQL import dry run\n"
            f"Schema: {self.connection_params.schema}\n"
            f"Hosts: {inventory.metadata.host_count}\n"
            f"Groups: {sum(len(dataset.groups) for dataset in inventory.hosts)}\n"
            f"Interfaces: {inventory.metadata.interface_count}\n"
            f"Mounts: {inventory.metadata.mount_count}\n"
            f"Import label: {self.import_options.import_label or 'none'}\n"
            f"Upsert mode: {self.import_options.upsert_mode}\n"
        )
        return SinkResult(
            kind=self.kind,
            content=content,
            metadata={
                "host_count": inventory.metadata.host_count,
                "group_count": sum(len(dataset.groups) for dataset in inventory.hosts),
                "interface_count": inventory.metadata.interface_count,
                "mount_count": inventory.metadata.mount_count,
                "dry_run": self.import_options.dry_run,
                "import_label": self.import_options.import_label,
                "upsert_mode": self.import_options.upsert_mode,
                "create_schema": self.import_options.create_schema,
                "fail_fast": self.import_options.fail_fast,
                "connection": _connection_summary(self.connection_params),
            },
            warnings=(
                SinkWarning(
                    code="dry_run_only",
                    message="Live PostgreSQL writes are not implemented yet; this sink currently reports an import plan only.",
                ),
            ),
        )


def write_postgres(inventory, connection_params=None, import_options=None):
    return PostgresSink(connection_params, import_options).write_inventory(inventory)
