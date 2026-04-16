import sys
import warnings
from pathlib import Path


_VENDOR_DIR = Path(__file__).resolve().parent / "_vendor"
if str(_VENDOR_DIR) not in sys.path:
    sys.path.insert(0, str(_VENDOR_DIR))

VENDORED_MAKO_WARNING_MODULE_RE = r"(?:mako|ansiblecmdb_ng\._vendor\.mako)(\..*)?$"

warnings.filterwarnings(
    "ignore",
    message=r"invalid escape sequence",
    category=SyntaxWarning,
    module=VENDORED_MAKO_WARNING_MODULE_RE,
)


from . import ihateyaml
from .ansible import Ansible
from .parser import DynInvParser, HostsParser
from .version import get_version

__version__ = get_version()
