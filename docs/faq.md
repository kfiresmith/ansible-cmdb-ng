## Solaris machines have no disk information

Ansible currently does not include disk size information for Solaris hosts. As
such, we can't include it in the output of Ansible-cmdb. See issue #24 for more
information.

## The output HTML file doesn't work on other computers.

When you transfer the output HTML file of ansible-cmdb-ng and try to open it in
the browser on another computer, you'll find that it doesn't work properly.

This is usually caused by where the Javascript assets are loaded from.

For the single-file `html_fancy` template, the default `local_js=0` setting
loads assets from the network and works best when the HTML is viewed over HTTP
or HTTPS. If you want a portable standalone HTML file instead, use
`local_js=1`; the required JS and image assets are inlined into the generated
document.

For portable static output, prefer the split template and ask it to stage its
own local assets:

    ansible-cmdb-ng -t html_fancy_split -p output_dir=cmdb,local_js=1 out/

This writes the HTML files plus a sibling `static/` directory that can be moved
or hosted together.
