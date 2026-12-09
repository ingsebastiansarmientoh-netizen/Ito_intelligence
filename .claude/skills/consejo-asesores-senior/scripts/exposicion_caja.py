#!/usr/bin/env python3
"""Perfil de caja de un servicio con costos mensuales y cobro diferido.

Calcula, con los montos que entregue el usuario, cuánto dinero propio hay que tener
disponible antes de cobrar (exposición máxima) y cuándo se recupera la caja.

Modelo (explícito y simple, para que el resultado sea reproducible):
- Meses de 30 días. El mes m (1..N) termina el día 30*m.
- El costo del mes m se paga el día 30*m (al cierre del mes).
- La factura del mes m se emite el día 30*m y se cobra el día 30*m + dias_pago.
- Opcional: costo inicial pagado el día 0 y anticipo cobrado el día 0.
- No modela IVA, retenciones, garantías, multas ni costo financiero: si existen, deben
  agregarse como montos o revisarse aparte. Todos los montos en la misma moneda y base
  (netos o con IVA, según declare el usuario).

Uso:
  python exposicion_caja.py --costo-mensual 1000 --factura-mensual 1300 \
      --dias-pago 60 --meses 6 [--costo-inicial 0] [--anticipo 0] [--moneda CLP]

Todos los cálculos usan Decimal (nunca float).
"""

from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from decimal import Decimal, InvalidOperation


def _dec(value: str) -> Decimal:
    try:
        d = Decimal(value)
    except InvalidOperation as exc:  # pragma: no cover - argparse reports it
        raise argparse.ArgumentTypeError(f"monto inválido: {value!r}") from exc
    if d < 0:
        raise argparse.ArgumentTypeError("los montos no pueden ser negativos")
    return d


def perfil(
    costo_mensual: Decimal,
    factura_mensual: Decimal,
    dias_pago: int,
    meses: int,
    costo_inicial: Decimal = Decimal(0),
    anticipo: Decimal = Decimal(0),
) -> dict:
    flujos: dict[int, Decimal] = defaultdict(Decimal)
    flujos[0] += anticipo - costo_inicial
    for m in range(1, meses + 1):
        flujos[30 * m] -= costo_mensual
        flujos[30 * m + dias_pago] += factura_mensual

    acumulado = Decimal(0)
    filas = []
    minimo = Decimal(0)
    dia_minimo = 0
    for dia in sorted(flujos):
        acumulado += flujos[dia]
        filas.append((dia, flujos[dia], acumulado))
        if acumulado < minimo:
            minimo, dia_minimo = acumulado, dia

    dia_recuperacion = None
    if minimo < 0:
        for dia, _, acum in filas:
            if dia > dia_minimo and acum >= 0:
                dia_recuperacion = dia
                break

    return {
        "filas": filas,
        "exposicion_maxima": -minimo if minimo < 0 else Decimal(0),
        "dia_exposicion_maxima": dia_minimo,
        "dia_recuperacion": dia_recuperacion,
        "resultado_final": acumulado,
        "total_costos": costo_inicial + costo_mensual * meses,
        "total_ingresos": anticipo + factura_mensual * meses,
    }


def _fmt(d: Decimal) -> str:
    q = d.quantize(Decimal("1")) if d == d.to_integral_value() else d.quantize(Decimal("0.01"))
    s = f"{q:,}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--costo-mensual", type=_dec, required=True)
    p.add_argument("--factura-mensual", type=_dec, required=True)
    p.add_argument("--dias-pago", type=int, required=True)
    p.add_argument("--meses", type=int, required=True)
    p.add_argument("--costo-inicial", type=_dec, default=Decimal(0))
    p.add_argument("--anticipo", type=_dec, default=Decimal(0))
    p.add_argument("--moneda", default="(moneda no indicada)")
    a = p.parse_args(argv)
    if a.meses < 1 or a.dias_pago < 0:
        p.error("meses debe ser >= 1 y dias-pago >= 0")

    r = perfil(a.costo_mensual, a.factura_mensual, a.dias_pago, a.meses, a.costo_inicial, a.anticipo)

    print(f"Entradas ({a.moneda}): costo mensual {_fmt(a.costo_mensual)}, factura mensual "
          f"{_fmt(a.factura_mensual)}, pago a {a.dias_pago} días, {a.meses} meses, "
          f"costo inicial {_fmt(a.costo_inicial)}, anticipo {_fmt(a.anticipo)}")
    print("Supuestos: meses de 30 días; costo y factura al cierre de cada mes; sin IVA, "
          "retenciones, garantías ni costo financiero.\n")
    print(f"{'Día':>5} | {'Flujo':>15} | {'Acumulado':>15}")
    print("-" * 41)
    for dia, flujo, acum in r["filas"]:
        print(f"{dia:>5} | {_fmt(flujo):>15} | {_fmt(acum):>15}")
    print()
    print(f"Exposición máxima de caja: {_fmt(r['exposicion_maxima'])} (día {r['dia_exposicion_maxima']})")
    rec = r["dia_recuperacion"]
    print("Caja acumulada vuelve a >= 0: " + (f"día {rec}" if rec is not None else "no se recupera en el horizonte"))
    print(f"Resultado final (ingresos - costos): {_fmt(r['resultado_final'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
