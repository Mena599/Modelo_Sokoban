"""Codificación de un estado como un solo entero (Fase 1, sección 8.2).

El montacargas y las cajas ordenadas son dígitos en base F:
    código = p·F^n + b₁·F^(n-1) + ... + bₙ
Como cada dígito está entre 0 y F-1 y las cajas van ordenadas, la codificación
es biyectiva para F y n fijos.
"""

from __future__ import annotations

from .modelo import Estado


def codificar(estado: Estado, F: int) -> int:
    codigo = estado.montacargas
    for b in estado.cajas:
        codigo = codigo * F + b
    return codigo


def decodificar(codigo: int, F: int, n: int) -> Estado:
    cajas = [0] * n
    for i in range(n - 1, -1, -1):
        codigo, cajas[i] = divmod(codigo, F)
    return Estado(codigo, tuple(cajas))
