from dataclasses import dataclass

from ansiblecmdb_ng.normalized import normalize_inventory


@dataclass(frozen=True)
class SinkContext:
    inventory: object
    params: dict


def build_sink_context(hosts, params=None):
    params = {} if params is None else dict(params)
    return SinkContext(
        inventory=normalize_inventory(hosts, merge_trace=params.get("merge_trace")),
        params=params,
    )
