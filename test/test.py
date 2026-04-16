import os
import sys
import tempfile
import unittest
import logging
from pathlib import Path


TEST_DIR = Path(__file__).resolve().parent
ROOT_DIR = TEST_DIR.parent
sys.path.insert(0, str(ROOT_DIR / "lib"))
sys.path.insert(0, str(ROOT_DIR / "src"))

import ansiblecmdb_ng
from ansiblecmdb_ng.cli import load_exclude_vars_file, parse_exclude_vars, resolve_exclude_vars
from ansiblecmdb_ng.parser import HostsParser
from ansiblecmdb_ng.render import Render
from ansiblecmdb_ng.util import deepupdate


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


class RenderTestCase(unittest.TestCase):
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
        self.assertIn("data:image/png;base64,", output)
        self.assertIn("/*! jQuery v1.10.2", output)

    def testMarkdownSplitRespectsOutputDirParam(self):
        renderer = Render("markdown_split", [fixture("..", "src", "ansiblecmdb_ng", "data", "tpl")])
        hosts = {
            "example.local": {
                "name": "example.local",
                "hostvars": {},
                "groups": set(),
                "ansible_facts": {"ansible_hostname": "example"},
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


if __name__ == "__main__":
    unittest.main(exit=True)
