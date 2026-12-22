#!/bin/bash
set -eu
v="$HOME/.cache/mtv_20261220"
export PATH="$HOME/.local/bin:$PATH"
if [ ! -f "$v/pyvenv.cfg" ]; then uv venv --python /usr/bin/python3 "$v"; fi
if [ -e /tmp/mtv_20261220/pkgs/gcc-11_*.deb ] && [ ! -e "$v/pkgs" ]; then cp -r /tmp/mtv_20261220/pkgs "$v/"; fi
mkdir -p "$v/pkgs"
cd "$v/pkgs"
if ! compgen -G 'gcc-11*.deb' >/dev/null; then
 apt-get download gcc-11 cpp-11 libgcc-11-dev libpython3.10-dev libc6-dev linux-libc-dev binutils-x86-64-linux-gnu libbinutils libctf0 libctf-nobfd0 libisl23 libmpc3 libmpfr6
fi
for f in *.deb; do dpkg-deb -x "$f" ../sysroot; done
u="$v/sysroot/usr"
export PATH="$u/bin:$PATH" LD_LIBRARY_PATH="$u/lib/x86_64-linux-gnu"
export CC="$u/bin/x86_64-linux-gnu-gcc-11" CFLAGS="-I$u/include/python3.10 -I$u/include -I$u/include/x86_64-linux-gnu -O1"
export LIBRARY_PATH="$u/lib/x86_64-linux-gnu"
sed -i "s|/usr/lib/x86_64-linux-gnu/libc_nonshared.a|$LIBRARY_PATH/libc_nonshared.a|g" "$LIBRARY_PATH/libc.so"
export UV_HTTP_TIMEOUT=350
"$CC" --version
uv pip install --python "$v/bin/python" --no-deps ete4==4.4.0
uv pip install --python "$v/bin/python" numpy==1.26.4 scipy biopython==1.83 pillow lxml requests bottle six matplotlib==3.9.4 cython setuptools wheel brotli cheroot pyqt6==6.7.1 pyqt6-qt6==6.7.3
"$v/bin/python" -c 'import ete4;print(ete4.__version__)'
