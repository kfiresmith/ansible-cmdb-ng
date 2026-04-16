<%
import sys
import csv
import logging
from ansiblecmdb_ng.presenter import column_values, select_columns, summary_columns

log = logging.getLogger(__name__)
visible_columns = select_columns(summary_columns(), columns)

fieldnames = []
for col in visible_columns:
  fieldnames.append(col['title'])

writer = csv.writer(sys.stdout, delimiter=',', quotechar='"', quoting=csv.QUOTE_ALL)
writer.writerow(fieldnames)
for hostname, host in sorted(hosts.items()):
  if 'ansible_facts' not in host:
    log.warning(u'{0}: No info collected.'.format(hostname))
  else:
    writer.writerow(column_values(host, visible_columns))
%>
