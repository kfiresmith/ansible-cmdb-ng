def _facts(host):
    return host.get('ansible_facts', {})


def _name(host):
    return host.get('name', '')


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
