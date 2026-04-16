<%
from ansiblecmdb_ng.normalized import normalize_inventory
inventory = normalize_inventory(hosts)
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

% for dataset in inventory.hosts:
    <% host = dataset.summary %>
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
        "${host.name}",
        "${host.fqdn}",
        "${host.main_ip}",
        "${host.os_name}",
        "${host.os_version}",
        "${host.system_type}",
        "${host.kernel}",
        "${host.arch_hardware}",
        "${host.arch_userspace}",
        "${host.virt_type}",
        "${host.virt_role}",
        "${host.cpu_type}",
        ${host.vcpus},
        ${host.ram_gib},
        ${host.root_disk_total_gib},
        ${host.root_disk_free_gib}
    );
%endfor
