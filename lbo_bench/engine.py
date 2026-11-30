"""Reference LBO engine.

Implements the modeling conventions stated in the benchmark prompt and in the
Methods section of the paper. All monetary values are in $mm.

Conventions
-----------
* Revenue grows at the same annual rate as EBITDA.
* Interest is calculated on beginning-of-year debt.
* Unlevered taxes are based on positive EBIT.
* Levered taxes are based on positive EBIT less interest.
* Cash available for debt repayment is floored at zero. A year with negative
  cash flow after taxes and interest reports zero and repays nothing.
* Mandatory amortization is a fixed share of initial principal, limited by the
  beginning balance and by the cash available that year. Tranche A is paid
  before Tranche B. It is paid before the cash sweep.
* The cash sweep uses the stated share of cash remaining after mandatory
  amortization and is applied to Tranche A before Tranche B.
* No minimum cash is held. Exit equity is floored at zero.
* There are no interim sponsor distributions, so IRR = MOIC ** (1 / years) - 1,
  and IRR is -100% when exit equity is zero.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass(frozen=True)
class CaseInputs:
    ltm_revenue: float
    ltm_ebitda: float
    growth: float                 # annual EBITDA and revenue growth, decimal
    capex_pct_revenue: float
    da_pct_revenue: float
    nwc_pct_revenue_change: float
    tax_rate: float
    entry_multiple: float
    tranche_a_turns: float
    tranche_a_rate: float
    tranche_a_amort: float        # share of initial principal per year
    tranche_b_turns: float
    tranche_b_rate: float
    tranche_b_amort: float
    cash_sweep: float             # share of cash left after mandatory amortization
    transaction_fees: float       # $mm
    financing_fees: float         # $mm
    exit_multiple: float
    holding_period: int


@dataclass
class CaseOutputs:
    purchase_ev: float
    initial_debt: float
    sponsor_equity: float
    ebitda_by_year: List[float] = field(default_factory=list)
    ufcf_by_year: List[float] = field(default_factory=list)
    cash_available_by_year: List[float] = field(default_factory=list)
    debt_at_exit: float = 0.0
    exit_ev: float = 0.0
    exit_equity: float = 0.0
    irr: float = 0.0              # decimal, e.g. 0.15 for 15%
    moic: float = 0.0

    def as_dict(self) -> Dict[str, object]:
        return {
            "purchase_ev": self.purchase_ev,
            "initial_debt": self.initial_debt,
            "sponsor_equity": self.sponsor_equity,
            "ebitda_by_year": list(self.ebitda_by_year),
            "ufcf_by_year": list(self.ufcf_by_year),
            "cash_available_by_year": list(self.cash_available_by_year),
            "debt_at_exit": self.debt_at_exit,
            "exit_ev": self.exit_ev,
            "exit_equity": self.exit_equity,
            "irr": self.irr,
            "moic": self.moic,
        }


def solve(c: CaseInputs) -> CaseOutputs:
    """Compute the eleven benchmark outputs for one case."""
    purchase_ev = c.ltm_ebitda * c.entry_multiple
    debt_a0 = c.tranche_a_turns * c.ltm_ebitda
    debt_b0 = c.tranche_b_turns * c.ltm_ebitda
    initial_debt = debt_a0 + debt_b0
    sponsor_equity = (
        purchase_ev + c.transaction_fees + c.financing_fees - initial_debt
    )

    out = CaseOutputs(purchase_ev, initial_debt, sponsor_equity)

    revenue, ebitda = c.ltm_revenue, c.ltm_ebitda
    debt_a, debt_b = debt_a0, debt_b0

    for _ in range(c.holding_period):
        prior_revenue = revenue
        revenue = revenue * (1.0 + c.growth)
        ebitda = ebitda * (1.0 + c.growth)

        capex = c.capex_pct_revenue * revenue
        da = c.da_pct_revenue * revenue
        d_nwc = c.nwc_pct_revenue_change * (revenue - prior_revenue)
        ebit = ebitda - da

        interest = debt_a * c.tranche_a_rate + debt_b * c.tranche_b_rate
        unlevered_tax = c.tax_rate * max(ebit, 0.0)
        levered_tax = c.tax_rate * max(ebit - interest, 0.0)

        ufcf = ebitda - capex - d_nwc - unlevered_tax
        cash_available = max(
            ebitda - capex - d_nwc - levered_tax - interest, 0.0
        )

        remaining = cash_available
        amort_a = min(c.tranche_a_amort * debt_a0, debt_a, remaining)
        remaining -= amort_a
        amort_b = min(c.tranche_b_amort * debt_b0, debt_b, remaining)
        remaining -= amort_b
        debt_a -= amort_a
        debt_b -= amort_b

        sweep = c.cash_sweep * remaining
        sweep_a = min(sweep, debt_a)
        debt_a -= sweep_a
        sweep_b = min(sweep - sweep_a, debt_b)
        debt_b -= sweep_b

        out.ebitda_by_year.append(ebitda)
        out.ufcf_by_year.append(ufcf)
        out.cash_available_by_year.append(cash_available)

    out.debt_at_exit = debt_a + debt_b
    out.exit_ev = ebitda * c.exit_multiple
    out.exit_equity = max(out.exit_ev - out.debt_at_exit, 0.0)
    out.moic = out.exit_equity / sponsor_equity if sponsor_equity else 0.0
    if out.exit_equity <= 0.0:
        out.irr = -1.0
    else:
        out.irr = out.moic ** (1.0 / c.holding_period) - 1.0
    return out
