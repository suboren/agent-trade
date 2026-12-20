"""Reference paper-only accounting core for review; not connected to legacy UI.
No broker, no network, no recommendations. All fee rates are provided by caller."""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
import datetime as dt
import re

D=Decimal
CENT=D("0.01")
ZERO=D("0")
def money(v):return v.quantize(CENT,rounding=ROUND_HALF_UP)
def positive(v,name,allow_zero=False):
    if not isinstance(v,D) or not v.is_finite() or v<0 or (not allow_zero and v==0):
        raise ValueError("invalid "+name)
    return v
def aware(t):
    if not isinstance(t,dt.datetime) or t.tzinfo is None or t.utcoffset() is None:raise ValueError("timezone required")
    return t
@dataclass(frozen=True)
class Quote:
    instrument:str
    price:Decimal
    currency:str
    session_date:dt.date
    available_at:dt.datetime
    source:str
    snapshot_id:str
@dataclass(frozen=True)
class FX:
    twd_per_unit:Decimal
    currency:str
    session_date:dt.date
    available_at:dt.datetime
    source:str
@dataclass(frozen=True)
class FeeRule:
    fee_rate:Decimal
    tax_sell_rate:Decimal
    min_fee_twd:Decimal
    version:str
@dataclass(frozen=True)
class Event:
    event_id:str
    timestamp:dt.datetime
    instrument:str
    side:str
    quantity:Decimal
    gross_twd:Decimal
    fee_twd:Decimal
    tax_twd:Decimal
    quote_session:dt.date
    quote_available_at:dt.datetime
    snapshot_id:str
    source:str
    rule_version:str
    fx_session:dt.date|None=None
    fx_available_at:dt.datetime|None=None
    fx_source:str|None=None
@dataclass(frozen=True)
class Position:
    quantity:Decimal=ZERO
    cost:Decimal=ZERO
@dataclass
class Book:
    cash:Decimal
    realized:Decimal
    positions:dict

def asof_quote(quotes,decision_time):
    """Only information available at the decision, not first FUTURE sample."""
    aware(decision_time)
    eligible=[q for q in quotes if aware(q.available_at)<=decision_time]
    return max(eligible,key=lambda q:(q.session_date,q.available_at)) if eligible else None

def create_event(event_id,side,quantity,quote,decision_time,expected_quote_session,rules,*,fx=None,expected_fx_session=None):
    aware(decision_time);aware(quote.available_at)
    if not re.fullmatch(r"[A-Za-z0-9_-]{8,100}",event_id):raise ValueError("invalid id")
    if side not in ("BUY","SELL"):raise ValueError("invalid side")
    if not quote.instrument or not quote.source or not quote.snapshot_id:raise ValueError("missing quote provenance")
    positive(quantity,"quantity");positive(quote.price,"price")
    if quote.available_at>decision_time or quote.session_date!=expected_quote_session:
        raise ValueError("quote unavailable or stale for expected session")
    rate=D(1)
    if quote.currency!="TWD":
        if not fx or fx.currency!=quote.currency or not fx.source or fx.session_date!=expected_fx_session or aware(fx.available_at)>decision_time:
            raise ValueError("FX unavailable/stale; no inferred rate")
        rate=positive(fx.twd_per_unit,"FX")
    elif fx is not None:raise ValueError("unexpected FX")
    positive(rules.fee_rate,"fee rate",True);positive(rules.tax_sell_rate,"tax rate",True);positive(rules.min_fee_twd,"minimum fee",True)
    if rules.fee_rate>1 or rules.tax_sell_rate>1 or not rules.version:raise ValueError("invalid fee rule")
    gross=money(quantity*quote.price*rate)
    if gross<=0:raise ValueError("gross below currency precision")
    fee=money(max(rules.min_fee_twd,gross*rules.fee_rate))
    tax=money(gross*rules.tax_sell_rate) if side=="SELL" else ZERO
    if side=="SELL" and fee+tax>gross:raise ValueError("cost exceeds gross")
    return Event(event_id,decision_time,quote.instrument,side,quantity,gross,fee,tax,quote.session_date,quote.available_at,quote.snapshot_id,quote.source,rules.version,fx.session_date if fx else None,fx.available_at if fx else None,fx.source if fx else None)

def replay(initial_cash,events):
    cash=positive(initial_cash,"cash",True);realized=ZERO;positions={};seen={};last=None
    for ev in events:
        if ev.event_id in seen:
            if seen[ev.event_id]!=ev:raise ValueError("conflicting duplicate id")
            continue
        aware(ev.timestamp)
        if last and ev.timestamp<last:raise ValueError("events out of time order")
        if aware(ev.quote_available_at)>ev.timestamp or ev.fx_available_at and aware(ev.fx_available_at)>ev.timestamp:raise ValueError("look-ahead event")
        seen[ev.event_id]=ev;last=ev.timestamp
        positive(ev.quantity,"quantity");positive(ev.gross_twd,"gross");positive(ev.fee_twd,"fee",True);positive(ev.tax_twd,"tax",True)
        p=positions.get(ev.instrument,Position())
        if ev.side=="BUY":
            debit=ev.gross_twd+ev.fee_twd+ev.tax_twd
            if debit>cash:raise ValueError("insufficient cash")
            cash-=debit;positions[ev.instrument]=Position(p.quantity+ev.quantity,p.cost+debit)
        elif ev.side=="SELL":
            if ev.quantity>p.quantity:raise ValueError("insufficient holdings")
            credit=ev.gross_twd-ev.fee_twd-ev.tax_twd
            if credit<0:raise ValueError("negative proceeds")
            basis=p.cost if ev.quantity==p.quantity else money(p.cost*ev.quantity/p.quantity)
            cash+=credit;realized+=credit-basis
            positions[ev.instrument]=Position(p.quantity-ev.quantity,p.cost-basis)
        else:raise ValueError("invalid side")
    return Book(cash,realized,positions)
