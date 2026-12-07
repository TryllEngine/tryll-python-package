"""``python -m tryll_client`` — the same commands as the ``tryll-client`` script."""

import sys

from tryll_client.cli import main

if __name__ == "__main__":
    sys.exit(main())
