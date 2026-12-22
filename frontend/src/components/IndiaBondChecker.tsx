import React, { useEffect, useMemo, useState } from 'react';
import Plot from 'react-plotly.js';
import { AlertTriangle, CheckCircle2, Info, ExternalLink } from 'lucide-react';
import { checkIndiaBond } from '../services/api';

const RATINGS = ['AAA', 'AA+', 'AA', 'AA-', 'A+', 'A', 'A-', 'BBB+', 'BBB', 'BBB-'];
const FREQS = [
  { v: 'annual', l: 'Yearly' },
  { v: 'semi-annual', l: 'Every 6 months' },
  { v: 'quarterly', l: 'Every 3 months' },
  { v: 'monthly', l: 'Monthly' },
  { v: 'cumulative', l: 'All at maturity (cumulative)' },
];
const SLABS = [0, 5, 10, 15, 20, 25, 30];

type Form = {
  rating: string; coupon_pct: number; frequency: string; maturity_date: string;
  price_per_bond: number; face_value: number; units: number; tax_slab_pct: number;
  secured: boolean; listed: boolean;
};

const PRESETS: { name: string; note: string; form: Form }[] = [
  {
    name: 'AA NBFC, 3 years', note: 'A typical platform listing',
    form: { rating: 'AA', coupon_pct: 9.0, frequency: 'annual', maturity_date: '2029-12-22', price_per_bond: 10000, face_value: 10000, units: 10, tax_slab_pct: 30, secured: true, listed: true },
  },
  {
    name: 'AAA PSU, 5 years', note: 'Lower yield, lower risk',
    form: { rating: 'AAA', coupon_pct: 7.95, frequency: 'annual', maturity_date: '2031-12-22', price_per_bond: 10050, face_value: 10000, units: 20, tax_slab_pct: 20, secured: true, listed: true },
  },
  {
    name: 'A-rated, 12.5% monthly', note: 'Looks attractive. Is it?',
    form: { rating: 'A', coupon_pct: 12.5, frequency: 'monthly', maturity_date: '2028-06-30', price_per_bond: 10150, face_value: 10000, units: 5, tax_slab_pct: 20, secured: false, listed: true },
  },
];

const inr = (n: number, d = 0) => '₹' + n.toLocaleString('en-IN', { minimumFractionDigits: d, maximumFractionDigits: d });
const pct = (n: number, d = 2) => `${n.toFixed(d)}%`;

const Field: React.FC<{ label: string; help?: string; children: React.ReactNode }> = ({ label, help, children }) => (
  <label className="block">
    <span className="block text-[12.5px] font-medium text-graphite-800 mb-1">{label}</span>
    {children}
    {help && <span className="block text-[11px] text-slate-500 mt-1">{help}</span>}
  </label>
);

const inputCls = 'w-full border border-borderDark rounded-sm px-2.5 py-1.5 text-[13.5px] bg-white focus:outline-none focus:ring-2 focus:ring-royal-500/40 focus:border-royal-500';

export const IndiaBondChecker: React.FC = () => {
  const [form, setForm] = useState<Form>(PRESETS[0].form);
  const [res, setRes] = useState<any>(null);
  const [err, setErr] = useState<string>('');
  const [busy, setBusy] = useState(false);

  const run = async (f: Form) => {
    setBusy(true); setErr('');
    try { setRes(await checkIndiaBond(f)); } catch (e: any) { setErr(e.message); }
    finally { setBusy(false); }
  };

  useEffect(() => { run(PRESETS[0].form); }, []);

  const set = <K extends keyof Form>(k: K, v: Form[K]) => setForm(prev => ({ ...prev, [k]: v }));

  const chart = useMemo(() => {
    if (!res) return null;
    const md = res.market_data;
    const g = md.gsec_curve;
    const curve = (k: string) => {
      const obj = md.corporate_yields[k];
      const keys = Object.keys(obj).sort((p, q) => Number(p) - Number(q));
      return { x: keys.map(Number), y: keys.map(k => obj[k] * 100) };
    };
    const line = (name: string, x: number[], y: number[], color: string, dash = 'solid') => ({
      type: 'scatter', mode: 'lines+markers', name, x, y,
      line: { color, width: 2, dash }, marker: { size: 6, color },
      hovertemplate: `${name}<br>%{x:.1f} yrs: %{y:.2f}%<extra></extra>`,
    });
    const aaa = curve('AAA'), aa = curve('AA'), a = curve('A');
    return [
      line('Government (G-sec)', g.map((p: any) => p.years), g.map((p: any) => p.yield * 100), '#64748B', 'dot'),
      line('AAA corporate', aaa.x, aaa.y, '#1E4C7A'),
      line('AA corporate', aa.x, aa.y, '#2563EB'),
      line('A corporate', a.x, a.y, '#D97706'),
      {
        type: 'scatter', mode: 'markers', name: 'This bond',
        x: [res.years_to_maturity], y: [res.ytm_pct],
        marker: { size: 15, color: res.verdict_code === 'in_line' ? '#0D9488' : '#E11D48', line: { color: '#fff', width: 2 }, symbol: 'diamond' },
        hovertemplate: `This bond<br>%{x:.1f} yrs: %{y:.2f}%<extra></extra>`,
      },
    ];
  }, [res]);

  const verdictStyle = res && (res.verdict_code === 'in_line'
    ? { box: 'border-tealFin-200 bg-tealFin-50', icon: <CheckCircle2 className="w-6 h-6 text-tealFin-700" />, title: 'Fairly priced for its rating' }
    : res.verdict_code === 'high'
      ? { box: 'border-coralFin-200 bg-coralFin-50', icon: <AlertTriangle className="w-6 h-6 text-coralFin-700" />, title: 'Yield is unusually high for this rating' }
      : { box: 'border-amber-200 bg-amber-50', icon: <Info className="w-6 h-6 text-amber-700" />, title: 'Yield is below the market for this rating' });

  return (
    <div className="max-w-[1280px] mx-auto space-y-5">
      <div className="pt-1">
        <h1 className="text-[26px] leading-tight font-bold text-graphite-900">Is this bond's yield normal for its rating?</h1>
        <p className="text-[14px] text-slate-600 mt-1.5 max-w-[760px]">
          Since SEBI cut the minimum ticket for corporate bonds to ₹10,000, anyone can buy them on an online bond platform.
          Enter what the platform shows you. BondLens works out what you will really earn, before and after tax, and checks it
          against real Indian market yields for the same rating and maturity.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-[360px_1fr] gap-5 items-start">
        {/* ------------------------------ Form ------------------------------ */}
        <form
          className="bg-white border border-border rounded-sm p-4 space-y-3.5"
          onSubmit={e => { e.preventDefault(); run(form); }}
        >
          <div>
            <span className="block text-[12.5px] font-medium text-graphite-800 mb-1.5">Try an example</span>
            <div className="flex flex-col gap-1.5">
              {PRESETS.map(p => (
                <button
                  type="button" key={p.name}
                  onClick={() => { setForm(p.form); run(p.form); }}
                  className="text-left px-2.5 py-1.5 border border-border rounded-sm hover:border-royal-500 hover:bg-royal-50/50"
                >
                  <span className="text-[13px] font-medium text-graphite-900">{p.name}</span>
                  <span className="text-[11.5px] text-slate-500"> · {p.note}</span>
                </button>
              ))}
            </div>
          </div>
          <hr className="border-borderLight" />
          <div className="grid grid-cols-2 gap-3">
            <Field label="Credit rating">
              <select className={inputCls} value={form.rating} onChange={e => set('rating', e.target.value)}>
                {RATINGS.map(r => <option key={r}>{r}</option>)}
              </select>
            </Field>
            <Field label="Coupon (% a year)">
              <input className={inputCls} type="number" step="0.01" min="0.1" value={form.coupon_pct} onChange={e => set('coupon_pct', +e.target.value)} />
            </Field>
          </div>
          <Field label="Interest paid">
            <select className={inputCls} value={form.frequency} onChange={e => set('frequency', e.target.value)}>
              {FREQS.map(f => <option key={f.v} value={f.v}>{f.l}</option>)}
            </select>
          </Field>
          <Field label="Maturity date">
            <input className={inputCls} type="date" value={form.maturity_date} onChange={e => set('maturity_date', e.target.value)} />
          </Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Price per bond (₹)" help="What you pay, incl. accrued interest">
              <input className={inputCls} type="number" step="1" min="1" value={form.price_per_bond} onChange={e => set('price_per_bond', +e.target.value)} />
            </Field>
            <Field label="Face value (₹)">
              <input className={inputCls} type="number" step="1" min="1" value={form.face_value} onChange={e => set('face_value', +e.target.value)} />
            </Field>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Number of bonds">
              <input className={inputCls} type="number" step="1" min="1" value={form.units} onChange={e => set('units', Math.max(1, Math.round(+e.target.value)))} />
            </Field>
            <Field label="Your tax slab">
              <select className={inputCls} value={form.tax_slab_pct} onChange={e => set('tax_slab_pct', +e.target.value)}>
                {SLABS.map(s => <option key={s} value={s}>{s}%</option>)}
              </select>
            </Field>
          </div>
          <div className="flex gap-5 text-[13px] text-graphite-800">
            <label className="flex items-center gap-2"><input type="checkbox" checked={form.secured} onChange={e => set('secured', e.target.checked)} /> Secured</label>
            <label className="flex items-center gap-2"><input type="checkbox" checked={form.listed} onChange={e => set('listed', e.target.checked)} /> Listed on exchange</label>
          </div>
          <button type="submit" disabled={busy} className="w-full bg-navy-900 hover:bg-navy-800 text-white text-[14px] font-semibold py-2 rounded-sm disabled:opacity-60">
            {busy ? 'Checking…' : 'Check this bond'}
          </button>
          {err && <p className="text-[12.5px] text-coralFin-700">{err}</p>}
        </form>

        {/* ------------------------------ Results ------------------------------ */}
        {res && (
          <div className="space-y-4 min-w-0">
            <div className={`border rounded-sm p-4 flex gap-3 ${verdictStyle.box}`}>
              <div className="shrink-0 pt-0.5">{verdictStyle.icon}</div>
              <div>
                <h2 className="text-[17px] font-semibold text-graphite-900">{verdictStyle.title}</h2>
                <p className="text-[13.5px] text-graphite-800 mt-1 leading-relaxed">{res.verdict}</p>
              </div>
            </div>

            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
              {[
                { k: 'You earn (yield to maturity)', v: pct(res.ytm_pct), s: `Coupon ${pct(res.inputs.coupon_pct)}` },
                { k: 'After tax', v: pct(res.post_tax_ytm_pct), s: `At ${res.inputs.tax_slab_pct}% slab + cess` },
                { k: 'Typical for ' + res.inputs.rating, v: pct(res.market_yield_for_rating_pct), s: `Normal range ${pct(res.fair_band_pct[0])}–${pct(res.fair_band_pct[1])}` },
                { k: 'Extra over government bond', v: `${res.spread_vs_gsec_bps.toFixed(0)} bp`, s: `G-sec ${pct(res.gsec_yield_pct)} at ${res.years_to_maturity.toFixed(1)} yrs` },
              ].map(c => (
                <div key={c.k} className="bg-white border border-border rounded-sm px-3 py-2.5">
                  <div className="text-[11.5px] text-slate-500">{c.k}</div>
                  <div className="text-[22px] font-semibold text-graphite-900 tabular-nums leading-tight mt-0.5">{c.v}</div>
                  <div className="text-[11px] text-slate-500 mt-0.5">{c.s}</div>
                </div>
              ))}
            </div>

            <div className="bg-white border border-border rounded-sm p-3">
              <div className="flex flex-wrap items-baseline justify-between gap-2 px-1">
                <h3 className="text-[14px] font-semibold text-graphite-900">Where this bond sits against the real market</h3>
                <span className="text-[11px] text-slate-500">Indian market yields on {res.market_data.as_of}</span>
              </div>
              <Plot
                data={chart as any}
                layout={{
                  height: 320, margin: { l: 48, r: 12, t: 10, b: 42 },
                  xaxis: { title: { text: 'Years to maturity' }, gridcolor: '#EDF2F7', zeroline: false, range: [0, 10.5] },
                  yaxis: { title: { text: 'Yield (%)' }, gridcolor: '#EDF2F7', zeroline: false },
                  legend: { orientation: 'h', y: -0.22, font: { size: 11 } },
                  font: { family: 'Inter, sans-serif', size: 12, color: '#334155' },
                  paper_bgcolor: 'white', plot_bgcolor: 'white', hovermode: 'closest',
                }}
                config={{ displayModeBar: false, responsive: true }}
                style={{ width: '100%' }}
                useResizeHandler
              />
              <p className="text-[11px] text-slate-500 px-1">
                Benchmark for {res.inputs.rating}: {res.benchmark_derivation}. Confidence: {res.benchmark_confidence}.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="bg-white border border-border rounded-sm p-4">
                <h3 className="text-[14px] font-semibold text-graphite-900">Things to check</h3>
                <ul className="mt-2 space-y-2.5">
                  {res.risk_flags.map((f: any) => (
                    <li key={f.title} className="flex gap-2.5">
                      <span className={`mt-1.5 w-2 h-2 rounded-full shrink-0 ${f.level === 'high' ? 'bg-coralFin-600' : f.level === 'medium' ? 'bg-amber-500' : 'bg-slate-400'}`} />
                      <div>
                        <div className="text-[13px] font-medium text-graphite-900">{f.title}</div>
                        <div className="text-[12.5px] text-slate-600 leading-snug">{f.detail}</div>
                      </div>
                    </li>
                  ))}
                </ul>
              </div>
              <div className="bg-white border border-border rounded-sm p-4 space-y-3">
                <h3 className="text-[14px] font-semibold text-graphite-900">Your money</h3>
                <dl className="grid grid-cols-2 gap-y-1.5 text-[13px]">
                  <dt className="text-slate-600">You invest</dt><dd className="text-right tabular-nums font-medium">{inr(res.money.total_invested)}</dd>
                  <dt className="text-slate-600">Interest you receive</dt><dd className="text-right tabular-nums font-medium">{inr(res.money.total_interest)}</dd>
                  <dt className="text-slate-600">Total back by maturity</dt><dd className="text-right tabular-nums font-medium">{inr(res.money.total_received)}</dd>
                  <dt className="text-slate-600">Gain before tax</dt><dd className="text-right tabular-nums font-semibold text-tealFin-700">{inr(res.money.net_gain_before_tax)}</dd>
                </dl>
                <hr className="border-borderLight" />
                <h4 className="text-[13px] font-semibold text-graphite-900">If you need to sell early</h4>
                <p className="text-[12.5px] text-slate-600 leading-snug">
                  If market rates rise by 1%, one bond would be worth about <strong className="text-graphite-900">{inr(res.rate_risk.price_if_rates_up_1pct)}</strong> ({res.rate_risk.pct_change_up.toFixed(1)}%).
                  If they fall by 1%, about <strong className="text-graphite-900">{inr(res.rate_risk.price_if_rates_down_1pct)}</strong> (+{res.rate_risk.pct_change_down.toFixed(1)}%).
                  Held to maturity, you get the face value back either way, as long as the issuer pays.
                </p>
                <hr className="border-borderLight" />
                <p className="text-[11.5px] text-slate-500 leading-snug">{res.tax.interest_rule}. {res.tax.capital_gain_rule}. {res.tax.note}</p>
              </div>
            </div>

            <div className="bg-white border border-border rounded-sm p-4">
              <h3 className="text-[14px] font-semibold text-graphite-900">Payment calendar</h3>
              <p className="text-[12px] text-slate-500">For all {res.inputs.units} bonds</p>
              <div className="mt-2 max-h-[280px] overflow-y-auto border border-borderLight rounded-sm">
                <table className="w-full text-[12.5px]">
                  <thead className="bg-surfaceAlt sticky top-0">
                    <tr className="text-left text-slate-600">
                      <th className="px-3 py-1.5 font-medium">Date</th>
                      <th className="px-3 py-1.5 font-medium text-right">Interest</th>
                      <th className="px-3 py-1.5 font-medium text-right">After tax</th>
                      <th className="px-3 py-1.5 font-medium text-right">Principal</th>
                      <th className="px-3 py-1.5 font-medium text-right">Total</th>
                    </tr>
                  </thead>
                  <tbody>
                    {res.cash_flows.map((c: any) => (
                      <tr key={c.date} className="border-t border-borderLight tabular-nums">
                        <td className="px-3 py-1.5">{new Date(c.date).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })}</td>
                        <td className="px-3 py-1.5 text-right">{inr(c.interest, 0)}</td>
                        <td className="px-3 py-1.5 text-right text-slate-600">{inr(c.interest_after_tax, 0)}</td>
                        <td className="px-3 py-1.5 text-right">{c.principal ? inr(c.principal) : '–'}</td>
                        <td className="px-3 py-1.5 text-right font-medium">{inr(c.total, 0)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <p className="text-[11.5px] text-slate-500 leading-snug">
              Market yields: <a className="underline inline-flex items-center gap-0.5" href={res.market_data.source_url} target="_blank" rel="noreferrer">{res.market_data.source}<ExternalLink className="w-3 h-3" /></a>, as of {res.market_data.as_of}. {res.disclaimer}
            </p>
          </div>
        )}
      </div>
    </div>
  );
};
