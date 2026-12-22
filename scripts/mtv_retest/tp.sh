#!/bin/bash
set -eu
v=$HOME/.cache/mtv_20261220
source "$v/bin/activate"
u="$v/sysroot/usr"
export PATH="$HOME/.local/bin:$u/bin:$PATH" LD_LIBRARY_PATH="$u/lib/x86_64-linux-gnu"
export CC="$u/bin/x86_64-linux-gnu-gcc-11" CFLAGS="-I$u/include/python3.10 -I$u/include -I$u/include/x86_64-linux-gnu -O1"
export LIBRARY_PATH="$u/lib/x86_64-linux-gnu"
uv pip install biopython==1.83 treeprofiler==2.0.4 https://github.com/dengzq1234/pastml/archive/refs/heads/pastml2ete4.zip
uv pip install --no-deps --target "$v/tp" https://github.com/etetoolkit/ete/archive/9fba76fa12e424241aeacbb95514115c8bb7543d.zip
export PYTHONPATH="$v/tp"
treeprofiler --help
treeprofiler annotate --help
