"""Tiny PDF writer (standard library only) for EcoTrace certificates and recycler manifests.

Supports A4 pages, Helvetica / Helvetica-Bold text (WinAnsi, so Latin-1 characters only), filled/stroked
rectangles, lines and simple word wrapping. Enough for a clean one-page document; not a general PDF library.
"""
from __future__ import annotations

import zlib

A4 = (595.28, 841.89)

# Helvetica advance widths (per 1000 em) for ASCII 32..126, from the Adobe Core 14 AFM files.
_HELV = [278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278, 556, 556, 556, 556, 556, 556, 556,
         556, 556, 556, 278, 278, 584, 584, 584, 556, 1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833,
         722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556, 333, 556, 556, 500, 556,
         556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334,
         260, 334, 584]
_HELV_B = [278, 333, 474, 556, 556, 889, 722, 238, 333, 333, 389, 584, 278, 333, 278, 278, 556, 556, 556, 556, 556, 556, 556,
           556, 556, 556, 333, 333, 584, 584, 584, 611, 975, 722, 722, 722, 722, 667, 611, 778, 722, 278, 556, 722, 611, 833,
           722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 333, 278, 333, 584, 556, 333, 556, 611, 556, 611,
           556, 333, 611, 611, 278, 278, 556, 278, 889, 611, 611, 611, 611, 389, 556, 333, 611, 556, 778, 556, 556, 500, 389,
           280, 389, 584]


def text_width(s: str, size: float, bold: bool = False) -> float:
    table = _HELV_B if bold else _HELV
    return sum(table[ord(c) - 32] if 32 <= ord(c) <= 126 else 556 for c in s) * size / 1000


def _rgb(hexcolor: str) -> str:
    h = hexcolor.lstrip("#")
    return " ".join(f"{int(h[i:i + 2], 16) / 255:.3f}" for i in (0, 2, 4))


def _esc(s: str) -> bytes:
    b = s.encode("cp1252", "replace")
    return b.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


class PDF:
    """Coordinates are in points from the TOP-left corner (converted to PDF's bottom-left internally)."""

    def __init__(self, title: str = "", author: str = "EcoTrace"):
        self.pages: list[list[bytes]] = []
        self.title, self.author = title, author
        self.w, self.h = A4
        self.page()

    def page(self) -> None:
        self.pages.append([])

    def _op(self, s) -> None:
        self.pages[-1].append(s if isinstance(s, bytes) else s.encode("latin-1"))

    def rect(self, x, y, w, h, fill: str | None = None, stroke: str | None = None, lw: float = 1) -> None:
        ops = []
        if fill:
            ops.append(f"{_rgb(fill)} rg")
        if stroke:
            ops.append(f"{_rgb(stroke)} RG {lw:.2f} w")
        paint = "B" if fill and stroke else ("f" if fill else "S")
        ops.append(f"{x:.2f} {self.h - y - h:.2f} {w:.2f} {h:.2f} re {paint}")
        self._op("q " + " ".join(ops) + " Q\n")

    def line(self, x1, y1, x2, y2, color: str = "#1E1B3A", lw: float = 1, dash: bool = False) -> None:
        d = "[3 3] 0 d " if dash else ""
        self._op(f"q {_rgb(color)} RG {lw:.2f} w {d}{x1:.2f} {self.h - y1:.2f} m {x2:.2f} {self.h - y2:.2f} l S Q\n")

    def text(self, x, y, s: str, size: float = 10, bold: bool = False, color: str = "#1E1B3A", align: str = "left") -> None:
        """y is the baseline, measured from the top."""
        if align != "left":
            tw = text_width(s, size, bold)
            x = x - tw if align == "right" else x - tw / 2
        font = "F2" if bold else "F1"
        self._op(b"BT /" + font.encode() + f" {size:.2f} Tf {_rgb(color)} rg {x:.2f} {self.h - y:.2f} Td (".encode() + _esc(s) + b") Tj ET\n")

    def wrap(self, x, y, s: str, width: float, size: float = 10, bold: bool = False, color: str = "#1E1B3A", leading: float = 1.35) -> float:
        """Draw word-wrapped text; returns the y of the next line."""
        line = ""
        for word in s.split():
            trial = (line + " " + word).strip()
            if text_width(trial, size, bold) > width and line:
                self.text(x, y, line, size, bold, color)
                y += size * leading
                line = word
            else:
                line = trial
        if line:
            self.text(x, y, line, size, bold, color)
            y += size * leading
        return y

    def render(self) -> bytes:
        objs: list[bytes] = []

        def add(b: bytes) -> int:
            objs.append(b)
            return len(objs)

        f1 = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
        f2 = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
        pages_id = len(objs) + 1 + 2 * len(self.pages)   # reserved: after all page + content objects
        kids = []
        for ops in self.pages:
            raw = zlib.compress(b"".join(ops))
            cid = add(b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(raw) + raw + b"\nendstream")
            pid = add(f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 {self.w:.2f} {self.h:.2f}] "
                      f"/Resources << /Font << /F1 {f1} 0 R /F2 {f2} 0 R >> >> /Contents {cid} 0 R >>".encode())
            kids.append(pid)
        assert add(f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in kids)}] /Count {len(kids)} >>".encode()) == pages_id
        info = add(b"<< /Title (" + _esc(self.title) + b") /Author (" + _esc(self.author) + b") /Producer (EcoTrace pdfdoc) >>")
        root = add(f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode())

        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = []
        for i, body in enumerate(objs, 1):
            offsets.append(len(out))
            out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
        xref = len(out)
        out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
        out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
        out += f"trailer\n<< /Size {len(objs) + 1} /Root {root} 0 R /Info {info} 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
        return bytes(out)
