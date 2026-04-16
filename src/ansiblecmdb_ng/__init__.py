import sys
from pathlib import Path


_VENDOR_DIR = Path(__file__).resolve().parent / "_vendor"
if str(_VENDOR_DIR) not in sys.path:
    sys.path.insert(0, str(_VENDOR_DIR))


from . import ihateyaml
from .ansible import Ansible
from .parser import DynInvParser, HostsParser
from .version import get_version

__version__ = get_version()
