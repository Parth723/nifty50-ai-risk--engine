"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const NAV_ITEMS = [
  { href: "/", label: "Dashboard" },
  { href: "/learn", label: "Learn" },
];

export function TopNav() {
  const pathname = usePathname();

  return (
    <div className="flex items-center gap-4">
      <Link href="/" className="flex items-center gap-2.5 group">
        <span className="h-8 w-8 rounded-lg bg-indigo-600/90 border border-indigo-400/40 flex items-center justify-center font-mono font-bold text-sm text-white group-hover:bg-indigo-500 transition">
          X
        </span>
        <div className="leading-tight">
          <span className="text-base font-semibold tracking-tight text-slate-100 block">
            Project X
          </span>
          <span className="text-[11px] text-slate-400 block">
            Nifty 50 AI Risk Engine
          </span>
        </div>
      </Link>

      <nav
        aria-label="Primary navigation"
        className="flex items-center gap-1 rounded-lg border border-slate-800 bg-slate-900/80 p-1 ml-2"
      >
        {NAV_ITEMS.map(({ href, label }) => {
          const active = pathname === href;
          return (
            <Link
              key={href}
              href={href}
              className={`px-3 py-1 rounded-md text-xs font-medium transition ${
                active
                  ? "bg-slate-700 text-white shadow-sm"
                  : "text-slate-400 hover:text-slate-100"
              }`}
            >
              {label}
            </Link>
          );
        })}
      </nav>
    </div>
  );
}
