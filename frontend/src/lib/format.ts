export const inr = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  maximumFractionDigits: 2,
});

export const inrWhole = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  maximumFractionDigits: 0,
});

export const compactInr = new Intl.NumberFormat("en-IN", {
  maximumFractionDigits: 1,
});

export function formatSignedNumber(n: number, suffix = ""): string {
  if (n === 0) return `0${suffix}`;
  const sign = n > 0 ? "+" : "";
  return `${sign}${n.toLocaleString("en-IN")}${suffix}`;
}

export function formatSignedInr(n: number): string {
  if (n === 0) return "₹0";
  const sign = n > 0 ? "+" : "-";
  return `${sign}₹${Math.abs(n).toLocaleString("en-IN", {
    maximumFractionDigits: 2,
  })}`;
}

const CURRENCY_COLUMNS = [
  "pnl",
  "price",
  "stop",
  "target",
  "fees",
  "capital",
];

export function formatTradeCell(col: string, val: unknown): string {
  if (val == null || val === "") return "—";
  if (typeof val === "number") {
    if (CURRENCY_COLUMNS.some((key) => col.includes(key))) {
      return `₹${val.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
    }
    return val.toLocaleString("en-IN");
  }
  return String(val);
}

export function deltaTone(n: number): "pos" | "neg" | "neutral" {
  if (n > 0) return "pos";
  if (n < 0) return "neg";
  return "neutral";
}
