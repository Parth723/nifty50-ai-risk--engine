import math
from dataclasses import dataclass


@dataclass
class FillResult:
    filled_price: float
    quantity: int
    total_cost: float
    fees: float


class SandboxBroker:
    """
    Simulates realistic NSE CNC cash-delivery order execution, slippage,
    and Indian statutory taxes (STT, Stamp Duty, Exchange/SEBI fees, GST).
    """

    def __init__(self, initial_capital: float = 500_000.0, slippage_pct: float = 0.0005):
        self.cash = initial_capital
        self.slippage_pct = slippage_pct

    def calculate_position_size(
        self, capital: float, entry_price: float, stop_loss: float, risk_pct: float = 0.01
    ) -> int:
        """Sizes position so a stop-loss hit loses at most `risk_pct` (default 1%) of capital."""
        risk_per_share = entry_price - stop_loss
        if risk_per_share <= 0:
            return 0
        max_rupee_risk = capital * risk_pct
        qty_by_risk = math.floor(max_rupee_risk / risk_per_share)
        qty_by_cash = math.floor((self.cash * 0.995) / entry_price)  # Leave 0.5% buffer for buy taxes
        return max(0, min(qty_by_risk, qty_by_cash))

    def compute_delivery_charges(self, buy_value: float, sell_value: float = 0.0) -> float:
        """Calculates Indian CNC equity delivery statutory charges (Zerodha ₹0 brokerage model)."""
        stt_buy = round(buy_value * 0.001)       # 0.1% STT on buy (rounded to nearest rupee)
        stt_sell = round(sell_value * 0.001)     # 0.1% STT on sell
        stamp_duty = round(buy_value * 0.00015)  # 0.015% stamp duty on buy only
        turnover = buy_value + sell_value
        exchange_and_sebi = turnover * 0.0000307
        gst = exchange_and_sebi * 0.18
        return round(stt_buy + stt_sell + stamp_duty + exchange_and_sebi + gst, 2)

    def execute_buy(self, limit_price: float, quantity: int) -> FillResult:
        filled_price = round(limit_price * (1 + self.slippage_pct), 2)
        buy_value = filled_price * quantity
        buy_fees = self.compute_delivery_charges(buy_value=buy_value, sell_value=0.0)
        total_outflow = buy_value + buy_fees

        if total_outflow > self.cash:
            raise ValueError(f"Insufficient sandbox cash: needed ₹{total_outflow:,.2f}, have ₹{self.cash:,.2f}")

        self.cash -= total_outflow
        return FillResult(
            filled_price=filled_price,
            quantity=quantity,
            total_cost=round(total_outflow, 2),
            fees=buy_fees,
        )

    def execute_sell(self, entry_price: float, exit_price: float, quantity: int) -> tuple[float, float]:
        """Executes CNC delivery exit and returns (filled_exit_price, net_realized_pnl)."""
        filled_exit = round(exit_price * (1 - self.slippage_pct), 2)
        buy_value = entry_price * quantity
        sell_value = filled_exit * quantity
        round_trip_fees = self.compute_delivery_charges(buy_value=buy_value, sell_value=sell_value)
        buy_fees_already_paid = self.compute_delivery_charges(buy_value=buy_value, sell_value=0.0)
        sell_side_fees = round(round_trip_fees - buy_fees_already_paid, 2)

        self.cash += (sell_value - sell_side_fees)
        net_pnl = round((sell_value - buy_value) - round_trip_fees, 2)
        return filled_exit, net_pnl