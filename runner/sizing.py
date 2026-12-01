"""Position sizing: lots = floor_to_step(500 / (stop_distance x value per 1.0 price move per lot, in GBP))."""
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP
import contest_config as k


def value_per_price_gbp(units_per_lot, quote_ccy, gbpusd_mid):
    """GBP value of a 1.0 move in price for one lot. units_per_lot = lotSize / 100 from the symbol table."""
    if quote_ccy == "GBP":
        return Decimal(str(units_per_lot))
    if quote_ccy == "USD":
        return Decimal(str(units_per_lot)) / Decimal(str(gbpusd_mid))   # USD -> GBP
    raise ValueError("unsupported quote currency %s" % quote_ccy)


def lots_for_risk(stop_distance, vpp_gbp, risk_gbp=k.RISK_GBP, step=Decimal("0.01"), min_lot=Decimal("0.01")):
    """Never rounds up. Returns Decimal lots, or None if below the minimum (caller logs SKIPPED_MINLOT)."""
    if stop_distance <= 0 or vpp_gbp <= 0:
        raise ValueError("stop distance and value per price must be positive")
    raw = Decimal(str(risk_gbp)) / (Decimal(str(stop_distance)) * Decimal(vpp_gbp))
    lots = (raw / step).to_integral_value(rounding=ROUND_DOWN) * step
    return lots if lots >= min_lot else None


def volume_for(lots, lot_size, min_volume, step_volume):
    """Open API volume (1/100 of a unit): lots x lotSize, floored to the symbol's step, at least min_volume."""
    v = int((Decimal(lots) * Decimal(lot_size)).to_integral_value(rounding=ROUND_DOWN))
    v -= v % step_volume
    return v if v >= min_volume else None


def relative(distance_price):
    """Stop or target distance in the Open API's 1/100000 of a price unit."""
    return int(round(Decimal(str(distance_price)) * 100000))


def round_distance(distance, digits):
    """Round a stop/target distance to the symbol's price precision (a relative stop finer than the instrument's digits can be rejected).
    Never returns less than one price tick."""
    q = Decimal(1).scaleb(-int(digits))
    d = Decimal(str(distance)).quantize(q, rounding=ROUND_HALF_UP)
    return d if d >= q else q
