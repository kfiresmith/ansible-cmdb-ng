<%
import sys
import logging
from ansiblecmdb_ng.presenter import column_values, column_widths, select_columns, summary_columns

log = logging.getLogger(__name__)

col_space = 2
visible_columns = select_columns(summary_columns(include_mac=True), columns)
col_longest = column_widths(hosts, visible_columns)

# Print out headers
for col in visible_columns:
  sys.stdout.write(col['title'].ljust(col_longest[col['title']] + col_space))
sys.stdout.write('\n')

for col in visible_columns:
  sys.stdout.write(u'-' * col_longest[col['title']] + (u' ' * col_space))
sys.stdout.write('\n')

# Print out columns
for hostname, host in sorted(hosts.items()):
  if 'ansible_facts' not in host:
    log.warning(u'{0}: No info collected.'.format(hostname))
  else:
    for col, value in zip(visible_columns, column_values(host, visible_columns)):
      sys.stdout.write(value.ljust(col_longest[col['title']]) + (' ' * col_space))
  sys.stdout.write('\n')
%>
