<%
from ansiblecmdb_ng.presenter import (
    host_arch_hardware,
    host_arch_userspace,
    host_cpu_type,
    host_fqdn,
    host_kernel,
    host_main_ip,
    host_os_name,
    host_os_version,
    host_ram_gib,
    host_root_disk_free_gib,
    host_root_disk_total_gib,
    host_system_type,
    host_vcpus,
    host_virt_role,
    host_virt_type,
)
%>
DROP TABLE IF EXISTS hosts;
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

% for hostname, host in sorted(hosts.items()):
    INSERT INTO hosts (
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
        "${host.get('name', 'Unknown')}",
        "${host_fqdn(host)}",
        "${host_main_ip(host)}",
        "${host_os_name(host)}",
        "${host_os_version(host)}",
        "${host_system_type(host)}",
        "${host_kernel(host)}",
        "${host_arch_hardware(host)}",
        "${host_arch_userspace(host)}",
        "${host_virt_type(host)}",
        "${host_virt_role(host)}",
        "${host_cpu_type(host)}",
        ${host_vcpus(host)},
        ${host_ram_gib(host, decimals=1)},
        ${host_root_disk_total_gib(host)},
        ${host_root_disk_free_gib(host)}
    );
%endfor
