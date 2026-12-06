#!/usr/bin/env python3
"""TaskFlow entry point.

    python main.py                 interactive menu
    python main.py list            one-shot commands (add / list / update / done / delete / search / report / charts / export / import)
    python main.py --help
"""
import sys

from taskflow.cli import main

if __name__ == "__main__":
    sys.exit(main())
