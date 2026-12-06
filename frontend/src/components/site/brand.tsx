import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { cn } from "@/lib/utils";

/** An open book made of two soft gradient pages, the Carrel mark. */
export function Logo({ light = false, className }: { light?: boolean; className?: string }) {
  return (
    <Link href="/" className={cn("group flex items-center gap-2.5", className)} aria-label="Carrel home">
      <span className="relative block h-7 w-8" aria-hidden>
        <span className="bg-sphere absolute left-0 top-1 h-[22px] w-[15px] -skew-y-12 rounded-l-[8px] rounded-r-[3px] shadow-[0_4px_10px_-3px_rgba(69,55,184,.6)] transition-transform duration-300 group-hover:-translate-y-0.5" />
        <span className="bg-sphere-aqua absolute right-0 top-1 h-[22px] w-[15px] skew-y-12 rounded-l-[3px] rounded-r-[8px] transition-transform duration-300 group-hover:-translate-y-0.5" />
      </span>
      <span className={cn("text-[17px] font-semibold tracking-[.18em]", light ? "text-white" : "text-ink-900")}>CARREL</span>
    </Link>
  );
}

type PillProps = { children: React.ReactNode; variant?: "primary" | "brand" | "secondary" | "ghost-light"; href?: string; className?: string; arrow?: boolean } &
  Omit<React.ButtonHTMLAttributes<HTMLButtonElement>, "className">;

export function Pill({ children, variant = "primary", href, className, arrow = true, ...rest }: PillProps) {
  const cls = cn("btn-pill", `btn-${variant}`, !arrow && "pr-5", "disabled:opacity-60 disabled:pointer-events-none", className);
  const inner = (
    <>
      <span>{children}</span>
      {arrow && (variant === "primary" || variant === "brand") && (
        <span className="disc"><ArrowRight className="size-4" strokeWidth={2.2} /></span>
      )}
    </>
  );
  if (href) return <Link href={href} className={cls}>{inner}</Link>;
  return <button className={cls} {...rest}>{inner}</button>;
}

const NAV = [
  { href: "/ask", label: "Ask" },
  { href: "/desk", label: "Librarian desk" },
  { href: "/quality", label: "Quality" },
  { href: "/#how", label: "How it works" },
  { href: "/about", label: "About" },
];

export function Nav({ tone = "dark" }: { tone?: "dark" | "light" }) {
  const dark = tone === "dark";
  return (
    <header className="sticky top-3 z-40 mx-auto w-full max-w-[1320px] px-4 sm:px-6">
      <nav className={cn("flex h-14 items-center justify-between rounded-full pl-5 pr-2", dark ? "glass" : "glass-light shadow-[0_10px_30px_-20px_rgba(37,71,214,.35)]")}>
        <Logo light={dark} />
        <ul className="hidden items-center gap-7 md:flex">
          {NAV.map((n) => (
            <li key={n.href}>
              <Link href={n.href} className={cn("text-[14px] font-medium transition-opacity hover:opacity-100", dark ? "text-white/85" : "text-ink-600 opacity-90")}>
                {n.label}
              </Link>
            </li>
          ))}
        </ul>
        <Pill href="/ask" variant="primary" className="h-10 text-[13px]">Ask a question</Pill>
      </nav>
    </header>
  );
}

export function Footer() {
  return (
    <footer className="mx-auto mt-24 max-w-[1320px] px-6 pb-10">
      <div className="flex flex-wrap items-center justify-between gap-4 border-t border-border pt-6 text-[13px] text-ink-400">
        <Logo />
        <p>Answers come only from each library&apos;s own public pages, with links. Built by CreateAxis Solutions.</p>
        <div className="flex gap-4">
          <Link href="/about" className="hover:text-ink-900">Sources &amp; privacy</Link>
          <a href="https://github.com/createaxis/carrel" className="hover:text-ink-900">GitHub</a>
        </div>
      </div>
    </footer>
  );
}

export function usd(n: number | undefined, digits = 3) {
  return `$${(n ?? 0).toFixed(digits)}`;
}
export function compact(n: number | undefined) {
  const v = n ?? 0;
  return v >= 1000 ? `${(v / 1000).toFixed(1)}k` : String(v);
}
