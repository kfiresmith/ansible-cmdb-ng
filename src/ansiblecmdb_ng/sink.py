from dataclasses import dataclass, field

from ansiblecmdb_ng.normalized import normalize_inventory


@dataclass(frozen=True)
class SinkContext:
    inventory: object
    params: dict


@dataclass(frozen=True)
class SinkWarning:
    code: str
    message: str


@dataclass(frozen=True)
class SinkResult:
    kind: str
    content: str
    metadata: dict = field(default_factory=dict)
    warnings: tuple = ()


def build_sink_context(hosts, params=None):
    params = {} if params is None else dict(params)
    return SinkContext(
        inventory=normalize_inventory(hosts, merge_trace=params.get("merge_trace")),
        params=params,
    )
