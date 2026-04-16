import argparse
import ast
import logging
import os
import sys
import warnings
from pathlib import Path

import ansiblecmdb_ng
import ansiblecmdb_ng.ihateyaml as ihateyaml
import ansiblecmdb_ng.util as util
from ansiblecmdb_ng.version import PROJECT_URL, get_version


def get_logger():
    """
    Instantiate a logger.
    """
    root = logging.getLogger()
    root.setLevel(logging.WARNING)
    if not any(isinstance(handler, logging.StreamHandler) for handler in root.handlers):
        ch = logging.StreamHandler(sys.stderr)
        ch.setLevel(logging.DEBUG)
        ch.setFormatter(logging.Formatter("%(message)s"))
        root.addHandler(ch)
    return root


def get_data_dir():
    """
    Find out our installation prefix and data directory. These can be in
    different places depending on how ansible-cmdb-ng was installed.
    """
    package_data_dir = Path(ansiblecmdb_ng.__file__).resolve().parent / "data"
    data_dir_paths = [
        package_data_dir,
        Path(sys.argv[0]).resolve().parent.parent / "lib" / "ansiblecmdb_ng" / "data",
        Path("/usr/local/lib/ansiblecmdb_ng/data"),
        Path("/usr/lib/ansiblecmdb_ng/data"),
    ]

    data_dir = util.find_path([str(path) for path in data_dir_paths], "tpl/html_fancy.tpl")
    if not data_dir:
        msg = "Couldn't find the data dir for the templates. I tried: {0}\n".format(
            ", ".join(str(path) for path in data_dir_paths)
        )
        sys.stderr.write(msg)
        raise SystemExit(1)

    return data_dir


def get_hosts_files(option, log):
    """
    Find out the location of the inventory file(s). This looks in multiple
    places such as the `-i` option, current dir and ansible configuration
    files. The first match is returned as a list.
    """
    if option:
        return [entry.strip() for entry in option.split(",") if entry.strip()]

    if os.path.isfile("hosts"):
        return ["hosts"]

    config_locations = [".", "/etc/ansible/"]
    config_dir = util.find_path(config_locations, "ansible.cfg")
    log.debug("config_dir = %s", config_dir)
    if not config_dir:
        return None

    with open(os.path.join(config_dir, "ansible.cfg"), "r", encoding="utf8") as cf:
        for line in cf:
            stripped = line.strip()
            if stripped.startswith("inventory") or stripped.startswith("hostfile"):
                return [stripped.split("=", 1)[1].strip()]

    return None


def get_cust_cols(path):
    """
    Load custom column definitions.
    """
    required_keys = ["title", "id", "sType", "visible"]

    with open(path, "r", encoding="utf8") as f:
        try:
            cust_cols = ast.literal_eval(f.read())
        except Exception as err:
            sys.stderr.write("Invalid custom columns file: {}\n".format(path))
            sys.stderr.write("{}\n".format(err))
            raise SystemExit(1)

    for col in cust_cols:
        for required_key in required_keys:
            if required_key not in col:
                sys.stderr.write(
                    "Missing required key '{}' in custom column {}\n".format(required_key, col)
                )
                raise SystemExit(1)
        if "jsonxs" not in col and "tpl" not in col:
            sys.stderr.write(
                "You need to specify 'jsonxs' or 'tpl' for custom column {}\n".format(col)
            )
            raise SystemExit(1)

    return cust_cols


def parse_user_params(user_params):
    """
    Parse the user params (-p/--params) and return them as a dict.
    """
    if not user_params:
        return {}

    params = {}
    try:
        for param in user_params.split(","):
            if not param:
                continue
            param_key, param_value = param.split("=", 1)
            params[param_key] = param_value
    except ValueError:
        sys.stderr.write(
            "Invalid params specified. Should be in format: <key=value>[,<key=value>..]\n"
        )
        raise SystemExit(1)

    return params


def parse_exclude_vars(value):
    """
    Parse a comma-separated exclude var option into a list of patterns.
    """
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def load_exclude_vars_file(path):
    """
    Load exclude-var patterns from a YAML, JSON, or plain-text file.
    """
    with open(path, "r", encoding="utf8") as fh:
        contents = fh.read()

    try:
        data = ihateyaml.safe_load(contents)
    except Exception:
        data = None

    if isinstance(data, dict):
        for key in ("exclude_vars", "patterns", "vars"):
            value = data.get(key)
            if isinstance(value, list):
                return [str(item).strip() for item in value if str(item).strip()]
            if isinstance(value, str):
                return [item.strip() for item in value.split(",") if item.strip()]
        raise SystemExit(
            "Invalid exclude vars file: {}\nExpected a list or a mapping with 'exclude_vars'.\n".format(
                path
            )
        )

    if isinstance(data, list):
        return [str(item).strip() for item in data if str(item).strip()]

    if isinstance(data, str):
        return [item.strip() for item in data.split(",") if item.strip()]

    patterns = []
    for line in contents.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        patterns.append(stripped)
    return patterns


def resolve_exclude_vars(option_value=None, file_path=None):
    """
    Merge exclude var patterns from CLI and an optional file.
    """
    patterns = parse_exclude_vars(option_value)
    if file_path:
        patterns.extend(load_exclude_vars_file(file_path))
    return patterns


def build_parser(version):
    parser = argparse.ArgumentParser(
        prog="ansible-cmdb-ng",
        usage="%(prog)s [option] <dir> [<dir> ...] > output.html",
        description="Generate host overview from ansible fact gathering output.",
    )
    parser.add_argument("fact_dirs", nargs="+", help="Directories containing fact files")
    parser.add_argument(
        "-t",
        "--template",
        dest="template",
        default="html_fancy",
        help="Template to use. Default is 'html_fancy'",
    )
    parser.add_argument(
        "-i",
        "--inventory",
        dest="inventory",
        default=None,
        help="Inventory to read extra info from",
    )
    parser.add_argument(
        "-f",
        "--fact-cache",
        dest="fact_cache",
        action="store_true",
        default=False,
        help="<dir> contains fact-cache files",
    )
    parser.add_argument(
        "-p",
        "--params",
        dest="params",
        default=None,
        help="Params to send to template",
    )
    parser.add_argument(
        "-d",
        "--debug",
        dest="debug",
        action="store_true",
        default=False,
        help="Show debug output",
    )
    parser.add_argument(
        "-q",
        "--quiet",
        dest="quiet",
        action="store_true",
        default=False,
        help="Don't report warnings",
    )
    parser.add_argument(
        "-c",
        "--columns",
        dest="columns",
        default=None,
        help="Show only given columns",
    )
    parser.add_argument(
        "-C",
        "--cust-cols",
        dest="cust_cols",
        default=None,
        help="Path to a custom columns definition file",
    )
    parser.add_argument(
        "-l",
        "--limit",
        dest="limit",
        default=None,
        help="Limit hosts to pattern",
    )
    parser.add_argument(
        "--exclude-cols",
        dest="exclude_columns",
        default=None,
        help="Exclude cols from output",
    )
    parser.add_argument(
        "--exclude-vars",
        dest="exclude_vars",
        default=None,
        help="Exclude host/group vars by name or glob pattern",
    )
    parser.add_argument(
        "--exclude-vars-file",
        dest="exclude_vars_file",
        default=None,
        help="Load host/group var exclusions from a YAML, JSON, or text file",
    )
    parser.add_argument(
        "--version",
        action="version",
        version="%(prog)s v{0}".format(version),
    )
    return parser


def render_output(options, fact_dirs, params, hosts_files, log, data_dir, exclude_vars=None):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        from mako import exceptions

    import ansiblecmdb_ng.render as render

    tpl_dir = os.path.join(data_dir, "tpl")
    ansible = ansiblecmdb_ng.Ansible(
        fact_dirs,
        hosts_files,
        options.fact_cache,
        limit=options.limit,
        debug=options.debug,
        exclude_vars=exclude_vars or [],
    )

    renderer = render.Render(options.template, [".", tpl_dir])
    if renderer.tpl_file is None:
        sys.stderr.write(
            "Template '{0}' not found at any of \n  {1}\n".format(
                options.template, "\n  ".join(renderer.tpl_possibilities)
            )
        )
        return 1

    try:
        render_params = dict(params)
        render_params.setdefault("merge_trace", ansible.get_merge_trace())
        output = renderer.render(ansible.get_hosts(), render_params)
        if output:
            if isinstance(output, str):
                sys.stdout.write(output.lstrip())
            else:
                sys.stdout.buffer.write(output.lstrip())
    except Exception as err:
        full_err = exceptions.text_error_template().render().replace("\n", "\n    ")
        debug_cmd = "{0} -d {1}".format(sys.argv[0], " ".join(sys.argv[1:]))
        debug_txt = (
            "Whoops, it looks like something went wrong while rendering the template.\n\n"
            "The reported error was: {0}: {1}\n\nThe full error was:{2}\n"
            "The output is probably not correct.\n\n".format(err.__class__.__name__, err, full_err)
        )
        if err.__class__.__name__ == "KeyError":
            debug_txt += "!!! This is probably a problem with missing information in your host facts\n\n"
        if not options.debug:
            debug_txt += (
                "You can re-run ansible-cmdb-ng with the -d switch to turn on debugging\n"
                "to get an insight in what might be going wrong:\n\n"
                "  {0}\n\n".format(debug_cmd)
            )
        debug_txt += """\
You can report a bug on the project tracker:

  {0}

Please include the debugging output (-d switch) in the report!

If you can, also include the hosts file and the facts file for the last host
that rendered properly ('Rendering host...' in the output).
""".format(PROJECT_URL)
        sys.stderr.write(debug_txt)
        return 1

    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    log = get_logger()
    version = get_version()
    parser = build_parser(version)
    options = parser.parse_args(argv)

    if options.quiet:
        log.setLevel(logging.ERROR)
    elif options.debug:
        log.setLevel(logging.DEBUG)

    data_dir = get_data_dir()
    hosts_files = get_hosts_files(options.inventory, log)
    exclude_vars = resolve_exclude_vars(options.exclude_vars, options.exclude_vars_file)

    cust_cols = []
    if options.cust_cols is not None:
        cust_cols = get_cust_cols(options.cust_cols)

    params = {
        "lib_dir": data_dir,
        "data_dir": data_dir,
        "version": version,
        "log": log,
        "columns": None,
        "exclude_columns": None,
        "cust_cols": cust_cols,
    }
    params.update(parse_user_params(options.params))
    if options.columns is not None:
        params["columns"] = [col for col in options.columns.split(",") if col]
    if options.exclude_columns is not None:
        params["exclude_columns"] = [col for col in options.exclude_columns.split(",") if col]

    log.debug("data_dir = %s", data_dir)
    log.debug("tpl_dir = %s", os.path.join(data_dir, "tpl"))
    log.debug("inventory files = %s", hosts_files)
    log.debug("template params = %s", params)
    log.debug("excluded host/group vars = %s", exclude_vars)

    return render_output(
        options,
        options.fact_dirs,
        params,
        hosts_files,
        log,
        data_dir,
        exclude_vars=exclude_vars,
    )


if __name__ == "__main__":
    raise SystemExit(main())
