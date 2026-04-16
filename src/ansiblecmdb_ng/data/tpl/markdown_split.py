#!/usr/bin/env python

import os
import codecs
import warnings
from ansiblecmdb_ng.util import ensure_text, get_output_dir


def render(hosts, vars=None, tpl_dirs=None):
    vars = {} if vars is None else vars
    tpl_dirs = [] if tpl_dirs is None else tpl_dirs
    output_dir = get_output_dir(vars)
    os.makedirs(output_dir, exist_ok=True)

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        from mako.lookup import TemplateLookup

    lookup = TemplateLookup(directories=tpl_dirs,
                            default_filters=['decode.utf8'],
                            input_encoding='utf-8',
                            output_encoding='utf-8',
                            encoding_errors='replace')

    # Render host overview
    template = lookup.get_template('markdown_split_overview.tpl')
    out_file = os.path.join(output_dir, 'overview.md')
    output = ensure_text(template.render(hosts=hosts, **vars).lstrip())
    with codecs.open(out_file, 'w', encoding='utf8') as f:
        f.write(output)

    # Render host details
    template = lookup.get_template('markdown_split_detail.tpl')
    for hostname, host in sorted(hosts.items()):
        out_file = os.path.join(output_dir, '{0}.md'.format(hostname))
        output = ensure_text(template.render(hostname=hostname, host=host, **vars).lstrip())
        with codecs.open(out_file, 'w', encoding='utf8') as f:
            f.write(output)
