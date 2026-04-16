#!/usr/bin/env python

import os
import codecs
import warnings
from ansiblecmdb_ng.util import copy_static_assets, ensure_text, get_output_dir


def render(hosts, vars=None, tpl_dirs=None):
    vars = {} if vars is None else vars
    tpl_dirs = [] if tpl_dirs is None else tpl_dirs
    output_dir = get_output_dir(vars)
    os.makedirs(output_dir, exist_ok=True)

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        from mako.lookup import TemplateLookup

    render_vars = dict(vars)
    if render_vars.get('local_js') in ('1', 1, True):
        copy_static_assets(render_vars['data_dir'], output_dir)
        render_vars['local_js_base'] = 'static'

    lookup = TemplateLookup(directories=tpl_dirs,
                            default_filters=['decode.utf8'],
                            input_encoding='utf-8',
                            output_encoding='utf-8',
                            encoding_errors='replace')

    # Render host overview
    template = lookup.get_template('html_fancy_split_overview.tpl')
    out_file = os.path.join(output_dir, 'index.html')
    output = ensure_text(template.render(hosts=hosts, **render_vars).lstrip())
    with codecs.open(out_file, 'w', encoding='utf8') as f:
        f.write(output)

    # Render host details
    template = lookup.get_template('html_fancy_split_detail.tpl')
    for hostname, host in hosts.items():
        out_file = os.path.join(output_dir, '{0}.html'.format(hostname))
        output = ensure_text(template.render(host=host, **render_vars).lstrip())
        with codecs.open(out_file, 'w', encoding='utf8') as f:
            f.write(output)
