#!/usr/bin/env python
"""Ajusta los anchos relativos de las tablas Markdown (pipe tables) según el contenido de
cada columna, reescribiendo la fila separadora (|---|---|) con un número de guiones
proporcional. pandoc usa esas proporciones al convertir a PDF, evitando columnas
estrechas con texto desbordado.  Uso: fit_tables.py entrada.md salida.md"""
import re
import sys

MIN_W, MAX_W = 4, 48
AVAILABLE = 88   # caracteres que caben a lo ancho de la página con letra de 11 pt


def cells(line: str) -> list[str]:
    inner = line.strip()
    inner = inner[1:] if inner.startswith("|") else inner
    inner = inner[:-1] if inner.endswith("|") and not inner.endswith("\\|") else inner
    return [c.strip() for c in re.split(r"(?<!\\)\|", inner)]   # respeta los \| escapados dentro de una celda


SHY = "\u00ad"   # guion suave: permite a LaTeX partir identificadores largos dentro de las celdas


def soften(line: str) -> str:
    """Inserta guiones suaves en tokens largos (CamelCase, snake_case, con puntos) de una fila de tabla."""
    def fix(tok: str) -> str:
        if len(tok) < 12 or "](" in tok or tok.startswith("http"):
            return tok
        tok = re.sub(r"([a-z0-9])([A-Z])", "\\1" + SHY + "\\2", tok)     # CamelCase
        tok = re.sub(r"([_.])(?=\w)", "\\1" + SHY, tok)                 # snake_case y esquema.tabla
        return tok
    return " ".join(fix(t) for t in line.split(" "))


def fit(lines: list[str]) -> list[str]:
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        is_sep = i + 1 < len(lines) and line.lstrip().startswith("|") and re.fullmatch(r"\s*\|?[\s:\-|]+\|?\s*", lines[i + 1] or "") and "-" in lines[i + 1]
        if is_sep:
            header, sep = line, lines[i + 1]
            body = []
            j = i + 2
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                body.append(lines[j]); j += 1
            ncol = len(cells(sep))
            rows = [cells(header)] + [cells(b) for b in body]
            # 1) ancho deseado por columna (en caracteres) y 2) mínimo: la palabra o cifra más larga, que no se puede partir
            desired, minimum = [], []
            for c in range(ncol):
                vals = [r[c] for r in rows if c < len(r)]
                lens = sorted(len(re.sub(r"`", "", v)) for v in vals)
                longest = lens[-1] if lens else 0
                p80 = lens[int(0.8 * (len(lens) - 1))] if lens else 0
                token = 0
                for v in vals:
                    for t in re.split(r"\s+", v):
                        token = max(token, int(len(t.strip("`*")) * (1.25 if "`" in t else 1.0)))
                minimum.append(max(MIN_W, token + 2))
                desired.append(max(minimum[-1], min(MAX_W, max(p80, longest // 2))))
            # 3) si no cabe en el ancho de la página, se encogen solo las columnas de texto largo, sin bajar del mínimo
            excess = sum(desired) - AVAILABLE
            if excess > 0:
                slack = [d - m for d, m in zip(desired, minimum)]
                total_slack = sum(slack)
                if total_slack > 0:
                    cut = min(1.0, excess / total_slack)
                    desired = [round(d - sl * cut) for d, sl in zip(desired, slack)]
            widths = desired
            aligns = cells(sep)
            new_cells = []
            for a, w in zip(aligns, widths):
                left, right = a.startswith(":"), a.endswith(":")
                dashes = "-" * max(3, w - left - right)
                new_cells.append((":" if left else "") + dashes + (":" if right else ""))
            out.append(soften(header))
            out.append("|" + "|".join(new_cells) + "|")
            out.extend(soften(b) for b in body)
            i = j
        else:
            out.append(line); i += 1
    return out


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    text = open(src, encoding="utf-8").read().split("\n")
    open(dst, "w", encoding="utf-8").write("\n".join(fit(text)))
