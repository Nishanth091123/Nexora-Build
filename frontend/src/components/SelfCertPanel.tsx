import { useEffect, useState } from "react";
import { BookOpen, Calculator, CheckCircle2, ExternalLink, Search, XCircle } from "lucide-react";
import { Card, Field, toast } from "./ui";
import { api, inr } from "../lib/api";

type Ref = {
  portal_url: string; limits: Record<string, number>; checklist: { key: string; name: string; required: boolean; tip: string }[];
  checklist_tips: string[]; fees: { body: string; rate: number }[]; village_categories: { category: string; rate: number }[]; fee_note: string;
  professional_docs: { name: string; detail: string }[]; setbacks: Record<string, { case: string; value: string }[]>;
  workflow: { step: number; title: string; detail: string }[]; drawing_items: string[]; disclaimer: string;
};
type Res = { rows: { item: string; limit: string; actual: string; ok: boolean }[]; eligible: boolean; verdict: string; note: string;
  fee: { rate_per_sqft: number | null; amount: number | null; note: string } };
type Hit = { id: string; title: string; source: string; text: string; page: number };

const SB: [string, string][] = [["front", "Front setback"], ["side", "Side setback"], ["rear", "Rear setback"], ["splay", "Corner splay at road junction"]];

/** Tamil Nadu self-certification: eligibility + fee calculator, document check list, setback tables, portal steps, TNCDBR rule book search. */
export default function SelfCertPanel() {
  const [ref, setRef] = useState<Ref | null>(null);
  const [f, setF] = useState({ builtup: "", plot: "", floors: "1", height: "", body: "", vcat: "B", stilt: false });
  const [res, setRes] = useState<Res | null>(null);
  const [q, setQ] = useState("");
  const [hits, setHits] = useState<Hit[] | null>(null);
  useEffect(() => { api<Ref>("/api/selfcert/reference").then(setRef).catch((e) => toast(e.message, "err")); }, []);
  if (!ref) return null;
  const n = (s: string) => (s.trim() === "" ? null : Number(s));
  const calc = async () => {
    try {
      setRes(await api<Res>("/api/selfcert/calc", { method: "POST", body: { builtup_sqft: n(f.builtup), plot_sqft: n(f.plot), floors: n(f.floors),
        height_m: n(f.height), stilt: f.stilt, body: f.body, village_category: f.vcat } }));
    } catch (e: any) { toast(e.message, "err"); }
  };
  const ask = async () => {
    if (!q.trim()) return;
    try { const r = await api<{ hits: Hit[] }>(`/api/ai/rulebook?q=${encodeURIComponent(q)}&k=5`); setHits(r.hits); }
    catch (e: any) { toast(e.message, "err"); }
  };
  return (
    <div className="mt-4 grid gap-4 xl:grid-cols-2">
      <Card title="Self-certification – can this house use it? + fee" icon={<Calculator size={20} />}>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Built-up area (sq.ft)"><input className="input" inputMode="decimal" value={f.builtup} onChange={(e) => setF({ ...f, builtup: e.target.value })} /></Field>
          <Field label="Plot area (sq.ft)"><input className="input" inputMode="decimal" value={f.plot} onChange={(e) => setF({ ...f, plot: e.target.value })} /></Field>
          <Field label="Floors (G = 1, G+1 = 2)"><input className="input" inputMode="numeric" value={f.floors} onChange={(e) => setF({ ...f, floors: e.target.value })} /></Field>
          <Field label="Height (m)"><input className="input" inputMode="decimal" value={f.height} onChange={(e) => setF({ ...f, height: e.target.value })} /></Field>
          <Field label="Local body (for the fee)">
            <select className="input" value={f.body} onChange={(e) => setF({ ...f, body: e.target.value })}>
              <option value="">– choose –</option>{ref.fees.map((x) => <option key={x.body} value={x.body}>{x.body} – ₹{x.rate}/sq.ft</option>)}
            </select>
          </Field>
          {f.body.startsWith("Village") && (
            <Field label="Village panchayat category">
              <select className="input" value={f.vcat} onChange={(e) => setF({ ...f, vcat: e.target.value })}>
                {ref.village_categories.map((v) => <option key={v.category} value={v.category.slice(-1)}>{v.category} – ₹{v.rate}/sq.ft</option>)}
              </select>
            </Field>
          )}
        </div>
        <label className="mt-2 flex items-center gap-2 text-sm"><input type="checkbox" checked={f.stilt} onChange={(e) => setF({ ...f, stilt: e.target.checked })} />Stilt + 1 / Stilt + 2 building</label>
        <button className="btn mt-3" onClick={calc}>Check</button>
        {res && (
          <div className="mt-3 space-y-2 text-sm">
            <div className={`rounded-lg p-3 font-semibold ${res.eligible ? "bg-emerald-50 text-emerald-800" : "bg-red-50 text-red-800"}`}>{res.verdict}</div>
            <ul className="divide-y divide-line rounded-lg border border-line">
              {res.rows.map((r) => (
                <li key={r.item} className="flex items-center gap-2 px-3 py-2">
                  {r.ok ? <CheckCircle2 size={16} className="text-emerald-600" /> : <XCircle size={16} className="text-red-600" />}
                  <span className="flex-1">{r.item}</span><span className="text-slate-500">{r.limit}</span><b>{r.actual}</b>
                </li>
              ))}
            </ul>
            {res.fee.amount != null && <p className="rounded-lg bg-slate-50 p-3">Portal fee: ₹{res.fee.rate_per_sqft}/sq.ft × {f.builtup} sq.ft = <b>{inr(res.fee.amount)}</b></p>}
            <p className="text-xs text-slate-500">{res.note} {ref.fee_note}</p>
          </div>
        )}
      </Card>

      <Card title="TNCDBR 2019 rule book – ask a question" icon={<BookOpen size={20} />}>
        <div className="flex gap-2">
          <input className="input flex-1" placeholder="e.g. front setback for 12 m road, staircase in setback, parking for residential" value={q}
            onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => e.key === "Enter" && ask()} />
          <button className="btn" onClick={ask}><Search size={16} />Search</button>
        </div>
        {hits && (hits.length === 0 ? <p className="mt-3 text-sm text-slate-500">Nothing relevant found – try other words.</p> : (
          <ul className="mt-3 max-h-[420px] space-y-3 overflow-y-auto">
            {hits.map((h) => (
              <li key={h.id} className="rounded-lg border border-line p-3 text-sm">
                <div className="font-semibold">{h.title} <span className="font-normal text-slate-500">· page {h.page}</span></div>
                <p className="mt-1 whitespace-pre-line text-slate-700">{h.text}</p>
              </li>
            ))}
          </ul>
        ))}
        <p className="mt-2 text-xs text-slate-500">The AI assistant also answers from this book and shows the rule number and page. Consolidated text – confirm with the Government notification.</p>
      </Card>

      <Card title="Self-certification – documents to upload (12)">
        <ol className="list-decimal space-y-1.5 pl-5 text-sm">
          {ref.checklist.map((c) => <li key={c.key}><b>{c.name}</b>{!c.required && <span className="text-slate-500"> (optional)</span>}<div className="text-xs text-slate-500">{c.tip}</div></li>)}
        </ol>
        <ul className="mt-3 list-disc space-y-1 pl-5 text-xs text-slate-600">{ref.checklist_tips.map((t) => <li key={t}>{t}</li>)}</ul>
        <h4 className="mt-4 text-sm font-semibold">Engineer registration documents</h4>
        <ul className="list-disc pl-5 text-sm">{ref.professional_docs.map((d) => <li key={d.name}>{d.name} – <span className="text-slate-500">{d.detail}</span></li>)}</ul>
      </Card>

      <Card title="Fee per sq.ft of built-up area">
        <table className="w-full text-sm"><tbody>
          {ref.fees.map((x) => <tr key={x.body} className="border-b border-line"><td className="py-1.5">{x.body}</td><td className="py-1.5 text-right font-semibold">₹{x.rate}</td></tr>)}
          {ref.village_categories.map((v) => <tr key={v.category} className="border-b border-line text-slate-600"><td className="py-1.5 pl-4">Village Panchayat – {v.category}</td><td className="py-1.5 text-right">₹{v.rate}</td></tr>)}
        </tbody></table>
        <p className="mt-2 text-xs text-slate-500">{ref.fee_note}</p>
      </Card>

      <Card title="Setbacks (TNCDBR – as in the supplied sheet)">
        {SB.map(([k, label]) => (
          <div key={k} className="mb-3">
            <h4 className="text-sm font-semibold">{label}</h4>
            <table className="w-full text-sm"><tbody>{(ref.setbacks[k] || []).map((r) => <tr key={r.case} className="border-b border-line"><td className="py-1">{r.case}</td><td className="py-1 text-right font-medium">{r.value}</td></tr>)}</tbody></table>
          </div>
        ))}
      </Card>

      <Card title="Portal steps" action={<a className="btn-outline btn-sm" href={ref.portal_url} target="_blank" rel="noreferrer"><ExternalLink size={14} />Open portal</a>}>
        <ol className="space-y-2 text-sm">
          {ref.workflow.map((w) => <li key={w.step}><b>{w.step}. {w.title}</b><div className="text-slate-600">{w.detail}</div></li>)}
        </ol>
        <h4 className="mt-4 text-sm font-semibold">What the approval drawing shows</h4>
        <ul className="list-disc space-y-1 pl-5 text-xs text-slate-600">{ref.drawing_items.map((d) => <li key={d}>{d}</li>)}</ul>
        <p className="mt-3 text-xs text-slate-500">{ref.disclaimer}</p>
      </Card>
    </div>
  );
}
