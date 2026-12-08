# libde265
Drop optional `qtbase5-dev | libqt4-dev` Build-Depend (only used for the optional `sherlock265` demo player; `debian/rules` already guards its installation with `if [ -e .../sherlock265 ]`). Unblocks `libde265` -> `libheif` -> `gimp` and `gst-plugins-bad1.0`.
