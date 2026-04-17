import os
import re
import tempfile
import unittest
from unittest import mock
import logging
import io
import shutil
from contextlib import redirect_stdout
from pathlib import Path


TEST_DIR = Path(__file__).resolve().parent
ROOT_DIR = TEST_DIR.parent

import ansiblecmdb_ng
from ansiblecmdb_ng.cli import load_exclude_vars_file, parse_exclude_vars, resolve_exclude_vars
from ansiblecmdb_ng.parser import HostsParser
from ansiblecmdb_ng.normalized import (
    HostAddressRecord,
    HostDataset,
    HostGroupRecord,
    HostInterfaceRecord,
    HostMountRecord,
    HostProvenanceRecord,
    HostSummaryRecord,
    NormalizedInventory,
    NormalizedInventoryMetadata,
    normalize_inventory,
    normalize_host_dataset,
    normalize_host_summary,
    normalized_host_datasets,
    normalized_host_summaries,
)
from ansiblecmdb_ng.sink import SinkContext, SinkResult, build_sink_context
from ansiblecmdb_ng.sinks.base import BaseSink
from ansiblecmdb_ng.sinks.postgres import (
    PostgresConnectionParams,
    PostgresImportOptions,
    PostgresSink,
    write_postgres,
)
from ansiblecmdb_ng.sinks.sql import (
    SQLSink,
    render_sql_inventory,
    render_sql_inventory_result,
    render_sql_sink,
    render_sql_sink_result,
)
from ansiblecmdb_ng.presenter import (
    column_values,
    host_all_ipv6,
    host_comment,
    host_customer,
    host_custom_facts,
    host_custom_var_rows,
    host_disk_usage_bars,
    host_dtap,
    host_external_id,
    host_facter_facts,
    host_fqdn,
    host_all_ipv4,
    host_gathered_iso8601,
    host_general_rows,
    host_groups,
    host_hardware_rows,
    host_interface_count,
    host_interface_detail_rows,
    host_interface_details,
    host_ipv4_network_rows,
    host_ipv4_overview_rows,
    host_local_facts,
    host_network_detail_rows,
    host_network_summary_rows,
    host_kernel,
    host_os_name,
    host_os_rows,
    host_os_version,
    host_memory_usage_bar,
    host_physdisk_sizes,
    host_product_name,
    host_product_serial,
    host_root_disk_free_gib,
    host_root_disk_total_gib,
    host_storage_rows,
    host_system_type,
    host_main_ip,
    host_os,
    host_swap_usage_bar,
    host_vcpus,
    select_columns,
    summary_columns,
)
from ansiblecmdb_ng.render import Render
from ansiblecmdb_ng.util import MERGE_RULES, MERGE_SOURCE_POLICIES, deepupdate, resolve_merge_overwrite
from ansiblecmdb_ng.version import get_build_version, get_source_version


def fixture(*parts):
    return str(TEST_DIR.joinpath(*parts))


class ExtendTestCase(unittest.TestCase):
    """
    Test the extending of facts.
    """

    def testExtendOverrideParams(self):
        fact_dirs = [fixture("f_extend", "out_setup"), fixture("f_extend", "extend")]
        ansible = ansiblecmdb_ng.Ansible(fact_dirs)
        env_editor = ansible.hosts["debian.dev.local"]["ansible_facts"]["ansible_env"]["EDITOR"]
        self.assertEqual(env_editor, "nano")

    def testExtendAddParams(self):
        fact_dirs = [fixture("f_extend", "out_setup"), fixture("f_extend", "extend")]
        ansible = ansiblecmdb_ng.Ansible(fact_dirs)
        software = ansible.hosts["debian.dev.local"]["software"]
        self.assertIn("Apache2", software)


class HostParseTestCase(unittest.TestCase):
    """
    Test specifics of the hosts inventory parser
    """

    def testChildGroupHosts(self):
        fact_dirs = [fixture("f_hostparse", "out")]
        inventories = [fixture("f_hostparse", "hosts")]
        ansible = ansiblecmdb_ng.Ansible(fact_dirs, inventories)
        groups = ansible.hosts["db.dev.local"]["groups"]
        self.assertIn("db", groups)
        self.assertIn("dev", groups)
        self.assertIn("dev_local", groups)

    def testChildGroupVars(self):
        fact_dirs = [fixture("f_hostparse", "out")]
        inventories = [fixture("f_hostparse", "hosts")]
        ansible = ansiblecmdb_ng.Ansible(fact_dirs, inventories)
        host_vars = ansible.hosts["db.dev.local"]["hostvars"]
        self.assertEqual(host_vars["function"], "db")
        self.assertEqual(host_vars["dtap"], "dev")

    def testExpandHostDef(self):
        fact_dirs = [fixture("f_hostparse", "out")]
        inventories = [fixture("f_hostparse", "hosts")]
        ansible = ansiblecmdb_ng.Ansible(fact_dirs, inventories)
        self.assertIn("web02.dev.local", ansible.hosts)
        self.assertIn("fe03.dev02.local", ansible.hosts)

    def testIniKeyValueParse(self):
        fact_dirs = [fixture("f_hostparse", "out")]
        inventories = [fixture("f_hostparse", "hosts_ini_key_value")]
        ansible = ansiblecmdb_ng.Ansible(fact_dirs, inventories)
        host_vars = ansible.hosts["db.dev.local"]["hostvars"]
        self.assertEqual(host_vars["simple_list"], '["item1", "item2"]')
        self.assertEqual(host_vars["simple_dict"], '{"k1": "v1",    \'k2\': \'v2\'}')

    def testCommentWithQuoteDoesNotBreakVarsParsing(self):
        parser = HostsParser(["[db:vars]\n", "simple=value # don't panic\n"])
        self.assertEqual(parser.sections[1]["entries"][0]["hostvars"]["simple"], "value")


class InventoryTestCase(unittest.TestCase):
    def testHostsDir(self):
        fact_dirs = [fixture("f_inventory", "out")]
        inventories = [fixture("f_inventory", "hostsdir")]
        ansible = ansiblecmdb_ng.Ansible(fact_dirs, inventories)
        host_vars = ansible.hosts["db.dev.local"]["hostvars"]
        groups = ansible.hosts["db.dev.local"]["groups"]
        self.assertEqual(host_vars["function"], "db")
        self.assertIn("db", groups)

    def testDynInv(self):
        fact_dirs = [fixture("f_inventory", "out")]
        inventories = [fixture("f_inventory", "dyninv.py")]
        ansible = ansiblecmdb_ng.Ansible(fact_dirs, inventories)
        self.assertIn("host5.example.com", ansible.hosts)
        host_vars = ansible.hosts["host5.example.com"]["hostvars"]
        groups = ansible.hosts["host5.example.com"]["groups"]
        self.assertEqual(host_vars["b"], False)
        self.assertIn("atlanta", groups)

    def testDynInvChildren(self):
        fact_dirs = [fixture("f_inventory", "out")]
        inventories = [fixture("f_inventory", "dyninv.py")]
        ansible = ansiblecmdb_ng.Ansible(fact_dirs, inventories)
        self.assertIn("atlanta", ansible.hosts["host6.example.com"]["groups"])
        self.assertIn("atlanta", ansible.hosts["host7.example.com"]["groups"])
        self.assertEqual(ansible.hosts["host6.example.com"]["hostvars"]["b"], False)

    def testNonExecutablePythonDynInvRunsViaCurrentInterpreter(self):
        inventories = [fixture("f_inventory_nonexec_py", "dyninv.py")]
        ansible = ansiblecmdb_ng.Ansible([], inventories)
        self.assertIn("host8.example.com", ansible.hosts)
        host_vars = ansible.hosts["host8.example.com"]["hostvars"]
        self.assertEqual(host_vars["script_mode"], "nonexec")
        self.assertEqual(host_vars["from_meta"], True)
        self.assertIn("ungrouped", ansible.hosts["host8.example.com"]["groups"])

    def testMixedDir(self):
        fact_dirs = [fixture("f_inventory", "out")]
        inventories = [fixture("f_inventory", "mixeddir")]
        ansible = ansiblecmdb_ng.Ansible(fact_dirs, inventories)
        self.assertIn("host4.example.com", ansible.hosts)
        self.assertIn("moocow.example.com", ansible.hosts)
        self.assertIn("web03.dev.local", ansible.hosts)
        self.assertNotIn("ini_setting", ansible.hosts)

    def testExcludeVarsPrunesHostAndGroupVars(self):
        fact_dirs = [fixture("f_hostparse", "out")]
        inventories = [fixture("f_hostparse", "hosts")]
        ansible = ansiblecmdb_ng.Ansible(
            fact_dirs,
            inventories,
            exclude_vars=["dtap", "comment", "ansible_*"],
        )
        host_vars = ansible.hosts["db.dev.local"]["hostvars"]
        self.assertNotIn("dtap", host_vars)
        self.assertNotIn("comment", host_vars)
        self.assertIn("function", host_vars)

    def testExcludeVarsCanBeLoadedFromYamlFile(self):
        fact_dirs = [fixture("f_hostparse", "out")]
        inventories = [fixture("f_hostparse", "hosts")]
        patterns = load_exclude_vars_file(fixture("exclude_vars.yaml"))
        ansible = ansiblecmdb_ng.Ansible(
            fact_dirs,
            inventories,
            exclude_vars=patterns,
        )
        host_vars = ansible.hosts["db.dev.local"]["hostvars"]
        self.assertNotIn("dtap", host_vars)
        self.assertNotIn("comment", host_vars)
        self.assertIn("function", host_vars)

    def testHostAndGroupVarPrecedenceIsDeterministic(self):
        fact_dirs = [fixture("f_precedence", "out")]
        inventories = [fixture("f_precedence", "hosts")]
        ansible = ansiblecmdb_ng.Ansible(fact_dirs, inventories)
        host_vars = ansible.hosts["db.dev.local"]["hostvars"]

        self.assertEqual(host_vars["inventory_var"], "inventory")
        self.assertEqual(host_vars["inline_only"], "inventory")
        self.assertEqual(host_vars["group_all_only"], "all")
        self.assertEqual(host_vars["group_only"], "db")
        self.assertEqual(host_vars["late_group_all"], "late")
        self.assertEqual(host_vars["shared"], "host-final")
        self.assertEqual(host_vars["host_dir_order"], "override")
        self.assertEqual(host_vars["host_only"], "host")
        self.assertEqual(
            host_vars["nested_value"],
            {
                "from_group_all": "all",
                "from_group_db": "db",
                "from_group_all_late": "late",
                "from_host_dir": "base",
                "shared_nested": "host-final",
            },
        )

    def testMergeTraceCapturesOrderedSources(self):
        fact_dirs = [fixture("f_precedence", "out")]
        inventories = [fixture("f_precedence", "hosts")]
        ansible = ansiblecmdb_ng.Ansible(fact_dirs, inventories)
        trace = ansible.get_merge_trace("db.dev.local")

        self.assertEqual(
            [event["source"] for event in trace],
            [
                "facts:{0}".format(fixture("f_precedence", "out", "db.dev.local")),
                "facts:{0}".format(fixture("f_precedence", "out", "db.dev.local")),
                "inventory:{0}".format(fixture("f_precedence", "hosts")),
                "host_vars:{0}".format(fixture("f_precedence", "host_vars", "db.dev.local", "00-base.yml")),
                "host_vars:{0}".format(fixture("f_precedence", "host_vars", "db.dev.local", "10-override.yml")),
                "group_vars:{0}".format(fixture("f_precedence", "group_vars", "all.yml")),
                "group_vars:{0}".format(fixture("f_precedence", "group_vars", "db.yml")),
                "group_vars:{0}".format(fixture("f_precedence", "group_vars", "z_extra", "all.yml")),
            ],
        )
        self.assertEqual(
            [event["context"] for event in trace],
            [
                "facts",
                "facts",
                "inventory",
                "host_vars_host",
                "host_vars_host",
                "group_vars_all",
                "group_vars_group",
                "group_vars_all",
            ],
        )
        self.assertEqual(trace[2]["keys"], ["groups", "hostvars"])
        self.assertEqual(
            trace[-1]["hostvar_keys"],
            ["late_group_all", "nested_value", "shared"],
        )

    def testYamlInventoryFileIsLoadedViaAnsibleInventory(self):
        ansible = ansiblecmdb_ng.Ansible([], [fixture("f_inventory_yaml", "inventory.yml")])
        self.assertIn("web01.example.com", ansible.hosts)
        host_vars = ansible.hosts["web01.example.com"]["hostvars"]
        groups = ansible.hosts["web01.example.com"]["groups"]
        self.assertEqual(host_vars["role"], "web")
        self.assertEqual(host_vars["env"], "prod")
        self.assertIn("web", groups)
        self.assertIn("prod", groups)

    def testYamlInventoryDirectoryAvoidsDoubleParsingVars(self):
        inventories = [fixture("f_inventory_yaml_dir")]
        ansible = ansiblecmdb_ng.Ansible([], inventories)
        host_vars = ansible.hosts["web02.example.com"]["hostvars"]
        groups = ansible.hosts["web02.example.com"]["groups"]
        self.assertEqual(host_vars["from_all"], "all")
        self.assertEqual(host_vars["from_prod"], "prod")
        self.assertEqual(host_vars["host_level"], "host")
        self.assertEqual(host_vars["shared"], "host")
        self.assertIn("web", groups)
        self.assertIn("prod", groups)

    def testYamlInventoryFileFallsBackWithoutAnsibleInventory(self):
        inventories = [fixture("f_inventory_yaml", "inventory.yml")]
        with mock.patch("ansiblecmdb_ng.ansible.shutil.which", return_value=None):
            ansible = ansiblecmdb_ng.Ansible([], inventories)
        host_vars = ansible.hosts["web01.example.com"]["hostvars"]
        groups = ansible.hosts["web01.example.com"]["groups"]
        self.assertEqual(host_vars["role"], "web")
        self.assertEqual(host_vars["env"], "prod")
        self.assertIn("web", groups)
        self.assertIn("prod", groups)

    def testYamlInventoryDirectoryFallsBackWithoutAnsibleInventory(self):
        inventories = [fixture("f_inventory_yaml_dir")]
        with mock.patch("ansiblecmdb_ng.ansible.shutil.which", return_value=None):
            ansible = ansiblecmdb_ng.Ansible([], inventories)
        host_vars = ansible.hosts["web02.example.com"]["hostvars"]
        groups = ansible.hosts["web02.example.com"]["groups"]
        self.assertEqual(host_vars["from_all"], "all")
        self.assertEqual(host_vars["from_prod"], "prod")
        self.assertEqual(host_vars["host_level"], "host")
        self.assertEqual(host_vars["shared"], "host")
        self.assertIn("web", groups)
        self.assertIn("prod", groups)

    def testJsonInventoryFallsBackWithoutAnsibleInventory(self):
        inventories = [fixture("f_inventory_json_fallback", "inventory.json")]
        with mock.patch("ansiblecmdb_ng.ansible.shutil.which", return_value=None):
            ansible = ansiblecmdb_ng.Ansible([], inventories)
        self.assertIn("json01.example.com", ansible.hosts)
        host_vars = ansible.hosts["json01.example.com"]["hostvars"]
        groups = ansible.hosts["json01.example.com"]["groups"]
        self.assertEqual(host_vars["from_all"], "all")
        self.assertEqual(host_vars["role"], "web")
        self.assertEqual(host_vars["from_meta"], True)
        self.assertIn("web", groups)
        self.assertNotIn("all", groups)


class FactCacheTestCase(unittest.TestCase):
    """
    Test that we properly read fact-cached output dirs.
    """

    def testFactCache(self):
        fact_dirs = [fixture("f_factcache", "out")]
        inventories = [fixture("f_factcache", "hosts")]
        ansible = ansiblecmdb_ng.Ansible(fact_dirs, inventories, fact_cache=True)
        host_vars = ansible.hosts["debian.dev.local"]["hostvars"]
        groups = ansible.hosts["debian.dev.local"]["groups"]
        ansible_facts = ansible.hosts["debian.dev.local"]["ansible_facts"]
        self.assertIn("dev", groups)
        self.assertEqual(host_vars["dtap"], "dev")
        self.assertIn("ansible_env", ansible_facts)


class UtilityTestCase(unittest.TestCase):
    def testLimitParsingSupportsCommaAndColon(self):
        ansible = ansiblecmdb_ng.Ansible([])
        self.assertEqual(
            ansible._parse_limit("web,db:!prod,!legacy"),
            {"include": ["web", "db"], "exclude": ["prod", "legacy"]},
        )

    def testDeepUpdateOverwritesIncompatibleTypes(self):
        target = {"k": "value"}
        deepupdate(target, {"k": ["x"]})
        self.assertEqual(target["k"], ["x"])

    def testDeepUpdateOverwritesIncompatibleListWithSet(self):
        target = {"k": ["value"]}
        deepupdate(target, {"k": {"x", "y"}})
        self.assertEqual(target["k"], {"x", "y"})

    def testDeepUpdateMergesSets(self):
        target = {"k": {"x"}}
        deepupdate(target, {"k": {"y"}})
        self.assertEqual(target["k"], {"x", "y"})

    def testDeepUpdateRecursesIntoNestedDicts(self):
        target = {"k": {"left": 1}}
        deepupdate(target, {"k": {"right": 2}})
        self.assertEqual(target["k"], {"left": 1, "right": 2})

    def testDeepUpdateWithOverwriteFalsePreservesExistingScalar(self):
        target = {"k": "keep"}
        deepupdate(target, {"k": "replace"}, overwrite=False)
        self.assertEqual(target["k"], "keep")

    def testDeepUpdateWithOverwriteFalseStillFillsNestedMissingKeys(self):
        target = {"k": {"left": 1}}
        deepupdate(target, {"k": {"left": 9, "right": 2}}, overwrite=False)
        self.assertEqual(target["k"], {"left": 1, "right": 2})

    def testMergeRulesDocumentCurrentPolicy(self):
        self.assertEqual(
            MERGE_RULES,
            {
                "dict+dict": "recurse into nested mappings",
                "list+list": "extend the existing list when overwrite is enabled",
                "set+set": "union the existing and incoming sets when overwrite is enabled",
                "type-mismatch": "replace the existing value with a copy of the incoming value when overwrite is enabled",
                "overwrite-false": "only populate missing keys and recurse into existing nested dicts",
            },
        )

    def testMergeSourcePoliciesDocumentCurrentContexts(self):
        self.assertEqual(
            MERGE_SOURCE_POLICIES,
            {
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
            },
        )

    def testResolveMergeOverwriteUsesSourceAwarePolicies(self):
        self.assertTrue(resolve_merge_overwrite("facts"))
        self.assertTrue(resolve_merge_overwrite("inventory"))
        self.assertFalse(resolve_merge_overwrite("host_vars_all"))
        self.assertTrue(resolve_merge_overwrite("host_vars_host"))
        self.assertFalse(resolve_merge_overwrite("group_vars_group"))
        self.assertFalse(resolve_merge_overwrite("facts", overwrite=False))

    def testSummaryColumnsRespectSelectedIds(self):
        visible_columns = select_columns(summary_columns(include_mac=True), ["name", "mac"])
        self.assertEqual([column["id"] for column in visible_columns], ["name", "mac"])

    def testSummaryColumnsHandleSparseHosts(self):
        values = column_values(
            {
                "name": "partial.local",
                "ansible_facts": {
                    "ansible_distribution": "Debian",
                    "ansible_distribution_version": "12",
                },
            },
            select_columns(summary_columns(), ["name", "os", "disk_avail"]),
        )
        self.assertEqual(values, ["partial.local", "Debian 12", ""])

    def testPresenterUsesWindowsIPv4Fallback(self):
        host = {
            "ansible_facts": {
                "ansible_os_family": "Windows",
                "ansible_ip_addresses": ["fe80::1", "10.20.30.40"],
            }
        }
        self.assertEqual(host_main_ip(host), "10.20.30.40")
        self.assertEqual(host_all_ipv4(host), ["10.20.30.40"])

    def testPresenterUsesOpenbsdReleaseForOsAndZeroVcpus(self):
        host = {
            "ansible_facts": {
                "ansible_distribution": "OpenBSD",
                "ansible_distribution_release": "7.5",
            }
        }
        self.assertEqual(host_os(host), "OpenBSD 7.5")
        self.assertEqual(host_vcpus(host), "0")

    def testPresenterProvidesSqlSummaryFields(self):
        host = {
            "ansible_facts": {
                "ansible_fqdn": "db01.example.com",
                "ansible_distribution": "OpenBSD",
                "ansible_distribution_release": "7.5",
                "ansible_system": "OpenBSD",
                "ansible_mounts": [{"mount": "/", "size_total": 20 * 1073741824, "size_available": 8 * 1073741824}],
            }
        }
        self.assertEqual(host_fqdn(host), "db01.example.com")
        self.assertEqual(host_os_name(host), "OpenBSD")
        self.assertEqual(host_os_version(host), "7.5")
        self.assertEqual(host_system_type(host), "OpenBSD")
        self.assertEqual(host_root_disk_total_gib(host), 20.0)
        self.assertEqual(host_root_disk_free_gib(host), 8.0)

    def testPresenterBuildsUsageBars(self):
        host = {
            "ansible_facts": {
                "ansible_memory_mb": {
                    "nocache": {"used": 4096},
                    "real": {"total": 8192},
                    "swap": {"used": 1024, "total": 2048},
                },
                "ansible_mounts": [
                    {"mount": "/var", "size_total": 4 * 1073741824, "size_available": 1 * 1073741824},
                    {"mount": "/", "size_total": 10 * 1073741824, "size_available": 3 * 1073741824},
                    {"mount": "/snap/core/17272", "size_total": 1 * 1073741824, "size_available": 0},
                    {"mount": "/data", "size_total": 0, "size_available": 0},
                    {"size_total": 1, "size_available": 0},
                ],
            }
        }
        self.assertEqual(
            host_memory_usage_bar(host),
            {
                "sort_used": "0.500000",
                "used_percent": 50.0,
                "detail_used": 4.0,
                "detail_total": 8.0,
            },
        )
        self.assertEqual(
            host_swap_usage_bar(host),
            {
                "sort_used": "0.500000",
                "used_percent": 50.0,
                "detail_used": 1.0,
                "detail_total": 2.0,
            },
        )
        self.assertEqual(
            host_disk_usage_bars(host),
            [
                {
                    "mount": "/",
                    "sort_used": "0.700000",
                    "used_percent": 70.0,
                    "detail_used": 7.0,
                    "detail_total": 10.0,
                },
                {
                    "mount": "/data",
                    "sort_used": "0",
                    "used_percent": 0,
                    "detail_used": 0,
                    "detail_total": 0,
                },
                {
                    "mount": "/var",
                    "sort_used": "0.750000",
                    "used_percent": 75.0,
                    "detail_used": 3.0,
                    "detail_total": 4.0,
                },
            ],
        )

    def testPresenterUsageBarsTreatNoneUsedValuesAsZero(self):
        host = {
            "ansible_facts": {
                "ansible_memory_mb": {
                    "nocache": {"used": None},
                    "real": {"total": 8192},
                    "swap": {"used": None, "total": 2048},
                },
            }
        }
        self.assertEqual(
            host_memory_usage_bar(host),
            {
                "sort_used": "0.000000",
                "used_percent": 0.0,
                "detail_used": 0.0,
                "detail_total": 8.0,
            },
        )
        self.assertEqual(
            host_swap_usage_bar(host),
            {
                "sort_used": "0.000000",
                "used_percent": 0.0,
                "detail_used": 0.0,
                "detail_total": 2.0,
            },
        )

    def testPresenterProvidesFancySummaryFields(self):
        host = {
            "groups": {"prod", "db"},
            "hostvars": {
                "dtap": "prod",
                "cust": "acme",
                "comment": "primary",
                "ext_id": "srv-123",
            },
            "ansible_facts": {
                "ansible_all_ipv6_addresses": ["2001:db8::10"],
                "ansible_kernel": "6.1.0",
                "ansible_interfaces": ["eth0", "eth1"],
                "ansible_date_time": {"iso8601": "2026-04-16T12:00:00Z"},
                "ansible_product_name": "ProLiant",
                "ansible_product_serial": "ABC123",
                "ansible_devices": {
                    "sda": {"size": "100.00 GB"},
                    "sdb": {"size": "200.00 GB"},
                },
            },
        }
        self.assertEqual(host_dtap(host), "prod")
        self.assertEqual(host_groups(host), ["db", "prod"])
        self.assertEqual(host_customer(host), "acme")
        self.assertEqual(host_all_ipv6(host), ["2001:db8::10"])
        self.assertEqual(host_kernel(host), "6.1.0")
        self.assertEqual(host_interface_count(host), 2)
        self.assertEqual(host_comment(host), "primary")
        self.assertEqual(host_external_id(host), "srv-123")
        self.assertEqual(host_gathered_iso8601(host), "2026-04-16T12:00:00Z")
        self.assertEqual(host_product_name(host), "ProLiant")
        self.assertEqual(host_product_serial(host), "ABC123")
        self.assertEqual(
            host_physdisk_sizes(host),
            ["sda: 100.00 GB", "sdb: 200.00 GB"],
        )

    def testPresenterOmitsLoopDevicesFromPhysdiskSizes(self):
        host = {
            "ansible_facts": {
                "ansible_devices": {
                    "loop0": {"size": "63.00 MB"},
                    "sda": {"size": "100.00 GB"},
                    "loop1": {"size": "74.00 MB"},
                    "nvme0n1": {"size": "2.00 TB"},
                }
            }
        }
        self.assertEqual(
            host_physdisk_sizes(host),
            ["nvme0n1: 2.00 TB", "sda: 100.00 GB"],
        )

    def testPresenterBuildsNetworkRowsAndInterfaceDetails(self):
        host = {
            "ansible_facts": {
                "ansible_interfaces": ["eth1", "eth0", "lo"],
                "ansible_eth0": {
                    "ipv4": {
                        "address": "10.0.0.10",
                        "network": "10.0.0.0",
                        "netmask": "255.255.255.0",
                    },
                    "ipv4_secondaries": [
                        {"address": "10.0.0.11", "network": "10.0.0.0"},
                        {"network": "10.0.0.0"},
                    ],
                },
                "ansible_eth1": {
                    "ipv4": {
                        "address": "172.16.0.5",
                        "network": "172.16.0.0",
                    },
                },
                "ansible_lo": {},
            }
        }
        self.assertEqual(
            host_ipv4_network_rows(host),
            [
                {
                    "interface": "eth0",
                    "address": "10.0.0.10",
                    "network": "10.0.0.0",
                    "netmask": "255.255.255.0",
                },
                {
                    "interface": "eth0",
                    "address": "10.0.0.11",
                    "network": "10.0.0.0",
                    "netmask": "",
                },
                {
                    "interface": "eth1",
                    "address": "172.16.0.5",
                    "network": "172.16.0.0",
                    "netmask": "",
                },
            ],
        )
        self.assertEqual(
            host_interface_details(host),
            [
                {"name": "eth0", "details": host["ansible_facts"]["ansible_eth0"]},
                {"name": "eth1", "details": host["ansible_facts"]["ansible_eth1"]},
                {"name": "lo", "details": host["ansible_facts"]["ansible_lo"]},
            ],
        )

    def testPresenterBuildsDictBasedInterfaceDetails(self):
        host = {
            "ansible_facts": {
                "ansible_interfaces": [
                    {"interface_name": "Ethernet0", "mtu": 1500},
                    {"mtu": 9000},
                ],
            }
        }
        self.assertEqual(
            host_interface_details(host),
            [
                {"name": "Ethernet0", "details": {"interface_name": "Ethernet0", "mtu": 1500}},
                {"name": "Unknown", "details": {"mtu": 9000}},
            ],
        )

    def testPresenterBuildsNetworkOverviewAndInterfaceDetailRows(self):
        host = {
            "ansible_facts": {
                "ansible_interfaces": ["eth0", "eth1"],
                "ansible_eth0": {
                    "ipv4": {
                        "address": "10.0.0.10",
                        "network": "10.0.0.0",
                        "netmask": "255.255.255.0",
                    },
                },
                "ansible_eth1": None,
            }
        }
        self.assertEqual(host_ipv4_overview_rows(host), host_ipv4_network_rows(host))
        self.assertEqual(
            host_interface_detail_rows(host),
            [
                {"label": "eth0", "value": {"ipv4": {"address": "10.0.0.10", "network": "10.0.0.0", "netmask": "255.255.255.0"}}},
                {"label": "eth1", "value": "No information available"},
            ],
        )

    def testPresenterSuppressesIpv4OverviewForWindows(self):
        host = {
            "ansible_facts": {
                "ansible_os_family": "Windows",
                "ansible_interfaces": [{"interface_name": "Ethernet0", "mtu": 1500}],
            }
        }
        self.assertEqual(host_ipv4_overview_rows(host), [])

    def testPresenterBuildsGeneralAndHardwareRows(self):
        host = {
            "ansible_facts": {
                "ansible_nodename": "db01",
                "ansible_form_factor": "Rack Mount Chassis",
                "ansible_virtualization_role": "guest",
                "ansible_virtualization_type": "kvm",
                "ansible_system_vendor": "Dell Inc.",
                "ansible_product_name": "PowerEdge",
                "ansible_product_serial": "XYZ123",
                "ansible_architecture": "x86_64",
                "ansible_machine": "x86_64",
                "ansible_processor": ["0", "Intel Xeon"],
                "ansible_processor_count": 2,
                "ansible_processor_cores": 8,
                "ansible_processor_threads_per_core": 2,
                "ansible_processor_vcpus": 16,
                "ansible_memtotal_mb": 32768,
                "ansible_memfree_mb": 4096,
                "ansible_swaptotal_mb": 2048,
                "ansible_swapfree_mb": 1024,
            }
        }
        self.assertEqual(
            host_general_rows(host),
            [
                {"label": "Node name", "value": "db01"},
                {"label": "Form factor", "value": "Rack Mount Chassis"},
                {"label": "Virtualization role", "value": "guest"},
                {"label": "Virtualization type", "value": "kvm"},
            ],
        )
        hardware_rows = host_hardware_rows(host)
        self.assertEqual(hardware_rows[0], {"label": "Vendor", "value": "Dell Inc."})
        self.assertEqual(
            hardware_rows[8],
            {
                "label": "Processor type",
                "value": "Intel Xeon",
                "link": "https://www.cpubenchmark.net/cpu.php?cpu=Intel Xeon",
            },
        )
        self.assertEqual(hardware_rows[-1], {"label": "Swap free mb", "value": 1024})

    def testNormalizeHostSummaryUsesPresenterRules(self):
        host = {
            "name": "winhost.local",
            "ansible_facts": {
                "ansible_fqdn": "winhost.local",
                "ansible_os_family": "Windows",
                "ansible_distribution": "Windows",
                "ansible_distribution_version": "2022",
                "ansible_ip_addresses": ["fe80::1", "192.168.50.20"],
                "ansible_system": "Win32NT",
                "ansible_kernel": "10.0.20348",
                "ansible_architecture": "x86_64",
                "ansible_userspace_architecture": "64-bit",
                "ansible_virtualization_type": "hyperv",
                "ansible_virtualization_role": "guest",
                "ansible_processor": ["0", "Intel Xeon"],
                "ansible_processor_vcpus": 8,
                "ansible_memtotal_mb": 8192,
                "ansible_mounts": [
                    {
                        "mount": "/",
                        "size_total": 10 * 1073741824,
                        "size_available": 3 * 1073741824,
                    }
                ],
            },
        }
        self.assertEqual(
            normalize_host_summary(host),
            HostSummaryRecord(
                name="winhost.local",
                fqdn="winhost.local",
                main_ip="192.168.50.20",
                os_name="Windows",
                os_version="2022",
                system_type="Win32NT",
                kernel="10.0.20348",
                arch_hardware="x86_64",
                arch_userspace="64-bit",
                virt_type="hyperv",
                virt_role="guest",
                cpu_type="Intel Xeon",
                vcpus=8,
                ram_gib=8.0,
                root_disk_total_gib=10.0,
                root_disk_free_gib=3.0,
            ),
        )

    def testNormalizedHostSummariesAreSortedByHostname(self):
        hosts = {
            "z.local": {"name": "z.local", "ansible_facts": {}},
            "a.local": {"name": "a.local", "ansible_facts": {}},
        }
        self.assertEqual(
            [record.name for record in normalized_host_summaries(hosts)],
            ["a.local", "z.local"],
        )

    def testNormalizeHostDatasetIncludesGroupsInterfacesAndMounts(self):
        host = {
            "name": "app01.example.com",
            "groups": {"apps", "linux"},
            "ansible_facts": {
                "ansible_fqdn": "app01.example.com",
                "ansible_default_ipv4": {"address": "10.20.30.40"},
                "ansible_distribution": "Debian",
                "ansible_distribution_version": "12",
                "ansible_system": "Linux",
                "ansible_kernel": "6.1.0",
                "ansible_architecture": "x86_64",
                "ansible_userspace_architecture": "x86_64",
                "ansible_virtualization_type": "vmware",
                "ansible_virtualization_role": "guest",
                "ansible_processor": ["0", "Intel Xeon"],
                "ansible_processor_vcpus": 4,
                "ansible_memtotal_mb": 4096,
                "ansible_mounts": [
                    {
                        "mount": "/",
                        "device": "/dev/sda1",
                        "fstype": "ext4",
                        "size_total": 20 * 1073741824,
                        "size_available": 8 * 1073741824,
                    }
                ],
                "ansible_interfaces": ["eth0"],
                "ansible_eth0": {
                    "active": True,
                    "macaddress": "00:11:22:33:44:55",
                    "mtu": 1500,
                    "type": "ether",
                    "ipv4": {
                        "address": "10.20.30.40",
                        "network": "10.20.30.0",
                        "netmask": "255.255.255.0",
                    },
                    "ipv4_secondaries": [
                        {
                            "address": "10.20.30.41",
                            "network": "10.20.30.0",
                            "netmask": "255.255.255.0",
                        }
                    ],
                    "ipv6": [
                        {
                            "address": "fe80::1",
                            "prefix": 64,
                            "scope": "link",
                        }
                    ],
                },
            },
        }
        self.assertEqual(
            normalize_host_dataset(host),
            HostDataset(
                summary=HostSummaryRecord(
                    name="app01.example.com",
                    fqdn="app01.example.com",
                    main_ip="10.20.30.40",
                    os_name="Debian",
                    os_version="12",
                    system_type="Linux",
                    kernel="6.1.0",
                    arch_hardware="x86_64",
                    arch_userspace="x86_64",
                    virt_type="vmware",
                    virt_role="guest",
                    cpu_type="Intel Xeon",
                    vcpus=4,
                    ram_gib=4.0,
                    root_disk_total_gib=20.0,
                    root_disk_free_gib=8.0,
                ),
                groups=(
                    HostGroupRecord(name="apps"),
                    HostGroupRecord(name="linux"),
                ),
                interfaces=(
                    HostInterfaceRecord(
                        name="eth0",
                        active=True,
                        macaddress="00:11:22:33:44:55",
                        mtu="1500",
                        interface_type="ether",
                        ipv4_addresses=(
                            HostAddressRecord(
                                family="ipv4",
                                address="10.20.30.40",
                                network="10.20.30.0",
                                netmask="255.255.255.0",
                                prefix="",
                                scope="",
                            ),
                            HostAddressRecord(
                                family="ipv4",
                                address="10.20.30.41",
                                network="10.20.30.0",
                                netmask="255.255.255.0",
                                prefix="",
                                scope="",
                            ),
                        ),
                        ipv6_addresses=(
                            HostAddressRecord(
                                family="ipv6",
                                address="fe80::1",
                                network="",
                                netmask="",
                                prefix="64",
                                scope="link",
                            ),
                        ),
                    ),
                ),
                mounts=(
                    HostMountRecord(
                        mount="/",
                        device="/dev/sda1",
                        fstype="ext4",
                        size_total_gib=20.0,
                        size_available_gib=8.0,
                    ),
                ),
                provenance=(),
            ),
        )

    def testNormalizedHostDatasetsAreSortedByHostname(self):
        hosts = {
            "z.local": {"name": "z.local", "ansible_facts": {}},
            "a.local": {"name": "a.local", "ansible_facts": {}},
        }
        self.assertEqual(
            [dataset.summary.name for dataset in normalized_host_datasets(hosts)],
            ["a.local", "z.local"],
        )

    def testNormalizeInventoryProvidesStableDatasetBoundary(self):
        hosts = {
            "b.local": {"name": "b.local", "groups": {"b"}, "ansible_facts": {}},
            "a.local": {"name": "a.local", "groups": {"a"}, "ansible_facts": {}},
        }
        self.assertEqual(
            normalize_inventory(hosts),
            NormalizedInventory(
                metadata=NormalizedInventoryMetadata(
                    host_count=2,
                    hosts_with_provenance=0,
                    total_provenance_events=0,
                    interface_count=0,
                    mount_count=0,
                ),
                hosts=(
                    HostDataset(
                        summary=HostSummaryRecord(
                            name="a.local",
                            fqdn="",
                            main_ip="",
                            os_name="",
                            os_version="",
                            system_type="",
                            kernel="",
                            arch_hardware="",
                            arch_userspace="",
                            virt_type="?",
                            virt_role="?",
                            cpu_type="",
                            vcpus=0,
                            ram_gib=0.0,
                            root_disk_total_gib=0.0,
                            root_disk_free_gib=0.0,
                        ),
                        groups=(HostGroupRecord(name="a"),),
                        interfaces=(),
                        mounts=(),
                        provenance=(),
                    ),
                    HostDataset(
                        summary=HostSummaryRecord(
                            name="b.local",
                            fqdn="",
                            main_ip="",
                            os_name="",
                            os_version="",
                            system_type="",
                            kernel="",
                            arch_hardware="",
                            arch_userspace="",
                            virt_type="?",
                            virt_role="?",
                            cpu_type="",
                            vcpus=0,
                            ram_gib=0.0,
                            root_disk_total_gib=0.0,
                            root_disk_free_gib=0.0,
                        ),
                        groups=(HostGroupRecord(name="b"),),
                        interfaces=(),
                        mounts=(),
                        provenance=(),
                    ),
                ),
            ),
        )

    def testNormalizeInventoryCarriesMergeProvenanceIntoDatasets(self):
        hosts = {
            "app.local": {
                "name": "app.local",
                "groups": {"apps"},
                "ansible_facts": {},
            }
        }
        merge_trace = {
            "app.local": [
                {
                    "source": "facts:/tmp/app.local",
                    "context": "facts",
                    "overwrite": True,
                    "keys": ["ansible_facts", "name"],
                },
                {
                    "source": "host_vars:/tmp/host_vars/app.local.yml",
                    "context": "host_vars_host",
                    "overwrite": False,
                    "keys": ["hostvars"],
                    "hostvar_keys": ["owner", "role"],
                },
            ]
        }
        self.assertEqual(
            normalize_inventory(hosts, merge_trace=merge_trace),
            NormalizedInventory(
                metadata=NormalizedInventoryMetadata(
                    host_count=1,
                    hosts_with_provenance=1,
                    total_provenance_events=2,
                    interface_count=0,
                    mount_count=0,
                ),
                hosts=(
                    HostDataset(
                        summary=HostSummaryRecord(
                            name="app.local",
                            fqdn="",
                            main_ip="",
                            os_name="",
                            os_version="",
                            system_type="",
                            kernel="",
                            arch_hardware="",
                            arch_userspace="",
                            virt_type="?",
                            virt_role="?",
                            cpu_type="",
                            vcpus=0,
                            ram_gib=0.0,
                            root_disk_total_gib=0.0,
                            root_disk_free_gib=0.0,
                        ),
                        groups=(HostGroupRecord(name="apps"),),
                        interfaces=(),
                        mounts=(),
                        provenance=(
                            HostProvenanceRecord(
                                source="facts:/tmp/app.local",
                                context="facts",
                                overwrite=True,
                                keys=("ansible_facts", "name"),
                                hostvar_keys=(),
                            ),
                            HostProvenanceRecord(
                                source="host_vars:/tmp/host_vars/app.local.yml",
                                context="host_vars_host",
                                overwrite=False,
                                keys=("hostvars",),
                                hostvar_keys=("owner", "role"),
                            ),
                        ),
                    ),
                ),
            ),
        )

    def testNormalizeInventoryMetadataSummarizesDatasets(self):
        hosts = {
            "infra.local": {
                "name": "infra.local",
                "groups": {"infra"},
                "ansible_facts": {
                    "ansible_interfaces": ["eth0", "eth1"],
                    "ansible_eth0": {"ipv4": {"address": "10.0.0.10"}},
                    "ansible_eth1": {"ipv4": {"address": "10.0.1.10"}},
                    "ansible_mounts": [
                        {"mount": "/", "size_total": 1073741824, "size_available": 536870912},
                        {"mount": "/data", "size_total": 2147483648, "size_available": 1073741824},
                    ],
                },
            },
            "app.local": {
                "name": "app.local",
                "ansible_facts": {},
            },
        }
        merge_trace = {
            "infra.local": [
                {"source": "facts:/tmp/infra.local", "context": "facts", "overwrite": True, "keys": ["ansible_facts"]}
            ]
        }
        self.assertEqual(
            normalize_inventory(hosts, merge_trace=merge_trace).metadata,
            NormalizedInventoryMetadata(
                host_count=2,
                hosts_with_provenance=1,
                total_provenance_events=1,
                interface_count=2,
                mount_count=2,
            ),
        )

    def testBuildSinkContextCarriesNormalizedInventory(self):
        hosts = {
            "app.local": {
                "name": "app.local",
                "ansible_facts": {},
            }
        }
        merge_trace = {
            "app.local": [
                {"source": "facts:/tmp/app.local", "context": "facts", "overwrite": True, "keys": ["ansible_facts"]}
            ]
        }
        self.assertEqual(
            build_sink_context(hosts, {"merge_trace": merge_trace}),
            SinkContext(
                inventory=normalize_inventory(hosts, merge_trace=merge_trace),
                params={"merge_trace": merge_trace},
            ),
        )

    def testRenderInjectsSinkContextIntoMakoTemplates(self):
        hosts = {
            "app.local": {
                "name": "app.local",
                "ansible_facts": {},
            }
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            template_path = os.path.join(tmpdir, "sink_test.tpl")
            with open(template_path, "w", encoding="utf8") as handle:
                handle.write("${sink.inventory.metadata.host_count}|${normalized_inventory.metadata.host_count}")
            output = Render(template_path, [tmpdir]).render(hosts, {})
        if isinstance(output, bytes):
            output = output.decode("utf8")
        self.assertEqual(output, "1|1")

    def testRenderInjectsSinkContextIntoPythonTemplates(self):
        hosts = {
            "app.local": {
                "name": "app.local",
                "ansible_facts": {},
            }
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            template_path = os.path.join(tmpdir, "sink_test.py")
            with open(template_path, "w", encoding="utf8") as handle:
                handle.write(
                    "def render(hosts, vars=None, tpl_dirs=None):\n"
                    "    vars = {} if vars is None else vars\n"
                    "    return f\"{vars['sink'].inventory.metadata.host_count}|{vars['normalized_inventory'].metadata.host_count}\"\n"
                )
            output = Render(template_path, [tmpdir]).render(hosts, {})
        self.assertEqual(output, "1|1")

    def testSqlSinkRendersNormalizedInventory(self):
        hosts = {
            "app.local": {
                "name": "app.local",
                "ansible_facts": {
                    "ansible_fqdn": "app.local",
                    "ansible_default_ipv4": {"address": "10.1.2.3"},
                    "ansible_distribution": "Debian",
                    "ansible_distribution_version": "12",
                    "ansible_system": "Linux",
                    "ansible_kernel": "6.1.0",
                    "ansible_architecture": "x86_64",
                    "ansible_userspace_architecture": "x86_64",
                    "ansible_virtualization_type": "kvm",
                    "ansible_virtualization_role": "guest",
                    "ansible_processor": ["0", "Example CPU"],
                    "ansible_processor_vcpus": 4,
                    "ansible_memtotal_mb": 8192,
                    "ansible_mounts": [
                        {"mount": "/", "size_total": 20 * 1073741824, "size_available": 8 * 1073741824},
                    ],
                },
            },
            "quote's-host.local": {
                "name": "quote's-host.local",
                "ansible_facts": {
                    "ansible_fqdn": "quote's-host.local",
                    "ansible_distribution": "Debian",
                    "ansible_distribution_version": "12",
                    "ansible_system": "Linux",
                    "ansible_virtualization_type": "kvm",
                    "ansible_virtualization_role": "guest",
                },
            },
        }
        inventory = normalize_inventory(hosts)
        output = render_sql_inventory(inventory)
        self.assertIn("DROP TABLE IF EXISTS hosts;", output)
        self.assertIn("CREATE TABLE hosts", output)
        self.assertIn("'app.local'", output)
        self.assertIn("'10.1.2.3'", output)
        self.assertIn("'Example CPU'", output)
        self.assertIn("quote''s-host.local", output)
        self.assertEqual(output.count("INSERT INTO hosts"), 2)

    def testSqlSinkReturnsStructuredInventoryResult(self):
        hosts = {
            "app.local": {
                "name": "app.local",
                "ansible_facts": {},
            }
        }
        result = render_sql_inventory_result(normalize_inventory(hosts))
        self.assertEqual(
            result,
            SinkResult(
                kind="sql",
                content=result.content,
                metadata={"host_count": 1, "statement_count": 3},
                warnings=(),
            ),
        )
        self.assertIn("INSERT INTO hosts", result.content)
        self.assertEqual(result.kind, "sql")

    def testSqlSinkConsumesSinkContext(self):
        hosts = {
            "app.local": {
                "name": "app.local",
                "ansible_facts": {},
            }
        }
        sink = build_sink_context(hosts, {})
        output = render_sql_sink(sink)
        self.assertIn("INSERT INTO hosts", output)
        self.assertIn("'app.local'", output)

    def testSqlSinkResultConsumesSinkContext(self):
        hosts = {
            "app.local": {
                "name": "app.local",
                "ansible_facts": {},
            }
        }
        sink = build_sink_context(hosts, {})
        result = render_sql_sink_result(sink)
        self.assertEqual(result.kind, "sql")
        self.assertEqual(result.metadata["host_count"], 1)
        self.assertEqual(result.metadata["statement_count"], 3)
        self.assertIn("'app.local'", result.content)

    def testSqlSinkImplementsBaseSinkContract(self):
        self.assertTrue(issubclass(SQLSink, BaseSink))

    def testSqlSinkWriteHostsUsesSinkContract(self):
        hosts = {
            "app.local": {
                "name": "app.local",
                "ansible_facts": {},
            }
        }
        result = SQLSink().write_hosts(hosts, {})
        self.assertEqual(result.kind, "sql")
        self.assertEqual(result.metadata["host_count"], 1)
        self.assertEqual(result.metadata["statement_count"], 3)
        self.assertIn("'app.local'", result.content)

    def testPostgresSinkImplementsBaseSinkContract(self):
        self.assertTrue(issubclass(PostgresSink, BaseSink))

    def testPostgresSinkReturnsDryRunPlan(self):
        hosts = {
            "app.local": {
                "name": "app.local",
                "groups": {"prod", "db"},
                "ansible_facts": {
                    "ansible_interfaces": ["eth0"],
                    "ansible_mounts": [{"mount": "/", "size_total": 1, "size_available": 1}],
                },
            }
        }
        result = write_postgres(
            normalize_inventory(hosts),
            PostgresConnectionParams(host="db.example.org", dbname="cmdb", user="cmdb_ingest", schema="ansible_cmdb"),
            PostgresImportOptions(import_label="nightly-prod", upsert_mode="merge", dry_run=True),
        )
        self.assertEqual(result.kind, "postgres")
        self.assertIn("PostgreSQL import dry run", result.content)
        self.assertIn("Schema: ansible_cmdb", result.content)
        self.assertEqual(result.metadata["host_count"], 1)
        self.assertEqual(result.metadata["group_count"], 2)
        self.assertEqual(result.metadata["interface_count"], 1)
        self.assertEqual(result.metadata["mount_count"], 1)
        self.assertTrue(result.metadata["dry_run"])
        self.assertEqual(result.metadata["connection"]["schema"], "ansible_cmdb")
        self.assertEqual(len(result.warnings), 1)
        self.assertEqual(result.warnings[0].code, "dry_run_only")

    def testPostgresSinkWriteHostsUsesBaseContract(self):
        hosts = {
            "app.local": {
                "name": "app.local",
                "ansible_facts": {},
            }
        }
        sink = PostgresSink(
            PostgresConnectionParams(dsn="postgresql://cmdb_ingest@db.example.org/cmdb", schema="ansible_cmdb"),
            PostgresImportOptions(import_label="manual", dry_run=True),
        )
        result = sink.write_hosts(hosts, {})
        self.assertEqual(result.kind, "postgres")
        self.assertTrue(result.metadata["connection"]["dsn_configured"])
        self.assertEqual(result.metadata["connection"]["schema"], "ansible_cmdb")
        self.assertEqual(result.metadata["import_label"], "manual")

    def testPostgresSinkRejectsLiveWritesForNow(self):
        with self.assertRaises(NotImplementedError):
            PostgresSink(
                PostgresConnectionParams(dsn="postgresql://cmdb_ingest@db.example.org/cmdb"),
                PostgresImportOptions(dry_run=False),
            ).write_inventory(normalize_inventory({"app.local": {"name": "app.local", "ansible_facts": {}}}))

    def testSqlNativeRendererUsesPythonSinkModule(self):
        tpl_dir = [fixture("..", "src", "ansiblecmdb_ng", "data", "tpl")]
        hosts = {
            "app.local": {
                "name": "app.local",
                "ansible_facts": {
                    "ansible_distribution": "Debian",
                    "ansible_distribution_version": "12",
                    "ansible_system": "Linux",
                },
            }
        }
        params = {
            "version": "test",
            "data_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
            "lib_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
            "log": logging.getLogger(__name__),
            "local_js": "0",
            "columns": None,
            "exclude_columns": None,
            "cust_cols": [],
        }
        output = Render("sql_native", tpl_dir).render(hosts, params)
        self.assertIn("INSERT INTO hosts", output)
        self.assertIn("'app.local'", output)

    def testPresenterBuildsOperatingSystemRows(self):
        host = {
            "ansible_facts": {
                "ansible_system": "Linux",
                "ansible_os_family": "Debian",
                "ansible_distribution": "Debian",
                "ansible_distribution_version": "12",
                "ansible_distribution_release": "bookworm",
                "ansible_kernel": "6.1.0",
                "ansible_userspace_bits": "64",
                "ansible_userspace_architecture": "x86_64",
                "ansible_date_time": {"iso8601": "2026-04-16T12:34:56Z"},
                "ansible_selinux": {"status": "disabled"},
                "ansible_pkg_mgr": "apt",
            }
        }
        self.assertEqual(
            host_os_rows(host),
            [
                {"label": "System", "value": "Linux"},
                {"label": "OS Family", "value": "Debian"},
                {"label": "Distribution", "value": "Debian"},
                {"label": "Distribution version", "value": "12"},
                {"label": "Distribution release", "value": "bookworm"},
                {"label": "Kernel", "value": "6.1.0"},
                {"label": "Userspace bits", "value": "64"},
                {"label": "Userspace_architecture", "value": "x86_64"},
                {"label": "Date time", "value": "2026-04-16T12:34:56Z"},
                {"label": "Locale / Encoding", "value": "Unknown"},
                {"label": "SELinux", "value": {"status": "disabled"}},
                {"label": "Package manager", "value": "apt"},
            ],
        )

    def testPresenterBuildsNetworkSummaryRows(self):
        host = {
            "ansible_facts": {
                "ansible_hostname": "web01",
                "ansible_domain": "example.com",
                "ansible_fqdn": "web01.example.com",
                "ansible_os_family": "Windows",
                "ansible_ip_addresses": ["fe80::1", "10.20.30.40"],
                "ansible_all_ipv6_addresses": ["fe80::1"],
            }
        }
        self.assertEqual(
            host_network_summary_rows(host),
            [
                {"label": "Hostname", "value": "web01"},
                {"label": "Domain", "value": "example.com"},
                {"label": "FQDN", "value": "web01.example.com"},
                {"label": "All IPv4", "value": "10.20.30.40"},
                {"label": "All IPv6", "value": "fe80::1"},
            ],
        )

    def testPresenterBuildsStorageRows(self):
        host = {
            "ansible_facts": {
                "ansible_devices": {
                    "sda": {"size": "100.00 GB"},
                },
                "ansible_mounts": [
                    {"mount": "/", "size_total": 10737418240},
                ],
            }
        }
        self.assertEqual(
            host_storage_rows(host),
            [
                {
                    "label": "Devices",
                    "value": {"sda": {"size": "100.00 GB"}},
                },
                {
                    "label": "Mounts",
                    "value": [{"mount": "/", "size_total": 10737418240}],
                },
            ],
        )

    def testPresenterBuildsNetworkDetailRows(self):
        host = {
            "ansible_facts": {
                "ansible_hostname": "winhost",
                "ansible_domain": "example.com",
                "ansible_fqdn": "winhost.example.com",
                "ansible_os_family": "Windows",
                "ansible_ip_addresses": ["fe80::1", "10.20.30.40"],
                "ansible_all_ipv6_addresses": ["fe80::1"],
            }
        }
        self.assertEqual(
            host_network_detail_rows(host),
            [
                {"label": "Hostname", "value": "winhost"},
                {"label": "Domain", "value": "example.com"},
                {"label": "FQDN", "value": "winhost.example.com"},
                {"label": "Main IP", "value": "10.20.30.40"},
                {"label": "All IPv4", "value": ["10.20.30.40"]},
                {"label": "All IPv6", "value": ["fe80::1"]},
            ],
        )

    def testPresenterBuildsSupplementalFactBlocks(self):
        host = {
            "ansible_facts": {
                "ansible_local": {
                    "site": {"role": "db"},
                },
                "facter_domain": "example.com",
                "facter_environment": "prod",
                "other_fact": "ignore",
            },
            "custom_facts": {
                "generated_by": "controller",
            },
        }
        self.assertEqual(
            host_local_facts(host),
            {
                "site": {"role": "db"},
            },
        )
        self.assertEqual(
            host_facter_facts(host),
            {
                "facter_domain": "example.com",
                "facter_environment": "prod",
            },
        )
        self.assertEqual(
            host_custom_facts(host),
            {
                "generated_by": "controller",
            },
        )

    def testPresenterBuildsCustomVariableRows(self):
        host = {
            "hostvars": {
                "z_last": "done",
                "a_first": {"nested": True},
                "m_mid": ["one", "two"],
            }
        }
        self.assertEqual(
            host_custom_var_rows(host),
            [
                {"label": "a_first", "value": {"nested": True}},
                {"label": "m_mid", "value": ["one", "two"]},
                {"label": "z_last", "value": "done"},
            ],
        )

    def testParseExcludeVarsSupportsCommaSeparatedList(self):
        self.assertEqual(
            parse_exclude_vars("ansible_*, vault_*, site_defaults"),
            ["ansible_*", "vault_*", "site_defaults"],
        )

    def testResolveExcludeVarsMergesCliAndFilePatterns(self):
        self.assertEqual(
            resolve_exclude_vars("ansible_*", fixture("exclude_vars.yaml")),
            ["ansible_*", "dtap", "comment"],
        )

    def testSourceVersionNormalizesMaster(self):
        self.assertEqual(get_source_version(), "0.dev0+master")

    def testBuildVersionPrefersEnvironmentOverride(self):
        self.assertEqual(
            get_build_version({"ANSIBLE_CMDB_NG_BUILD_VERSION": "1.2.3"}),
            "1.2.3",
        )

    def testVendoredMakoWarningRegexMatchesBothImportShapes(self):
        pattern = re.compile(ansiblecmdb_ng.VENDORED_MAKO_WARNING_MODULE_RE)
        self.assertTrue(pattern.match("mako.template"))
        self.assertTrue(pattern.match("ansiblecmdb_ng._vendor.mako.template"))


class RenderTestCase(unittest.TestCase):
    def testRenderFindsSuffixlessPyTemplateName(self):
        renderer = Render("html_fancy_split", [fixture("..", "src", "ansiblecmdb_ng", "data", "tpl")])
        self.assertTrue(renderer.tpl_file.endswith("html_fancy_split.py"))

    def testRenderFindsExplicitPyTemplateName(self):
        renderer = Render("html_fancy_split.py", [fixture("..", "src", "ansiblecmdb_ng", "data", "tpl")])
        self.assertTrue(renderer.tpl_file.endswith("html_fancy_split.py"))

    def testRenderFindsExplicitTplTemplateName(self):
        renderer = Render("html_fancy.tpl", [fixture("..", "src", "ansiblecmdb_ng", "data", "tpl")])
        self.assertTrue(renderer.tpl_file.endswith("html_fancy.tpl"))

    def testHtmlFancyLocalJsInlinesAssets(self):
        renderer = Render("html_fancy", [fixture("..", "src", "ansiblecmdb_ng", "data", "tpl")])
        hosts = {
            "example.local": {
                "name": "example.local",
                "hostvars": {},
                "groups": set(),
                "ansible_facts": {"ansible_hostname": "example"},
            }
        }
        params = {
            "version": "test",
            "data_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
            "lib_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
            "log": logging.getLogger(__name__),
            "local_js": "1",
            "columns": [],
            "exclude_columns": [],
            "cust_cols": [],
        }
        output = renderer.render(hosts, params)
        if isinstance(output, bytes):
            output = output.decode("utf8")
        self.assertNotIn("file://", output)
        self.assertIn("/*! jQuery v1.10.2", output)
        self.assertNotIn("sort_both.png", output)
        self.assertNotIn("sort_desc.png", output)
        self.assertNotIn("sort_asc.png", output)

    def testHtmlFancyIncludesBrandStyles(self):
        renderer = Render("html_fancy", [fixture("..", "src", "ansiblecmdb_ng", "data", "tpl")])
        hosts = {
            "example.local": {
                "name": "example.local",
                "hostvars": {},
                "groups": set(),
                "ansible_facts": {"ansible_hostname": "example"},
            }
        }
        params = {
            "version": "test",
            "data_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
            "lib_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
            "log": logging.getLogger(__name__),
            "local_js": "0",
            "columns": [],
            "exclude_columns": [],
            "cust_cols": [],
        }
        output = renderer.render(hosts, params)
        if isinstance(output, bytes):
            output = output.decode("utf8")
        self.assertIn("Ansible-CMDB-ng", output)
        self.assertIn("--brand-navy: #041E42;", output)
        self.assertIn("--brand-steel-900: #17385D;", output)
        self.assertIn("--brand-panel-strong: rgba(4, 30, 66, 0.92);", output)
        self.assertIn('"Tide Sans", "Red Hat Display", Arial, sans-serif', output)
        self.assertIn("@media (max-width: 900px)", output)
        self.assertIn("linear-gradient(180deg, var(--brand-steel-900) 0%, var(--brand-steel-800) 34%, var(--brand-steel-700) 100%);", output)
        self.assertIn("border-radius: 999px;", output)
        self.assertIn("#col_toggles {", output)
        self.assertIn("top: 88px;", output)
        self.assertIn("backdrop-filter: blur(12px);", output)
        self.assertIn("#overview_status", output)
        self.assertIn("#host_overview_shell {", output)
        self.assertIn("--host-overview-sticky-top: 0px;", output)
        self.assertIn("--host-overview-toolbar-offset: 0px;", output)
        self.assertIn("--host-overview-scrollbar-offset: 0px;", output)
        self.assertIn("--host-overview-body-offset: 0px;", output)
        self.assertIn("--host-overview-body-max-height: none;", output)
        self.assertIn("#host_overview_toolbar {", output)
        self.assertIn("#host_overview_toolbar_meta {", output)
        self.assertIn("#host_overview_status {", output)
        self.assertIn("#host_overview_top_scroller {", output)
        self.assertIn("position: sticky;", output)
        self.assertIn("top: calc(var(--host-overview-sticky-top) + var(--host-overview-toolbar-offset));", output)
        self.assertIn("top: calc(var(--host-overview-sticky-top) + var(--host-overview-toolbar-offset) + var(--host-overview-scrollbar-offset)) !important;", output)
        self.assertIn('id="host_overview_top_scroller"', output)
        self.assertIn('id="host_overview_toolbar"', output)
        self.assertIn("#host_overview_shell #host_overview_tbl_wrapper {", output)
        self.assertIn("overflow: visible;", output)
        self.assertIn("#host_overview_shell .dataTables_scrollHead {", output)
        self.assertIn("#host_overview_shell .dataTables_scrollBody {", output)
        self.assertIn("overflow-x: auto;", output)
        self.assertIn("-webkit-overflow-scrolling: touch;", output)
        self.assertIn("padding-top: var(--host-overview-body-offset);", output)
        self.assertIn("@media (max-height: 900px) {", output)
        self.assertIn("overflow-y: auto !important;", output)
        self.assertIn("max-height: var(--host-overview-body-max-height);", output)
        self.assertIn("overscroll-behavior: contain;", output)
        self.assertIn("width: max-content !important;", output)
        self.assertIn("min-width: 100%;", output)
        self.assertIn("function syncOverviewTopScroller()", output)
        self.assertIn("function bindOverviewTopScroller()", output)
        self.assertIn("function syncOverviewStatus()", output)
        self.assertIn("function parsePixelValue(value)", output)
        self.assertIn("var compactViewport = viewportHeight > 0 && viewportHeight <= 900;", output)
        self.assertIn("'--host-overview-body-max-height'", output)
        self.assertIn("Math.max(220, viewportHeight - stickyTop - toolbarHeight - scrollbarHeight - headWrapHeight - 48)", output)
        self.assertIn("toolbarMeta.insertBefore(filter, toolbarMeta.firstChild);", output)
        self.assertIn("window.addEventListener('scroll', syncOverviewTopScroller, { passive: true });", output)
        self.assertIn("inlineStatus.innerHTML = '<span class=\"detail\">' + statusText + '</span>';", output)
        self.assertIn("scrollX: true,", output)
        self.assertIn("scrollCollapse: true,", output)
        self.assertIn("#host_overview thead th:first-child,", output)
        self.assertIn("#host_overview .dataTables_scrollHead thead th:first-child {", output)
        self.assertIn("background: rgba(23, 56, 93, 0.98);", output)
        self.assertIn("box-shadow: 12px 0 18px rgba(4, 30, 66, 0.22);", output)
        self.assertIn("font-size: 1.02rem;", output)
        self.assertIn("font-weight: 700;", output)
        self.assertIn("overflow-wrap: anywhere;", output)
        self.assertIn("word-break: break-word;", output)
        self.assertIn("white-space: nowrap;", output)
        self.assertIn("td.cmdb-wrap-long {", output)
        self.assertIn("max-width: 28rem;", output)
        self.assertIn("#host_overview tbody td:first-child a {", output)
        self.assertIn('content: "↕";', output)
        self.assertIn('content: "↗";', output)
        self.assertIn("function markLongOverviewCells()", output)
        self.assertIn("function settleOverviewLayout()", output)
        self.assertIn("textLength >= 96", output)
        self.assertIn("table.columns.adjust().draw(false);", output)

    def testHtmlFancySplitDefaultsCommentAndExtIdVisible(self):
        renderer = Render("html_fancy_split", [fixture("..", "src", "ansiblecmdb_ng", "data", "tpl")])
        with tempfile.TemporaryDirectory() as tmpdir:
            output = renderer.render(
                {
                    "example.local": {
                        "name": "example.local",
                        "hostvars": {"comment": "note", "ext_id": "srv-1"},
                        "groups": set(),
                        "ansible_facts": {"ansible_hostname": "example"},
                    }
                },
                {
                    "version": "test",
                    "output_dir": tmpdir,
                    "data_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
                    "lib_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
                    "log": logging.getLogger(__name__),
                    "local_js": "1",
                    "columns": None,
                    "exclude_columns": None,
                    "cust_cols": [],
                },
            )
            self.assertIsNone(output)
            with open(os.path.join(tmpdir, "index.html"), encoding="utf8") as fh:
                overview = fh.read()
        self.assertIn('"comment": true,', overview)
        self.assertIn('"ext_id": true,', overview)

    def testMarkdownSplitRespectsOutputDirParam(self):
        renderer = Render("markdown_split", [fixture("..", "src", "ansiblecmdb_ng", "data", "tpl")])
        hosts = {
            "example.local": {
                "name": "example.local",
                "hostvars": {"z_last": "done", "a_first": {"nested": True}},
                "groups": {"prod", "db"},
                "ansible_facts": {
                    "ansible_hostname": "example",
                    "ansible_os_family": "Windows",
                    "ansible_ip_addresses": ["fe80::1", "10.20.30.40"],
                    "ansible_all_ipv6_addresses": ["fe80::1"],
                    "ansible_local": {"site": {"role": "db"}},
                    "ansible_interfaces": [{"interface_name": "Ethernet0", "mtu": 1500}],
                },
            }
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            params = {
                "output_dir": tmpdir,
                "version": "test",
                "data_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
            }
            output = renderer.render(hosts, params)
            self.assertIsNone(output)
            self.assertTrue(Path(tmpdir, "overview.md").exists())
            self.assertTrue(Path(tmpdir, "example.local.md").exists())
            detail_output = Path(tmpdir, "example.local.md").read_text(encoding="utf8")
            self.assertIn("* **Main IP**: 10.20.30.40", detail_output)
            self.assertIn("* **a_first**:", detail_output)
            self.assertIn("#### Interface: **Ethernet0**", detail_output)

    def testSparseFactsTemplatesRenderWithoutErrors(self):
        tpl_dir = [fixture("..", "src", "ansiblecmdb_ng", "data", "tpl")]
        hosts = {
            "partial.local": {
                "name": "partial.local",
                "hostvars": {},
                "groups": {"test"},
                "ansible_facts": {
                    "ansible_hostname": "partial",
                    "ansible_interfaces": ["eth0"],
                    "ansible_eth0": {
                        "ipv4": {"address": "10.0.0.10"},
                        "ipv4_secondaries": [{"address": "10.0.0.11"}],
                    },
                    "ansible_mounts": [{"size_available": 2 * 1048576000}],
                },
            },
            "missingfacts.local": {
                "name": "missingfacts.local",
                "hostvars": {},
                "groups": set(),
            },
        }
        params = {
            "version": "test",
            "data_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
            "lib_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
            "log": logging.getLogger(__name__),
            "local_js": "0",
            "columns": None,
            "exclude_columns": None,
            "cust_cols": [],
        }

        markdown_output = Render("markdown", tpl_dir).render(hosts, params)
        if isinstance(markdown_output, bytes):
            markdown_output = markdown_output.decode("utf8")
        self.assertIn("missingfacts.local", markdown_output)
        self.assertIn("No information collected", markdown_output)

        html_output = Render("html_fancy", tpl_dir).render(hosts, params)
        if isinstance(html_output, bytes):
            html_output = html_output.decode("utf8")
        self.assertIn("partial.local", html_output)
        self.assertIn("missingfacts.local", html_output)

        sql_output = Render("sql", tpl_dir).render(hosts, params)
        if isinstance(sql_output, bytes):
            sql_output = sql_output.decode("utf8")
        self.assertIn("partial.local", sql_output)

    def testSparseFactsSplitTemplatesRenderWithoutErrors(self):
        tpl_dir = [fixture("..", "src", "ansiblecmdb_ng", "data", "tpl")]
        hosts = {
            "partial.local": {
                "name": "partial.local",
                "hostvars": {},
                "groups": {"test"},
                "ansible_facts": {
                    "ansible_hostname": "partial",
                    "ansible_interfaces": ["eth0"],
                    "ansible_eth0": {
                        "ipv4": {"address": "10.0.0.10"},
                    },
                    "ansible_mounts": [{"size_available": 2 * 1048576000}],
                },
            },
            "missingfacts.local": {
                "name": "missingfacts.local",
                "hostvars": {},
                "groups": set(),
            },
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            params = {
                "output_dir": tmpdir,
                "version": "test",
                "data_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
                "lib_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
                "log": logging.getLogger(__name__),
                "local_js": "0",
                "columns": None,
                "exclude_columns": None,
                "cust_cols": [],
            }

            self.assertIsNone(Render("markdown_split", tpl_dir).render(hosts, params))
            overview_md = Path(tmpdir, "overview.md").read_text(encoding="utf8")
            partial_md = Path(tmpdir, "partial.local.md").read_text(encoding="utf8")
            missing_md = Path(tmpdir, "missingfacts.local.md").read_text(encoding="utf8")
            self.assertIn("missingfacts.local", overview_md)
            self.assertIn("* **Hostname**: partial", partial_md)
            self.assertIn("No information collected", missing_md)

        with tempfile.TemporaryDirectory() as tmpdir:
            params = {
                "output_dir": tmpdir,
                "version": "test",
                "data_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
                "lib_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
                "log": logging.getLogger(__name__),
                "local_js": "0",
                "columns": None,
                "exclude_columns": None,
                "cust_cols": [],
            }

            self.assertIsNone(Render("html_fancy_split", tpl_dir).render(hosts, params))
            overview_html = Path(tmpdir, "index.html").read_text(encoding="utf8")
            partial_html = Path(tmpdir, "partial.local.html").read_text(encoding="utf8")
            missing_html = Path(tmpdir, "missingfacts.local.html").read_text(encoding="utf8")
            self.assertIn("missingfacts.local", overview_html)
            self.assertIn("partial.local", partial_html)
            self.assertIn("No host information collected", missing_html)

    def testMarkdownTemplateUsesPresenterDetailRows(self):
        tpl_dir = [fixture("..", "src", "ansiblecmdb_ng", "data", "tpl")]
        hosts = {
            "winhost.local": {
                "name": "winhost.local",
                "hostvars": {"z_last": "done", "a_first": {"nested": True}},
                "groups": {"prod", "db"},
                "ansible_facts": {
                    "ansible_hostname": "winhost",
                    "ansible_domain": "example.com",
                    "ansible_fqdn": "winhost.example.com",
                    "ansible_os_family": "Windows",
                    "ansible_ip_addresses": ["fe80::1", "10.20.30.40"],
                    "ansible_all_ipv6_addresses": ["fe80::1"],
                    "ansible_local": {"site": {"role": "db"}},
                    "ansible_interfaces": [{"interface_name": "Ethernet0", "mtu": 1500}],
                },
            }
        }
        params = {
            "version": "test",
            "data_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
            "lib_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
            "log": logging.getLogger(__name__),
            "local_js": "0",
            "columns": None,
            "exclude_columns": None,
            "cust_cols": [],
        }

        markdown_output = Render("markdown", tpl_dir).render(hosts, params)
        if isinstance(markdown_output, bytes):
            markdown_output = markdown_output.decode("utf8")
        self.assertIn("* **Main IP**: 10.20.30.40", markdown_output)
        self.assertIn("* **All IPv4**:", markdown_output)
        self.assertIn("#### Interface: **Ethernet0**", markdown_output)
        self.assertIn("* **a_first**:", markdown_output)

    def testSqlTemplateUsesSharedPresenterRules(self):
        tpl_dir = [fixture("..", "src", "ansiblecmdb_ng", "data", "tpl")]
        hosts = {
            "openbsd.local": {
                "name": "openbsd.local",
                "hostvars": {},
                "groups": set(),
                "ansible_facts": {
                    "ansible_fqdn": "openbsd.local",
                    "ansible_distribution": "OpenBSD",
                    "ansible_distribution_release": "7.5",
                    "ansible_system": "OpenBSD",
                    "ansible_processor_count": 4,
                    "ansible_mounts": [{"mount": "/", "size_total": 10 * 1073741824, "size_available": 3 * 1073741824}],
                },
            },
            "winhost.local": {
                "name": "winhost.local",
                "hostvars": {},
                "groups": set(),
                "ansible_facts": {
                    "ansible_fqdn": "winhost.local",
                    "ansible_os_family": "Windows",
                    "ansible_ip_addresses": ["fe80::1", "192.168.50.20"],
                },
            },
        }
        params = {
            "version": "test",
            "data_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
            "lib_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
            "log": logging.getLogger(__name__),
            "local_js": "0",
            "columns": None,
            "exclude_columns": None,
            "cust_cols": [],
        }

        sql_output = Render("sql", tpl_dir).render(hosts, params)
        if isinstance(sql_output, bytes):
            sql_output = sql_output.decode("utf8")
        self.assertIn('"192.168.50.20"', sql_output)
        self.assertIn('"7.5"', sql_output)
        self.assertIn(',\n        0,\n        0.0,\n        10.0,\n        3.0', sql_output)

    def testHtmlFancyUsesSharedUsageBarPresenterLogic(self):
        tpl_dir = [fixture("..", "src", "ansiblecmdb_ng", "data", "tpl")]
        hosts = {
            "usage.local": {
                "name": "usage.local",
                "hostvars": {},
                "groups": set(),
                "ansible_facts": {
                    "ansible_memory_mb": {
                        "nocache": {"used": 4096},
                        "real": {"total": 8192},
                        "swap": {"used": 1024, "total": 2048},
                    },
                    "ansible_mounts": [
                        {"mount": "/", "size_total": 10 * 1073741824, "size_available": 3 * 1073741824},
                    ],
                },
            }
        }
        params = {
            "version": "test",
            "data_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
            "lib_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
            "log": logging.getLogger(__name__),
            "local_js": "0",
            "columns": ["mem_usage", "swap_usage", "disk_usage"],
            "exclude_columns": None,
            "cust_cols": [],
        }

        html_output = Render("html_fancy", tpl_dir).render(hosts, params)
        if isinstance(html_output, bytes):
            html_output = html_output.decode("utf8")
        self.assertIn("(4.0 / 8.0 GiB)", html_output)
        self.assertIn("(1.0 / 2.0 GiB)", html_output)
        self.assertIn("width:70.0px", html_output)
        self.assertIn("(7.0 / 10.0 GiB)", html_output)
        self.assertIn("\n        /\n", html_output)

    def testHtmlFancyUsesPresenterFactBlocks(self):
        tpl_dir = [fixture("..", "src", "ansiblecmdb_ng", "data", "tpl")]
        hosts = {
            "facts.local": {
                "name": "facts.local",
                "hostvars": {},
                "groups": set(),
                "ansible_facts": {
                    "ansible_hostname": "facts",
                    "ansible_local": {"site": {"role": "db"}},
                    "facter_domain": "example.com",
                    "facter_environment": "prod",
                },
                "custom_facts": {
                    "generated_by": "controller",
                },
            }
        }
        params = {
            "version": "test",
            "data_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
            "lib_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
            "log": logging.getLogger(__name__),
            "local_js": "0",
            "columns": None,
            "exclude_columns": None,
            "cust_cols": [],
        }

        html_output = Render("html_fancy", tpl_dir).render(hosts, params)
        if isinstance(html_output, bytes):
            html_output = html_output.decode("utf8")
        self.assertIn("Host local facts", html_output)
        self.assertIn("Facter facts", html_output)
        self.assertIn("Custom facts", html_output)
        self.assertIn("generated_by", html_output)
        self.assertIn("facter_domain", html_output)

    def testHtmlFancyUsesPresenterGroupsAndCustomVariables(self):
        tpl_dir = [fixture("..", "src", "ansiblecmdb_ng", "data", "tpl")]
        hosts = {
            "vars.local": {
                "name": "vars.local",
                "hostvars": {
                    "z_last": "done",
                    "a_first": {"nested": True},
                },
                "groups": {"prod", "db"},
                "ansible_facts": {
                    "ansible_hostname": "vars",
                },
            }
        }
        params = {
            "version": "test",
            "data_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
            "lib_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
            "log": logging.getLogger(__name__),
            "local_js": "0",
            "columns": None,
            "exclude_columns": None,
            "cust_cols": [],
        }

        html_output = Render("html_fancy", tpl_dir).render(hosts, params)
        if isinstance(html_output, bytes):
            html_output = html_output.decode("utf8")
        self.assertIn("Groups", html_output)
        self.assertIn("<li>db</li>", html_output)
        self.assertIn("<li>prod</li>", html_output)
        self.assertIn("Custom variables", html_output)
        self.assertIn("a_first", html_output)
        self.assertIn("nested", html_output)

    def testHtmlFancyUsesPresenterNetworkSectionLogic(self):
        tpl_dir = [fixture("..", "src", "ansiblecmdb_ng", "data", "tpl")]
        hosts = {
            "network.local": {
                "name": "network.local",
                "hostvars": {},
                "groups": set(),
                "ansible_facts": {
                    "ansible_hostname": "network",
                    "ansible_interfaces": ["eth0", "eth1"],
                    "ansible_eth0": {
                        "ipv4": {
                            "address": "10.0.0.10",
                            "network": "10.0.0.0",
                            "netmask": "255.255.255.0",
                        },
                    },
                    "ansible_eth1": None,
                },
            },
            "windows.local": {
                "name": "windows.local",
                "hostvars": {},
                "groups": set(),
                "ansible_facts": {
                    "ansible_hostname": "windows",
                    "ansible_os_family": "Windows",
                    "ansible_interfaces": [{"interface_name": "Ethernet0", "mtu": 1500}],
                },
            },
        }
        params = {
            "version": "test",
            "data_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
            "lib_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
            "log": logging.getLogger(__name__),
            "local_js": "0",
            "columns": None,
            "exclude_columns": None,
            "cust_cols": [],
        }

        html_output = Render("html_fancy", tpl_dir).render(hosts, params)
        if isinstance(html_output, bytes):
            html_output = html_output.decode("utf8")
        self.assertIn("IPv4 Networks", html_output)
        self.assertIn("No information available", html_output)
        self.assertIn("Ethernet0", html_output)
        self.assertEqual(html_output.count("IPv4 Networks"), 1)

    def testCsvAndTxtTableTemplatesHandleSparseFacts(self):
        tpl_dir = [fixture("..", "src", "ansiblecmdb_ng", "data", "tpl")]
        hosts = {
            "partial.local": {
                "name": "partial.local",
                "hostvars": {},
                "groups": {"test"},
                "ansible_facts": {
                    "ansible_distribution": "Debian",
                    "ansible_distribution_version": "12",
                    "ansible_mounts": [{"size_available": 2 * 1048576000}],
                },
            },
            "missingfacts.local": {
                "name": "missingfacts.local",
                "hostvars": {},
                "groups": set(),
            },
        }
        params = {
            "version": "test",
            "data_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
            "lib_dir": fixture("..", "src", "ansiblecmdb_ng", "data"),
            "log": logging.getLogger(__name__),
            "local_js": "0",
            "columns": None,
            "exclude_columns": None,
            "cust_cols": [],
        }

        csv_stdout = io.StringIO()
        with redirect_stdout(csv_stdout):
            Render("csv", tpl_dir).render(hosts, params)
        self.assertIn('"Name"', csv_stdout.getvalue())
        self.assertIn('"partial.local"', csv_stdout.getvalue())

        table_stdout = io.StringIO()
        with redirect_stdout(table_stdout):
            Render("txt_table", tpl_dir).render(hosts, params)
        self.assertIn("Name", table_stdout.getvalue())
        self.assertIn("partial.local", table_stdout.getvalue())


if __name__ == "__main__":
    unittest.main(exit=True)
