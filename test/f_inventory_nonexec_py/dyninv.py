#!/usr/bin/python

import sys

inv = """\
{
    "ungrouped": {
        "hosts": ["host8.example.com"],
        "vars": {
            "script_mode": "nonexec"
        }
    },
    "_meta" : {
        "hostvars": {
            "host8.example.com": {
                "from_meta" : true
            }
        }
    }
}
"""

sys.stdout.write(inv)
