"""Configuração comum dos testes: janela sem aparecer na tela (modo offscreen)."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
