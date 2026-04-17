from abc import ABC, abstractmethod

from ansiblecmdb_ng.sink import build_sink_context


class BaseSink(ABC):
    kind = "unknown"

    @abstractmethod
    def write_inventory(self, inventory):
        raise NotImplementedError

    def write_context(self, sink_context):
        return self.write_inventory(sink_context.inventory)

    def write_hosts(self, hosts, params=None):
        return self.write_context(build_sink_context(hosts, params))
