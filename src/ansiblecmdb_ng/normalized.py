from dataclasses import dataclass

from ansiblecmdb_ng.presenter import (
    host_arch_hardware,
    host_arch_userspace,
    host_cpu_type,
    host_fqdn,
    host_groups,
    host_interface_details,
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


@dataclass(frozen=True)
class HostGroupRecord:
    name: str


@dataclass(frozen=True)
class HostAddressRecord:
    family: str
    address: str
    network: str
    netmask: str
    prefix: str
    scope: str


@dataclass(frozen=True)
class HostInterfaceRecord:
    name: str
    active: bool
    macaddress: str
    mtu: str
    interface_type: str
    ipv4_addresses: tuple
    ipv6_addresses: tuple


@dataclass(frozen=True)
class HostMountRecord:
    mount: str
    device: str
    fstype: str
    size_total_gib: float
    size_available_gib: float


@dataclass(frozen=True)
class HostProvenanceRecord:
    source: str
    context: str
    overwrite: bool
    keys: tuple
    hostvar_keys: tuple


@dataclass(frozen=True)
class HostDataset:
    summary: HostSummaryRecord
    groups: tuple
    interfaces: tuple
    mounts: tuple
    provenance: tuple


@dataclass(frozen=True)
class NormalizedInventoryMetadata:
    host_count: int
    hosts_with_provenance: int
    total_provenance_events: int
    interface_count: int
    mount_count: int


@dataclass(frozen=True)
class NormalizedInventory:
    metadata: NormalizedInventoryMetadata
    hosts: tuple

    @property
    def host_summaries(self):
        return tuple(host.summary for host in self.hosts)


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


def _normalize_ipv4_addresses(details):
    addresses = []
    primary = details.get("ipv4")
    if isinstance(primary, dict):
        addresses.append(primary)
    secondaries = details.get("ipv4_secondaries")
    if isinstance(secondaries, list):
        addresses.extend(
            secondary for secondary in secondaries if isinstance(secondary, dict)
        )
    return tuple(
        HostAddressRecord(
            family="ipv4",
            address=address.get("address", ""),
            network=address.get("network", ""),
            netmask=address.get("netmask", ""),
            prefix="",
            scope="",
        )
        for address in addresses
        if address.get("address")
    )


def _normalize_ipv6_addresses(details):
    addresses = details.get("ipv6")
    if not isinstance(addresses, list):
        return tuple()
    return tuple(
        HostAddressRecord(
            family="ipv6",
            address=address.get("address", ""),
            network="",
            netmask="",
            prefix=str(address.get("prefix", "")),
            scope=address.get("scope", ""),
        )
        for address in addresses
        if isinstance(address, dict) and address.get("address")
    )


def normalize_host_groups(host):
    return tuple(HostGroupRecord(name=name) for name in host_groups(host))


def normalize_host_interfaces(host):
    interfaces = []
    for iface in host_interface_details(host):
        details = iface.get("details")
        if not isinstance(details, dict):
            details = {}
        interfaces.append(
            HostInterfaceRecord(
                name=iface.get("name", "Unknown"),
                active=bool(details.get("active", False)),
                macaddress=details.get("macaddress", ""),
                mtu=str(details.get("mtu", "")) if details.get("mtu") is not None else "",
                interface_type=details.get("type", ""),
                ipv4_addresses=_normalize_ipv4_addresses(details),
                ipv6_addresses=_normalize_ipv6_addresses(details),
            )
        )
    return tuple(interfaces)


def normalize_host_mounts(host):
    facts = host.get("ansible_facts", {})
    mounts = facts.get("ansible_mounts", [])
    if not isinstance(mounts, list):
        return tuple()

    normalized = []
    for mount in mounts:
        if not isinstance(mount, dict):
            continue
        normalized.append(
            HostMountRecord(
                mount=mount.get("mount", ""),
                device=mount.get("device", ""),
                fstype=mount.get("fstype", ""),
                size_total_gib=round((mount.get("size_total", 0) or 0) / 1073741824.0, 1),
                size_available_gib=round((mount.get("size_available", 0) or 0) / 1073741824.0, 1),
            )
        )
    return tuple(normalized)


def normalize_host_provenance(hostname, merge_trace=None):
    trace = {} if merge_trace is None else merge_trace
    return tuple(
        HostProvenanceRecord(
            source=event.get("source", ""),
            context=event.get("context", ""),
            overwrite=bool(event.get("overwrite", False)),
            keys=tuple(event.get("keys", [])),
            hostvar_keys=tuple(event.get("hostvar_keys", [])),
        )
        for event in trace.get(hostname, [])
        if isinstance(event, dict)
    )


def normalize_host_dataset(host, provenance=()):
    return HostDataset(
        summary=normalize_host_summary(host),
        groups=normalize_host_groups(host),
        interfaces=normalize_host_interfaces(host),
        mounts=normalize_host_mounts(host),
        provenance=tuple(provenance),
    )


def _inventory_metadata(host_datasets):
    host_datasets = tuple(host_datasets)
    return NormalizedInventoryMetadata(
        host_count=len(host_datasets),
        hosts_with_provenance=sum(1 for host in host_datasets if host.provenance),
        total_provenance_events=sum(len(host.provenance) for host in host_datasets),
        interface_count=sum(len(host.interfaces) for host in host_datasets),
        mount_count=sum(len(host.mounts) for host in host_datasets),
    )


def normalize_inventory(hosts, merge_trace=None):
    host_datasets = tuple(
        normalize_host_dataset(
            host,
            provenance=normalize_host_provenance(hostname, merge_trace),
        )
        for hostname, host in sorted(hosts.items())
    )
    return NormalizedInventory(
        metadata=_inventory_metadata(host_datasets),
        hosts=host_datasets,
    )


def normalized_host_summaries(hosts, merge_trace=None):
    return list(normalize_inventory(hosts, merge_trace=merge_trace).host_summaries)


def normalized_host_datasets(hosts, merge_trace=None):
    return list(normalize_inventory(hosts, merge_trace=merge_trace).hosts)
