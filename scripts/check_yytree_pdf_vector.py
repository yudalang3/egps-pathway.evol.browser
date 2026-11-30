"""Compatibility entry point for the shared export verifier."""

import sys

from check_yytree_exports_structural import main

if __name__ == "__main__":
    sys.argv.append("--require-pdf-pixels")
    main()
