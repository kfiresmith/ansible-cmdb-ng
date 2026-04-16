from dataclasses import dataclass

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


@dataclass(frozen=True)
class HostSummaryRecord:
    name: str
    fqdn: str
    main_ip: str
    os_name: str
    os_version: str
    system_type: str
    kernel: str
    arch_hardware: str
    arch_userspace: str
    virt_type: str
    virt_role: str
    cpu_type: str
    vcpus: int
    ram_gib: float
    root_disk_total_gib: float
    root_disk_free_gib: float


def normalize_host_summary(host):
    vcpus = host_vcpus(host)
    return HostSummaryRecord(
        name=host.get("name", "Unknown"),
        fqdn=host_fqdn(host),
        main_ip=host_main_ip(host),
        os_name=host_os_name(host),
        os_version=host_os_version(host),
        system_type=host_system_type(host),
        kernel=host_kernel(host),
        arch_hardware=host_arch_hardware(host),
        arch_userspace=host_arch_userspace(host),
        virt_type=host_virt_type(host),
        virt_role=host_virt_role(host),
        cpu_type=host_cpu_type(host),
        vcpus=int(vcpus) if str(vcpus).strip() else 0,
        ram_gib=float(host_ram_gib(host, decimals=1)),
        root_disk_total_gib=float(host_root_disk_total_gib(host)),
        root_disk_free_gib=float(host_root_disk_free_gib(host)),
    )


def normalized_host_summaries(hosts):
    return [
        normalize_host_summary(host)
        for _, host in sorted(hosts.items())
    ]
