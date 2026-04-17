from ansiblecmdb_ng.sinks.sql import render_sql_sink


def render(hosts, vars=None, tpl_dirs=None):
    vars = {} if vars is None else vars
    return render_sql_sink(vars["sink"])
