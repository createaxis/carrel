import { BarChart3, BookOpenCheck, HandHelping, Lock, Microscope, PenLine, Search, ShieldCheck, ShieldHalf, Users } from "lucide-react";
import Link from "next/link";
import { Footer, Nav, Pill } from "@/components/site/brand";

const STEPS = [
  { icon: ShieldHalf, title: "Protect", text: "Names, card numbers and emails are removed. Trick questions are stopped." },
  { icon: Search, title: "Find", text: "Search the library's own pages for the passages that answer it." },
  { icon: PenLine, title: "Write", text: "Claude writes a short answer and cites every fact." },
  { icon: ShieldCheck, title: "Check", text: "GPT-5.5, from another company, checks each sentence against the source." },
  { icon: HandHelping, title: "Answer or hand off", text: "Show the answer, or say \"I don't know\" and offer a librarian." },
];

const SAME = [
  { lib: "Essex (UK)", answer: "Choose a 3-hour, 6-hour or 24-hour loan." },
  { lib: "American U. (US)", answer: "Technology loans are generally for one week." },
  { lib: "Illinois Tech (US)", answer: "4 hours at a time, renewable once." },
  { lib: "Demo Library", answer: "2 days, and you can take it home." },
];

export default function Home() {
  return (
    <div className="min-h-dvh">
      {/* hero */}
      <section className="bg-open-sky relative overflow-hidden pb-24 pt-3 text-white">
        <Nav tone="dark" />
        <div className="mx-auto grid max-w-[1240px] items-center gap-12 px-6 pt-16 lg:grid-cols-[1.05fr_1fr] lg:pt-20">
          <div className="animate-blur-rise">
            <span className="glass inline-flex h-8 items-center gap-2 rounded-full px-3.5 text-[11px] font-semibold tracking-[.16em] text-white/90">
              <span className="size-1.5 rounded-full bg-aqua" /> AI ANSWERS LIBRARIES CAN TRUST
            </span>
            <h1 className="mt-6 text-[clamp(40px,5.6vw,76px)] font-extralight leading-[1.02] tracking-[-.035em]">
              Ask the library.<br /><span className="font-accent">Get the page.</span>
            </h1>
            <p className="mt-5 max-w-[540px] text-[17px] leading-relaxed text-white/85">
              Carrel answers questions only from a library&apos;s own help pages, shows the source for every fact, and passes the
              question to a librarian when it isn&apos;t sure.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Pill href="/ask" variant="brand">Try it now</Pill>
              <Pill href="#how" variant="ghost-light" arrow={false}>How it works</Pill>
            </div>
          </div>

          {/* example answer (real data from the demo) */}
          <div className="animate-float rounded-[22px] bg-white p-6 text-ink-900 shadow-[0_40px_80px_-40px_rgba(11,19,64,.7)]">
            <div className="text-[11px] font-semibold tracking-[.14em] text-ink-400 uppercase">Illinois Tech Libraries</div>
            <div className="mt-2 inline-block rounded-xl bg-[#f3f4fa] px-3.5 py-2 text-[15px]">Can I bring my dog into the library?</div>
            <p className="mt-4 text-[15.5px] leading-[1.7]">
              No animals are allowed inside Galvin Library <Cite n={1} />. The exception is guide or service dogs under the
              Americans with Disabilities Act <Cite n={1} />.
            </p>
            <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-border pt-3 text-[12.5px] text-ink-600">
              <span className="inline-flex items-center gap-1.5"><ShieldCheck className="size-4 text-mint" /> Checked by <b>gpt-5.5</b> · 2 of 2 confirmed</span>
              <span className="chip chip-mint">High confidence</span>
            </div>
            <div className="mt-3 rounded-xl border border-border p-3 text-[12.5px]">
              <b className="text-iris-700">[1]</b> I&apos;m not affiliated with Illinois Tech. Can I visit Galvin Library? <span className="text-ink-400">· the visitor page</span>
            </div>
            <p className="mt-3 text-[12px] text-ink-400">The answer was hidden in the visitor policy page, not an FAQ about pets.</p>
          </div>
        </div>
      </section>

      {/* how it works */}
      <section id="how" className="mx-auto max-w-[1240px] scroll-mt-24 px-6 pt-24">
        <div className="eyebrow">How it works</div>
        <h2 className="mt-2 text-[clamp(30px,3.6vw,46px)] font-light tracking-[-.03em]">Five simple steps, <span className="font-accent">every</span> time.</h2>
        <div className="mt-10 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {STEPS.map((s, i) => (
            <div key={s.title} className="surface p-5">
              <div className="flex items-center justify-between"><s.icon className="size-5 text-iris-500" /><span className="text-[12px] font-semibold text-ink-400">{i + 1}</span></div>
              <div className="mt-3 text-[16px] font-semibold">{s.title}</div>
              <p className="mt-1.5 text-[13.5px] leading-relaxed text-ink-600">{s.text}</p>
            </div>
          ))}
        </div>
      </section>

      {/* same question */}
      <section className="mx-auto max-w-[1240px] px-6 pt-24">
        <div className="grid items-center gap-10 lg:grid-cols-[1fr_1.2fr]">
          <div>
            <div className="eyebrow">Same question, different library</div>
            <h2 className="mt-2 text-[clamp(30px,3.6vw,44px)] font-light tracking-[-.03em]">&ldquo;How long can I borrow a laptop?&rdquo;</h2>
            <p className="mt-3 text-[15.5px] leading-relaxed text-ink-600">Every library has its own rules. Carrel answers from each library&apos;s own pages, so four libraries get four different, correctly sourced answers, never mixed up.</p>
            <Link href="/ask?lib=essex" className="mt-5 inline-block text-[14px] font-medium text-iris-600 hover:underline">Try it yourself →</Link>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            {SAME.map((s) => (
              <div key={s.lib} className="surface p-5">
                <div className="text-[12px] font-semibold tracking-[.12em] text-ink-400 uppercase">{s.lib}</div>
                <p className="mt-2 text-[15px]">{s.answer} <Cite n={1} /></p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* screens */}
      <section className="mx-auto max-w-[1240px] px-6 pt-24">
        <div className="eyebrow">Built for the whole library</div>
        <h2 className="mt-2 text-[clamp(30px,3.6vw,46px)] font-light tracking-[-.03em]">One assistant, <span className="font-accent">four</span> views.</h2>
        <div className="mt-10 grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          {[
            { href: "/ask", icon: BookOpenCheck, title: "Ask", who: "Students & public", text: "Ask anything and get a sourced answer, or an honest \"I don't know\"." },
            { href: "/desk", icon: Users, title: "Librarian desk", who: "Library staff", text: "AI-drafted replies with sources. Approve, edit or discard. Nothing is sent without you." },
            { href: "/quality", icon: BarChart3, title: "Quality", who: "Managers", text: "Accuracy on a fixed test set, privacy and safety checks, and cost per answer." },
            { href: "/ask?lib=iit&q=How%20long%20can%20I%20borrow%20a%20laptop%3F", icon: Microscope, title: "Under the hood", who: "Engineers", text: "Every step of an answer, every AI call and its cost, and exactly what the AI saw." },
          ].map((c) => (
            <Link key={c.title} href={c.href} className="surface group p-6 transition-transform hover:-translate-y-1">
              <c.icon className="size-6 text-iris-500" />
              <div className="mt-4 text-[18px] font-semibold">{c.title}</div>
              <div className="text-[12px] font-semibold tracking-[.1em] text-ink-400 uppercase">{c.who}</div>
              <p className="mt-2 text-[14px] leading-relaxed text-ink-600">{c.text}</p>
            </Link>
          ))}
        </div>
      </section>

      {/* trust */}
      <section className="mx-auto max-w-[1240px] px-6 pt-24">
        <div className="rounded-[26px] bg-[linear-gradient(135deg,#0b1340,#1c2fa8_60%,#5a3fe0)] p-10 text-white">
          <h2 className="text-[clamp(26px,3vw,38px)] font-light tracking-tight">Why libraries can trust it</h2>
          <div className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {[
              [BookOpenCheck, "Sources on every answer", "Every fact links to the exact page."],
              [HandHelping, "Honest \"I don't know\"", "No guessing: the question goes to a person."],
              [ShieldCheck, "Two AIs, two companies", "One writes, the other checks every sentence."],
              [Lock, "Privacy first", "Personal details are removed before any AI sees them."],
            ].map(([Icon, t, d]) => {
              const I = Icon as typeof Lock;
              return (
                <div key={t as string}>
                  <I className="size-6 text-aqua" />
                  <div className="mt-3 text-[16px] font-semibold">{t as string}</div>
                  <p className="mt-1 text-[14px] text-white/75">{d as string}</p>
                </div>
              );
            })}
          </div>
          <div className="mt-10"><Pill href="/ask" variant="brand">Ask your first question</Pill></div>
        </div>
      </section>
      <Footer />
    </div>
  );
}

function Cite({ n }: { n: number }) {
  return <span className="mx-0.5 inline-grid h-[19px] min-w-[19px] place-items-center rounded-md bg-iris-100 px-1 align-[2px] text-[11px] font-bold text-iris-700">{n}</span>;
}
