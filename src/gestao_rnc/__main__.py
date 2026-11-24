"""Ponto de entrada: `python -m gestao_rnc` e o `.exe` gerado pelo PyInstaller."""

import sys

from gestao_rnc.interface.app import main

if __name__ == "__main__":
    sys.exit(main())
