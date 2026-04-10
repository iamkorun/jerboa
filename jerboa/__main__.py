"""Allow running jerboa as a module: python -m jerboa."""

import sys

from jerboa.cli import main

sys.exit(main())
