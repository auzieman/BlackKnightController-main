#!ipxe
set base-url http://${dictionary.pxe_http_host}/netboot/debian/trixie/amd64
set preseed-url http://${dictionary.pxe_http_host}/pxe/preseed/trixie-smoke-vm132.cfg
initrd --name initrd.gz ${base-url}/initrd.gz
kernel ${base-url}/linux initrd=initrd.gz auto=true priority=critical debconf/priority=critical preseed/url=${preseed-url} url=${preseed-url} hostname=${dictionary.target_install_hostname} domain=${dictionary.target_install_domain} interface=auto netcfg/choose_interface=auto netcfg/dhcp_timeout=${dictionary.netcfg_dhcp_timeout} ---
boot
