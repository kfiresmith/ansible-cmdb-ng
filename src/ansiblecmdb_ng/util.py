import copy
import os
import shutil
import stat


MERGE_RULES = {
    "dict+dict": "recurse into nested mappings",
    "list+list": "extend the existing list when overwrite is enabled",
    "set+set": "union the existing and incoming sets when overwrite is enabled",
    "type-mismatch": "replace the existing value with a copy of the incoming value when overwrite is enabled",
    "overwrite-false": "only populate missing keys and recurse into existing nested dicts",
}

MERGE_SOURCE_POLICIES = {
    "facts": {
        "overwrite": True,
        "description": "facts refresh the current host payload",
    },
    "inventory": {
        "overwrite": True,
        "description": "inventory entries define the current host and group baseline",
    },
    "ansible_inventory": {
        "overwrite": True,
        "description": "ansible-inventory output defines the current structured inventory baseline",
    },
    "structured_inventory": {
        "overwrite": True,
        "description": "built-in structured inventory fallback defines the current inventory baseline",
    },
    "dynamic_inventory": {
        "overwrite": True,
        "description": "dynamic inventory output defines the current inventory baseline",
    },
    "host_vars_all": {
        "overwrite": False,
        "description": "host_vars/all only fills missing values for every host",
    },
    "host_vars_host": {
        "overwrite": True,
        "description": "host-specific host_vars override earlier hostvars",
    },
    "group_vars_all": {
        "overwrite": False,
        "description": "group_vars/all only fills missing values for every host",
    },
    "group_vars_group": {
        "overwrite": False,
        "description": "group-specific group_vars only fill missing values after inventory parsing",
    },
}


def is_executable(path):
    """
    Determine whether `path` points to an executable file.
    """
    return stat.S_IXUSR & os.stat(path)[stat.ST_MODE]


def deepupdate(target, src, overwrite=True):
    """Merge ``src`` into ``target`` using the project's explicit rules.

    The merge behavior is intentionally simple and order-sensitive:

    - dict + dict: recurse into the nested mapping
    - list + list: extend the existing list
    - set + set: union the existing and incoming sets
    - any type mismatch: replace the existing value with the incoming value
    - overwrite=False: only fill missing keys, except nested dicts still recurse

    Examples:
    >>> t = {'name': 'Ferry', 'hobbies': ['programming', 'sci-fi']}
    >>> deepupdate(t, {'hobbies': ['gaming']})
    >>> print t
    {'name': 'Ferry', 'hobbies': ['programming', 'sci-fi', 'gaming']}
    """
    for k, v in src.items():
        if k not in target:
            target[k] = _copy_merge_value(v)
            continue

        if isinstance(v, dict) and isinstance(target[k], dict):
            deepupdate(target[k], v, overwrite=overwrite)
            continue

        if overwrite is not True:
            continue

        if isinstance(v, list) and isinstance(target[k], list):
            target[k].extend(v)
        elif isinstance(v, set) and isinstance(target[k], set):
            target[k].update(v)
        else:
            target[k] = _copy_merge_value(v)


def resolve_merge_overwrite(merge_context=None, overwrite=None):
    if overwrite is not None:
        return overwrite
    if merge_context in MERGE_SOURCE_POLICIES:
        return MERGE_SOURCE_POLICIES[merge_context]["overwrite"]
    return True


def _copy_merge_value(value):
    if isinstance(value, set):
        return value.copy()
    if isinstance(value, (list, dict)):
        return copy.deepcopy(value)
    return copy.copy(value)


def find_path(dirs, path_to_find):
    """
    Go through a bunch of dirs and see if dir+path_to_find exists there.
    Returns the first dir that matches. Otherwise, return None.
    """
    for dir in dirs:
        if os.path.exists(os.path.join(dir, path_to_find)):
            return dir
    return None


def ensure_text(value, encoding="utf8"):
    if isinstance(value, bytes):
        return value.decode(encoding)
    return value


def get_output_dir(params, default="cmdb"):
    if params is None:
        return os.path.abspath(default)
    return os.path.abspath(params.get("output_dir", default))


def copy_static_assets(data_dir, output_dir):
    static_src = os.path.join(data_dir, "static")
    static_dest = os.path.join(output_dir, "static")
    os.makedirs(output_dir, exist_ok=True)
    shutil.copytree(static_src, static_dest, dirs_exist_ok=True)


def to_bool(s):
    """
    Convert string `s` into a boolean. `s` can be 'true', 'True', 1, 'false',
    'False', 0.

    Examples:

    >>> to_bool("true")
    True
    >>> to_bool("0")
    False
    >>> to_bool(True)
    True
    """
    if isinstance(s, bool):
        return s
    elif s.lower() in ['true', '1']:
        return True
    elif s.lower() in ['false', '0']:
        return False
    else:
        raise ValueError("Can't cast '%s' to bool" % (s))
