import React, { useEffect, useState } from 'react';
import { ExternalLink } from 'lucide-react';
import { fetchMarketData } from '../services/api';

export const MarketDataView: React.FC = () => {
  const [d, setD] = useState<any>(null);
  useEffect(() => { fetchMarketData().then(setD).catch(() => setD(null)); }, []);
  if (!d) return <div className="text-sm text-slate-500 p-8">Loading…</div>;

  const cell = 'px-3 py-1.5 border-t border-borderLight tabular-nums';
  return (
    <div className="max-w-[1100px] mx-auto space-y-5">
      <div>
        <h1 className="text-[24px] font-bold text-graphite-900">Market data sources</h1>
        <p className="text-[14px] text-slate-600 mt-1.5 max-w-[780px]">
          Every real number BondLens uses, with its date and source. {d.synthetic_universe.description}
        </p>
      </div>

      <div className="bg-white border border-border rounded-sm">
        <table className="w-full text-[13px]">
          <thead className="bg-surfaceAlt text-slate-600 text-left">
            <tr><th className="px-3 py-2 font-medium">Data</th><th className="px-3 py-2 font-medium">As of</th><th className="px-3 py-2 font-medium">Source</th></tr>
          </thead>
          <tbody>
            {d.catalog.map((c: any) => (
              <tr key={c.name}>
                <td className={cell + ' font-medium text-graphite-900'}>{c.name}</td>
                <td className={cell + ' whitespace-nowrap'}>{c.as_of}</td>
                <td className={cell}><a href={c.url} target="_blank" rel="noreferrer" className="underline inline-flex items-start gap-1">{c.source}<ExternalLink className="w-3 h-3 mt-0.5 shrink-0" /></a></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-white border border-border rounded-sm p-3">
          <h3 className="text-[14px] font-semibold mb-2">US Treasury par curve</h3>
          <table className="w-full text-[12.5px]"><tbody>
            {d.us_treasury.points.map((p: any) => (
              <tr key={p.tenor}><td className="py-0.5 text-slate-600">{p.tenor}</td><td className="py-0.5 text-right tabular-nums">{(p.yield * 100).toFixed(2)}%</td></tr>
            ))}
          </tbody></table>
        </div>
        <div className="bg-white border border-border rounded-sm p-3">
          <h3 className="text-[14px] font-semibold mb-2">US corporate spreads (OAS)</h3>
          <table className="w-full text-[12.5px]"><tbody>
            {Object.entries(d.us_corporate_oas_bps.by_bucket).map(([k, v]: any) => (
              <tr key={k}><td className="py-0.5 text-slate-600">{k}</td><td className="py-0.5 text-right tabular-nums">{v} bp</td></tr>
            ))}
          </tbody></table>
          <p className="text-[11px] text-slate-500 mt-2">{d.us_corporate_oas_bps.note}</p>
        </div>
        <div className="bg-white border border-border rounded-sm p-3">
          <h3 className="text-[14px] font-semibold mb-2">India yields</h3>
          <table className="w-full text-[12.5px]">
            <thead className="text-slate-500"><tr><th className="text-left font-normal">Tenor</th><th className="text-right font-normal">G-sec</th><th className="text-right font-normal">AAA</th><th className="text-right font-normal">AA</th><th className="text-right font-normal">A</th></tr></thead>
            <tbody>
              {['1', '3', '5', '10'].map(t => {
                const g = d.india.gsec_curve.find((p: any) => String(p.years) === t || p.years === Number(t));
                const cy = (k: string) => { const v = d.india.corporate_yields[k][`${t}.0`] ?? d.india.corporate_yields[k][t]; return v ? (v * 100).toFixed(2) + '%' : '–'; };
                return (
                  <tr key={t}><td className="py-0.5 text-slate-600">{t}Y</td><td className="text-right tabular-nums">{g ? (g.yield * 100).toFixed(2) + '%' : '–'}</td><td className="text-right tabular-nums">{cy('AAA')}</td><td className="text-right tabular-nums">{cy('AA')}</td><td className="text-right tabular-nums">{cy('A')}</td></tr>
                );
              })}
            </tbody>
          </table>
          <p className="text-[11px] text-slate-500 mt-2">RBI repo rate {(d.india.repo_rate * 100).toFixed(2)}%</p>
        </div>
      </div>
    </div>
  );
};
