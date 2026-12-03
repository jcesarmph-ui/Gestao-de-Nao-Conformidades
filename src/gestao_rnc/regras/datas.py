"""Data digitada à mão, sem frescura: aceita 3/12/2026, 03/12/26, 03-12-2026, 03.12.2026 e
03122026 (e ignora uma hora que venha junto). Vazio = sem data; texto impossível = ValueError."""

import datetime
import re


def data_do_texto(texto: str | None) -> datetime.date | None:
    texto = (texto or "").strip()
    if not texto:
        return None
    primeiro = texto.split()[0]
    if re.fullmatch(r"\d{8}", primeiro):
        primeiro = f"{primeiro[:2]}/{primeiro[2:4]}/{primeiro[4:]}"
    primeiro = re.sub(r"[-.]", "/", primeiro)
    for formato in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.datetime.strptime(primeiro, formato).date()
        except ValueError:
            continue
    raise ValueError(texto)
