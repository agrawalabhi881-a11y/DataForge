"""DataForge CLI Entry Point.

This module provides the executable entry point for running DataForge
synthetic data generation pipelines from the command line.
"""

import sys
from dataforge.cli import main


if __name__ == "__main__":
    sys.exit(main())
