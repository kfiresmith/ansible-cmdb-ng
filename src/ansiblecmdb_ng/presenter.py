def _facts(host):
    return host.get('ansible_facts', {})


def _name(host):
    return host.get('name', '')


def _hostvars(host):
    return host.get('hostvars', {})


def host_fqdn(host):
    return _facts(host).get('ansible_fqdn', '')


def host_main_ip(host):
    facts = _facts(host)
    if facts.get('ansible_os_family', '') == 'Windows':
        ipv4_addresses = [ip for ip in facts.get('ansible_ip_addresses', []) if ':' not in ip]
        if ipv4_addresses:
            return ipv4_addresses[0]
        return ''
    return facts.get('ansible_default_ipv4', {}).get('address', '')


def host_all_ipv4(host):
    facts = _facts(host)
    if facts.get('ansible_os_family', '') == 'Windows':
        return [ip for ip in facts.get('ansible_ip_addresses', []) if ':' not in ip]
    return facts.get('ansible_all_ipv4_addresses', [])


def host_all_ipv6(host):
    return _facts(host).get('ansible_all_ipv6_addresses', [])


def host_groups(host):
    return sorted(host.get('groups', []))


def host_dtap(host):
    return _hostvars(host).get('dtap', '')


def host_customer(host):
    return _hostvars(host).get('cust', '')


def host_os(host):
    facts = _facts(host)
    if facts.get('ansible_distribution', '') == 'OpenBSD':
        return '{0} {1}'.format(
            facts.get('ansible_distribution', ''),
            facts.get('ansible_distribution_release', ''),
        ).strip()
    return '{0} {1}'.format(
        facts.get('ansible_distribution', ''),
        facts.get('ansible_distribution_version', ''),
    ).strip()


def host_os_name(host):
    return _facts(host).get('ansible_distribution', '')


def host_os_version(host):
    facts = _facts(host)
    if facts.get('ansible_distribution', '') == 'OpenBSD':
        return facts.get('ansible_distribution_release', '')
    return facts.get('ansible_distribution_version', '')


def _default_ipv4_value(host, key):
    return _facts(host).get('ansible_default_ipv4', {}).get(key, '')


def host_architecture(host, separator='/'):
    facts = _facts(host)
    return '{0}{1}{2}'.format(
        facts.get('ansible_architecture', 'Unk'),
        separator,
        facts.get('ansible_userspace_architecture', 'Unk'),
    )


def host_arch_hardware(host):
    return _facts(host).get('ansible_architecture', '')


def host_arch_userspace(host):
    return _facts(host).get('ansible_userspace_architecture', '')


def _memory_gb(host, key_path):
    value = _facts(host)
    for key in key_path:
        value = value.get(key, {})
    if isinstance(value, dict):
        value = 0
    return '%0.0fg' % (int(value) / 1000.0)


def host_processor_count(host):
    return str(_facts(host).get('ansible_processor_count', 0))


def host_virtualization(host, separator='/', default='Unk'):
    facts = _facts(host)
    return '{0}{1}{2}'.format(
        facts.get('ansible_virtualization_type', default),
        separator,
        facts.get('ansible_virtualization_role', default),
    )


def host_virt_type(host, default='?'):
    return _facts(host).get('ansible_virtualization_type', default)


def host_virt_role(host, default='?'):
    return _facts(host).get('ansible_virtualization_role', default)


def host_cpu_type(host):
    cpu_type = _facts(host).get('ansible_processor', 0)
    if isinstance(cpu_type, list) and cpu_type:
        return cpu_type[-1]
    return ''


def host_vcpus(host):
    facts = _facts(host)
    if facts.get('ansible_distribution', '') == 'OpenBSD':
        return '0'
    return str(facts.get('ansible_processor_vcpus', facts.get('ansible_processor_cores', 0)))


def host_ram_gib(host, decimals=1):
    return ('%0.' + str(decimals) + 'f') % (int(_facts(host).get('ansible_memtotal_mb', 0)) / 1024.0)


def host_system_type(host):
    return _facts(host).get('ansible_system', '')


def host_kernel(host):
    return _facts(host).get('ansible_kernel', '')


def host_interface_count(host):
    return len(_facts(host).get('ansible_interfaces', []))


def host_comment(host):
    return _hostvars(host).get('comment', '')


def host_external_id(host):
    return _hostvars(host).get('ext_id', '')


def host_gathered_iso8601(host):
    return _facts(host).get('ansible_date_time', {}).get('iso8601', '')


def host_product_name(host):
    return _facts(host).get('ansible_product_name', '')


def host_product_serial(host):
    return _facts(host).get('ansible_product_serial', '')


def host_physdisk_sizes(host):
    devices = _facts(host).get('ansible_devices', {})
    if not isinstance(devices, dict):
        return []
    return [
        '{0}: {1}'.format(name, info.get('size', ''))
        for name, info in sorted(devices.items())
        if not str(name).startswith('loop')
    ]


def host_ipv4_network_rows(host):
    rows = []
    for iface_name in sorted(_facts(host).get('ansible_interfaces', [])):
        if not isinstance(iface_name, str):
            continue
        iface = _facts(host).get('ansible_{0}'.format(iface_name), {})
        if not isinstance(iface, dict):
            continue

        networks = []
        primary = iface.get('ipv4')
        if isinstance(primary, dict):
            networks.append(primary)
        secondaries = iface.get('ipv4_secondaries') or []
        if isinstance(secondaries, list):
            networks.extend([secondary for secondary in secondaries if isinstance(secondary, dict)])

        for network in networks:
            address = network.get('address')
            if not address:
                continue
            rows.append(
                {
                    'interface': iface_name,
                    'address': address,
                    'network': network.get('network', ''),
                    'netmask': network.get('netmask', ''),
                }
            )
    return rows


def host_interface_details(host):
    interfaces = _facts(host).get('ansible_interfaces', [])
    if not interfaces:
        return []

    if isinstance(interfaces[0], str):
        details = []
        for iface_name in sorted(interfaces):
            details.append(
                {
                    'name': iface_name,
                    'details': _facts(host).get('ansible_{0}'.format(iface_name)),
                }
            )
        return details

    if isinstance(interfaces[0], dict):
        return [
            {
                'name': iface.get('interface_name', 'Unknown'),
                'details': iface,
            }
            for iface in interfaces
            if isinstance(iface, dict)
        ]

    return []


def host_ipv4_overview_rows(host):
    if _facts(host).get('ansible_os_family', '') == 'Windows':
        return []
    return host_ipv4_network_rows(host)


def host_interface_detail_rows(host):
    rows = []
    for iface in host_interface_details(host):
        details = iface.get('details')
        if not isinstance(details, dict):
            details = 'No information available'
        rows.append({'label': iface.get('name', 'Unknown'), 'value': details})
    return rows


def host_general_rows(host):
    facts = _facts(host)
    return [
        {'label': 'Node name', 'value': facts.get('ansible_nodename', '')},
        {'label': 'Form factor', 'value': facts.get('ansible_form_factor', '')},
        {'label': 'Virtualization role', 'value': facts.get('ansible_virtualization_role', '')},
        {'label': 'Virtualization type', 'value': facts.get('ansible_virtualization_type', '')},
    ]


def host_hardware_rows(host):
    facts = _facts(host)
    cpu_type = host_cpu_type(host)
    return [
        {'label': 'Vendor', 'value': facts.get('ansible_system_vendor', '')},
        {'label': 'Product name', 'value': facts.get('ansible_product_name', '')},
        {'label': 'Product serial', 'value': facts.get('ansible_product_serial', '')},
        {'label': 'Architecture', 'value': facts.get('ansible_architecture', '')},
        {'label': 'Form factor', 'value': facts.get('ansible_form_factor', '')},
        {'label': 'Virtualization role', 'value': facts.get('ansible_virtualization_role', '')},
        {'label': 'Virtualization type', 'value': facts.get('ansible_virtualization_type', '')},
        {'label': 'Machine', 'value': facts.get('ansible_machine', '')},
        {
            'label': 'Processor type',
            'value': cpu_type,
            'link': 'https://www.cpubenchmark.net/cpu.php?cpu={0}'.format(cpu_type) if cpu_type else None,
        },
        {'label': 'Processor count', 'value': facts.get('ansible_processor_count', '')},
        {'label': 'Processor cores', 'value': facts.get('ansible_processor_cores', '')},
        {'label': 'Processor threads per core', 'value': facts.get('ansible_processor_threads_per_core', '')},
        {'label': 'Processor virtual CPUs', 'value': facts.get('ansible_processor_vcpus', '')},
        {'label': 'Mem total mb', 'value': facts.get('ansible_memtotal_mb', '')},
        {'label': 'Mem free mb', 'value': facts.get('ansible_memfree_mb', '')},
        {'label': 'Swap total mb', 'value': facts.get('ansible_swaptotal_mb', '')},
        {'label': 'Swap free mb', 'value': facts.get('ansible_swapfree_mb', '')},
    ]


def host_os_rows(host):
    facts = _facts(host)
    return [
        {'label': 'System', 'value': facts.get('ansible_system', '')},
        {'label': 'OS Family', 'value': facts.get('ansible_os_family', '')},
        {'label': 'Distribution', 'value': facts.get('ansible_distribution', '')},
        {'label': 'Distribution version', 'value': facts.get('ansible_distribution_version', '')},
        {'label': 'Distribution release', 'value': facts.get('ansible_distribution_release', '')},
        {'label': 'Kernel', 'value': facts.get('ansible_kernel', '')},
        {'label': 'Userspace bits', 'value': facts.get('ansible_userspace_bits', '')},
        {'label': 'Userspace_architecture', 'value': facts.get('ansible_userspace_architecture', '')},
        {'label': 'Date time', 'value': facts.get('ansible_date_time', {}).get('iso8601', '')},
        {'label': 'Locale / Encoding', 'value': facts.get('ansible_env', {}).get('LC_ALL', 'Unknown')},
        {'label': 'SELinux', 'value': facts.get('ansible_selinux', 'Unknown')},
        {'label': 'Package manager', 'value': facts.get('ansible_pkg_mgr', '')},
    ]


def host_network_summary_rows(host):
    facts = _facts(host)
    return [
        {'label': 'Hostname', 'value': facts.get('ansible_hostname', '')},
        {'label': 'Domain', 'value': facts.get('ansible_domain', '')},
        {'label': 'FQDN', 'value': host_fqdn(host)},
        {'label': 'All IPv4', 'value': '<br>'.join(host_all_ipv4(host))},
        {'label': 'All IPv6', 'value': '<br>'.join(host_all_ipv6(host))},
    ]


def host_network_detail_rows(host):
    facts = _facts(host)
    return [
        {'label': 'Hostname', 'value': facts.get('ansible_hostname', '')},
        {'label': 'Domain', 'value': facts.get('ansible_domain', '')},
        {'label': 'FQDN', 'value': host_fqdn(host)},
        {'label': 'Main IP', 'value': host_main_ip(host)},
        {'label': 'All IPv4', 'value': host_all_ipv4(host)},
        {'label': 'All IPv6', 'value': host_all_ipv6(host)},
    ]


def host_storage_rows(host):
    facts = _facts(host)
    devices = facts.get('ansible_devices', {})
    mounts = facts.get('ansible_mounts', [])

    if not isinstance(devices, (dict, list)):
        devices = {}
    if not isinstance(mounts, list):
        mounts = []

    return [
        {'label': 'Devices', 'value': devices},
        {'label': 'Mounts', 'value': mounts},
    ]


def host_custom_var_rows(host):
    return [{'label': key, 'value': value} for key, value in sorted(_hostvars(host).items())]


def host_local_facts(host):
    local_facts = _facts(host).get('ansible_local', {})
    if isinstance(local_facts, dict):
        return local_facts
    return {}


def host_facter_facts(host):
    facter_facts = {}
    for key, value in sorted(_facts(host).items()):
        if isinstance(key, str) and key.startswith('facter_'):
            facter_facts[key] = value
    return facter_facts


def host_custom_facts(host):
    custom_facts = host.get('custom_facts', {})
    if isinstance(custom_facts, dict):
        return custom_facts
    return {}


def host_disk_avail(host):
    mounts = _facts(host).get('ansible_mounts', [])
    values = []
    for mount in mounts:
        size_available = mount.get('size_available')
        if size_available is not None and size_available > 1:
            values.append('{0:0.1f}g'.format(size_available / 1048576000))
    return ', '.join(values)


def _root_mount(host):
    for mount in _facts(host).get('ansible_mounts', []):
        if mount.get('mount') == '/':
            return mount
    return {}


def host_root_disk_total_gib(host):
    return round(_root_mount(host).get('size_total', 0) / 1073741824.0, 1)


def host_root_disk_free_gib(host):
    return round(_root_mount(host).get('size_available', 0) / 1073741824.0, 1)


def _usage_bar(used, total, divisor):
    if total is None or total < 0:
        return None

    used = 0 if used is None else used

    if total == 0:
        return {
            'sort_used': '0',
            'used_percent': 0,
            'detail_used': 0,
            'detail_total': 0,
        }

    return {
        'sort_used': '%f' % (float(used) / total),
        'used_percent': float(used) / total * 100,
        'detail_used': round(used / divisor, 1),
        'detail_total': round(total / divisor, 1),
    }


def host_memory_usage_bar(host):
    memory_mb = _facts(host).get('ansible_memory_mb', {})
    used = memory_mb.get('nocache', {}).get('used', 0)
    total = memory_mb.get('real', {}).get('total', 0)
    return _usage_bar(used, total, 1024.0)


def host_swap_usage_bar(host):
    memory_mb = _facts(host).get('ansible_memory_mb', {})
    used = memory_mb.get('swap', {}).get('used', 0)
    total = memory_mb.get('swap', {}).get('total', 0)
    return _usage_bar(used, total, 1024.0)


def _disk_usage_mounts(host):
    mounts = _facts(host).get('ansible_mounts', [])
    if not isinstance(mounts, list):
        return []

    visible_mounts = []
    for mount in mounts:
        if not isinstance(mount, dict):
            continue
        mount_name = mount.get('mount')
        if not mount_name or mount_name.startswith('/snap/'):
            continue
        visible_mounts.append(mount)

    return sorted(visible_mounts, key=lambda mount: mount.get('mount', ''))


def host_disk_usage_bars(host):
    usage_bars = []
    for mount in _disk_usage_mounts(host):
        mount_name = mount.get('mount')

        size_total = mount.get('size_total', 0) or 0
        size_available = mount.get('size_available', 0) or 0
        usage = _usage_bar(size_total - size_available, size_total, 1073741824.0)
        if usage is None:
            continue
        usage['mount'] = mount_name
        usage_bars.append(usage)

    return usage_bars


def summary_columns(include_mac=False):
    columns = [
        {'title': 'Name', 'id': 'name', 'visible': True, 'field': _name},
        {'title': 'OS', 'id': 'os', 'visible': True, 'field': host_os},
        {'title': 'IP', 'id': 'ip', 'visible': True, 'field': host_main_ip},
        {'title': 'Arch', 'id': 'arch', 'visible': True, 'field': lambda h: host_architecture(h, separator='/')},
        {'title': 'Mem', 'id': 'mem', 'visible': True, 'field': lambda h: _memory_gb(h, ('ansible_memtotal_mb',))},
        {'title': 'MemFree', 'id': 'memfree', 'visible': True, 'field': lambda h: _memory_gb(h, ('ansible_memfree_mb',))},
        {'title': 'MemUsed', 'id': 'memused', 'visible': True, 'field': lambda h: _memory_gb(h, ('ansible_memory_mb', 'real', 'used'))},
        {'title': 'CPUs', 'id': 'cpus', 'visible': True, 'field': host_processor_count},
        {'title': 'Virt', 'id': 'virt', 'visible': True, 'field': lambda h: host_virtualization(h, separator='/', default='Unk')},
        {'title': 'Disk avail', 'id': 'disk_avail', 'visible': True, 'field': host_disk_avail},
    ]
    if include_mac:
        columns.insert(3, {'title': 'Mac', 'id': 'mac', 'visible': True, 'field': lambda h: _default_ipv4_value(h, 'macaddress')})
    return columns


def select_columns(columns, selected_ids=None):
    if selected_ids is None:
        return list(columns)

    selected = set(selected_ids)
    visible_columns = []
    for column in columns:
        if column['id'] in selected:
            visible_columns.append(column)
    return visible_columns


def column_values(host, columns):
    return [column['field'](host) for column in columns]


def column_widths(hosts, columns):
    widths = {column['title']: len(column['title']) for column in columns}
    for host in hosts.values():
        for column, value in zip(columns, column_values(host, columns)):
            widths[column['title']] = max(widths[column['title']], len(value))
    return widths
