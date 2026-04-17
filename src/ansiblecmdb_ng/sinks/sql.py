from ansiblecmdb_ng.sinks.base import BaseSink
from ansiblecmdb_ng.sink import SinkResult


HOST_TABLE_SCHEMA = """DROP TABLE IF EXISTS hosts;
CREATE TABLE hosts (
    name VARCHAR(255),
    fqdn VARCHAR(255),
    main_ip VARCHAR(15),
    os_name VARCHAR(80),
    os_version VARCHAR(40),
    system_type VARCHAR(40),
    kernel VARCHAR(40),
    arch_hardware VARCHAR(12),
    arch_userspace VARCHAR(12),
    virt_type VARCHAR(20),
    virt_role VARCHAR(20),
    cpu_type VARCHAR(60),
    vcpus INT,
    ram FLOAT,
    disk_total FLOAT,
    disk_free FLOAT
);
"""


def _sql_text(value):
    return "'{0}'".format(str(value).replace("'", "''"))


def _sql_number(value):
    return str(value)


def _render_host_insert(summary):
    return """INSERT INTO hosts (
    name,
    fqdn,
    main_ip,
    os_name,
    os_version,
    system_type,
    kernel,
    arch_hardware,
    arch_userspace,
    virt_type,
    virt_role,
    cpu_type,
    vcpus,
    ram,
    disk_total,
    disk_free
) VALUES (
    {name},
    {fqdn},
    {main_ip},
    {os_name},
    {os_version},
    {system_type},
    {kernel},
    {arch_hardware},
    {arch_userspace},
    {virt_type},
    {virt_role},
    {cpu_type},
    {vcpus},
    {ram_gib},
    {root_disk_total_gib},
    {root_disk_free_gib}
);""".format(
        name=_sql_text(summary.name),
        fqdn=_sql_text(summary.fqdn),
        main_ip=_sql_text(summary.main_ip),
        os_name=_sql_text(summary.os_name),
        os_version=_sql_text(summary.os_version),
        system_type=_sql_text(summary.system_type),
        kernel=_sql_text(summary.kernel),
        arch_hardware=_sql_text(summary.arch_hardware),
        arch_userspace=_sql_text(summary.arch_userspace),
        virt_type=_sql_text(summary.virt_type),
        virt_role=_sql_text(summary.virt_role),
        cpu_type=_sql_text(summary.cpu_type),
        vcpus=_sql_number(summary.vcpus),
        ram_gib=_sql_number(summary.ram_gib),
        root_disk_total_gib=_sql_number(summary.root_disk_total_gib),
        root_disk_free_gib=_sql_number(summary.root_disk_free_gib),
    )


def render_sql_inventory(inventory):
    return SQLSink().write_inventory(inventory).content


def render_sql_inventory_result(inventory):
    return SQLSink().write_inventory(inventory)


def render_sql_sink(sink_context):
    return SQLSink().write_context(sink_context).content


def render_sql_sink_result(sink_context):
    return SQLSink().write_context(sink_context)


class SQLSink(BaseSink):
    kind = "sql"

    def write_inventory(self, inventory):
        statements = [HOST_TABLE_SCHEMA.rstrip()]
        for dataset in inventory.hosts:
            statements.append(_render_host_insert(dataset.summary))
        content = "\n\n".join(statements) + "\n"
        return SinkResult(
            kind=self.kind,
            content=content,
            metadata={
                "host_count": inventory.metadata.host_count,
                "statement_count": len(inventory.hosts) + 2,
            },
            warnings=(),
        )
