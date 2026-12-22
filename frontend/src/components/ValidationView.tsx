import React, { useEffect, useState } from 'react';
import Plot from 'react-plotly.js';
import { fetchValidation } from '../services/api';

const THRESHOLDS = [1.0, 1.25, 1.5, 1.65, 2.0, 2.5];

export const ValidationView: React.FC<{ onSelectBond: (isin: string) => void }> = ({ onSelectBond }) => {
  const [t, setT] = useState(1.65);
  const [d, setD] = useState<any>(null);

  useEffect(() => { fetchValidation(t).then(setD).catch(() => setD(null)); }, [t]);

  if (!d) return <div className="text-sm text-slate-500 p-8">Loading validation…</div>;

  const outcomeColor: Record<string, string> = {
    'hit': 'text-tealFin-700', 'false alarm': 'text-amber-700', 'missed': 'text-slate-500', 'wrong direction': 'text-coralFin-700',
  };

  return (
    <div className="max-w-[1280px] mx-auto space-y-5">
      <div>
        <h1 className="text-[24px] font-bold text-graphite-900">Does the model actually find mispriced bonds?</h1>
        <p className="text-[14px] text-slate-600 mt-1.5 max-w-[820px]">
          Before scoring anything, BondLens hid {d.planted_count} deliberate mispricings in the {d.universe_size}-bond demo universe and kept the
          answers away from the model. Here is how many it finds on its own. This replaces a backtest: with synthetic data, a planted signal
          is the only honest way to measure accuracy.
        </p>
      </div>

      <div className="flex flex-wrap items-center gap-2 text-[13px]">
        <span className="text-slate-600">Flag a bond when it is at least</span>
        {THRESHOLDS.map(x => (
          <button key={x} onClick={() => setT(x)}
            className={`px-2.5 py-1 rounded-sm border ${x === t ? 'border-royal-500 bg-royal-50 text-navy-950 font-semibold' : 'border-border text-slate-600 hover:border-slate-400'}`}>
            {x}σ
          </button>
        ))}
        <span className="text-slate-600">away from fair value</span>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {[
          { k: 'Precision', v: `${Math.round(d.precision * 100)}%`, s: `${d.true_positives} of ${d.flagged_count} flags were real` },
          { k: 'Recall', v: `${Math.round(d.recall * 100)}%`, s: `${d.true_positives} of ${d.planted_count} planted found` },
          { k: 'False alarms', v: d.false_positives - d.wrong_direction, s: 'Flagged, but nothing was planted' },
          { k: 'Wrong direction', v: d.wrong_direction, s: 'Called cheap when it was rich, or the reverse' },
        ].map(c => (
          <div key={c.k} className="bg-white border border-border rounded-sm px-3 py-2.5">
            <div className="text-[11.5px] text-slate-500">{c.k}</div>
            <div className="text-[24px] font-semibold text-graphite-900 tabular-nums leading-tight">{c.v}</div>
            <div className="text-[11px] text-slate-500">{c.s}</div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-[1fr_1.3fr] gap-4">
        <div className="bg-white border border-border rounded-sm p-3">
          <h3 className="text-[14px] font-semibold text-graphite-900 px-1">The trade-off: stricter flags are right more often but find less</h3>
          <Plot
            data={[
              { type: 'scatter', mode: 'lines+markers', name: 'Precision', x: d.threshold_curve.map((c: any) => c.threshold), y: d.threshold_curve.map((c: any) => c.precision * 100), line: { color: '#1E4C7A', width: 2 }, marker: { size: 8 } },
              { type: 'scatter', mode: 'lines+markers', name: 'Recall', x: d.threshold_curve.map((c: any) => c.threshold), y: d.threshold_curve.map((c: any) => c.recall * 100), line: { color: '#D97706', width: 2 }, marker: { size: 8 } },
            ] as any}
            layout={{
              height: 300, margin: { l: 44, r: 10, t: 10, b: 44 },
              xaxis: { title: { text: 'Flag threshold (σ)' }, gridcolor: '#EDF2F7' },
              yaxis: { title: { text: '%' }, range: [0, 100], gridcolor: '#EDF2F7' },
              legend: { orientation: 'h', y: -0.25 }, font: { family: 'Inter, sans-serif', size: 12, color: '#334155' },
              shapes: [{ type: 'line', x0: t, x1: t, y0: 0, y1: 100, line: { color: '#94A3B8', dash: 'dot', width: 1 } }],
            }}
            config={{ displayModeBar: false, responsive: true }}
            style={{ width: '100%' }} useResizeHandler
          />
        </div>
        <div className="bg-white border border-border rounded-sm p-3 min-w-0">
          <h3 className="text-[14px] font-semibold text-graphite-900 px-1">Every planted or flagged bond</h3>
          <div className="mt-2 max-h-[300px] overflow-y-auto">
            <table className="w-full text-[12.5px]">
              <thead className="bg-surfaceAlt sticky top-0 text-slate-600">
                <tr className="text-left">
                  <th className="px-2 py-1.5 font-medium">Bond</th>
                  <th className="px-2 py-1.5 font-medium text-right">Planted</th>
                  <th className="px-2 py-1.5 font-medium text-right">Model gap</th>
                  <th className="px-2 py-1.5 font-medium text-right">z</th>
                  <th className="px-2 py-1.5 font-medium">Result</th>
                </tr>
              </thead>
              <tbody>
                {d.rows.map((r: any) => (
                  <tr key={r.isin} className="border-t border-borderLight hover:bg-slate-50 cursor-pointer tabular-nums" onClick={() => onSelectBond(r.isin)}>
                    <td className="px-2 py-1.5"><span className="font-medium text-graphite-900">{r.issuer}</span> <span className="text-slate-500">{r.rating} · {r.maturity_years}y</span></td>
                    <td className="px-2 py-1.5 text-right">{r.planted_bps ? `${r.planted_bps > 0 ? '+' : ''}${r.planted_bps.toFixed(0)} bp` : '–'}</td>
                    <td className="px-2 py-1.5 text-right">{r.model_gap_bps > 0 ? '+' : ''}{r.model_gap_bps.toFixed(0)} bp</td>
                    <td className="px-2 py-1.5 text-right">{r.z_score.toFixed(2)}</td>
                    <td className={`px-2 py-1.5 font-medium ${outcomeColor[r.outcome]}`}>{r.outcome}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
      <p className="text-[12px] text-slate-500">{d.caveat} Misses are mostly small planted gaps hidden by ordinary market noise in high-yield bonds, where spreads vary the most.</p>
    </div>
  );
};
