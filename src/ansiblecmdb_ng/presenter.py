def _facts(host):
    return host.get('ansible_facts', {})


def _name(host):
    return host.get('name', '')


def _distribution(host):
    facts = _facts(host)
    return '{0} {1}'.format(
        facts.get('ansible_distribution', ''),
        facts.get('ansible_distribution_version', ''),
    ).strip()


def _default_ipv4_value(host, key):
    return _facts(host).get('ansible_default_ipv4', {}).get(key, '')


def _architecture(host):
    facts = _facts(host)
    return '{0}/{1}'.format(
        facts.get('ansible_architecture', 'Unk'),
        facts.get('ansible_userspace_architecture', 'Unk'),
    )


def _memory_gb(host, key_path):
    value = _facts(host)
    for key in key_path:
        value = value.get(key, {})
    if isinstance(value, dict):
        value = 0
    return '%0.0fg' % (int(value) / 1000.0)


def _processor_count(host):
    return str(_facts(host).get('ansible_processor_count', 0))


def _virtualization(host):
    facts = _facts(host)
    return '{0}/{1}'.format(
        facts.get('ansible_virtualization_type', 'Unk'),
        facts.get('ansible_virtualization_role', 'Unk'),
    )


def _disk_avail(host):
    mounts = _facts(host).get('ansible_mounts', [])
    values = []
    for mount in mounts:
        size_available = mount.get('size_available')
        if size_available is not None and size_available > 1:
            values.append('{0:0.1f}g'.format(size_available / 1048576000))
    return ', '.join(values)


def summary_columns(include_mac=False):
    columns = [
        {'title': 'Name', 'id': 'name', 'visible': True, 'field': _name},
        {'title': 'OS', 'id': 'os', 'visible': True, 'field': _distribution},
        {'title': 'IP', 'id': 'ip', 'visible': True, 'field': lambda h: _default_ipv4_value(h, 'address')},
        {'title': 'Arch', 'id': 'arch', 'visible': True, 'field': _architecture},
        {'title': 'Mem', 'id': 'mem', 'visible': True, 'field': lambda h: _memory_gb(h, ('ansible_memtotal_mb',))},
        {'title': 'MemFree', 'id': 'memfree', 'visible': True, 'field': lambda h: _memory_gb(h, ('ansible_memfree_mb',))},
        {'title': 'MemUsed', 'id': 'memused', 'visible': True, 'field': lambda h: _memory_gb(h, ('ansible_memory_mb', 'real', 'used'))},
        {'title': 'CPUs', 'id': 'cpus', 'visible': True, 'field': _processor_count},
        {'title': 'Virt', 'id': 'virt', 'visible': True, 'field': _virtualization},
        {'title': 'Disk avail', 'id': 'disk_avail', 'visible': True, 'field': _disk_avail},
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
