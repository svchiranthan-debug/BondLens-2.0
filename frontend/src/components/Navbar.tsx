import React, { useState, useEffect, useRef } from 'react';
import { Sliders, ChevronDown, ChevronRight } from 'lucide-react';
import { BondSummary, TabId } from '../types';

interface NavbarProps {
  activeTab: TabId;
  setActiveTab: (tab: TabId) => void;
  selectedBond: BondSummary | null;
  onOpenSettings: () => void;
  dataHealthStatus?: string;
}

const PRIMARY: { id: TabId; label: string }[] = [
  { id: 'india', label: 'India Bond Checker' },
  { id: 'overview', label: 'Research' },
  { id: 'screener', label: 'Relative Value' },
  { id: 'analyst', label: 'Bond Dossier' },
  { id: 'validation', label: 'Validation' },
];

const MORE: { id: TabId; label: string; hint: string }[] = [
  { id: 'surface3d', label: '3D Spread Surface', hint: 'Spread by duration and rating' },
  { id: 'caseStudy', label: 'Case Study', hint: 'Full research memo for one bond' },
  { id: 'backtest', label: 'Simulated Backtest', hint: 'Method illustration on simulated paths' },
  { id: 'provenance', label: 'Provenance', hint: 'Where every number comes from' },
  { id: 'dataQuality', label: 'Data Checks', hint: 'Validation rules run on the dataset' },
  { id: 'marketData', label: 'Market Data Sources', hint: 'Real curves, dates and links' },
];

export const Navbar: React.FC<NavbarProps> = ({ activeTab, setActiveTab, selectedBond, onOpenSettings }) => {
  const [open, setOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const close = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener('mousedown', close);
    return () => document.removeEventListener('mousedown', close);
  }, []);

  const moreActive = MORE.some(m => m.id === activeTab);
  const tabClass = (active: boolean) =>
    `relative px-3 py-1.5 text-[13px] font-medium rounded-sm whitespace-nowrap transition-colors ${
      active ? 'text-navy-950 bg-royal-50 border border-royal-200' : 'text-slate-600 hover:text-navy-900 hover:bg-slate-100 border border-transparent'
    }`;

  return (
    <header className="border-b border-border bg-white sticky top-0 z-50">
      <div className="max-w-[1920px] mx-auto px-4 sm:px-6 flex items-center gap-4 h-14">
        <button onClick={() => setActiveTab('india')} className="flex items-center gap-2.5 shrink-0" title="BondLens home">
          <div className="w-7 h-7 bg-navy-900 text-white flex items-center justify-center font-bold text-xs rounded-sm">BL</div>
          <div className="text-left leading-tight">
            <div className="font-bold text-graphite-900 text-[14px]">BondLens</div>
            <div className="text-[10.5px] text-slate-500 hidden lg:block">Bond yields, checked against the real market</div>
          </div>
        </button>

        <nav className="flex items-center gap-1 min-w-0 flex-1 overflow-x-auto md:overflow-visible">
          {PRIMARY.map(item => (
            <button key={item.id} onClick={() => setActiveTab(item.id)} className={tabClass(activeTab === item.id)}>
              {item.label}
            </button>
          ))}
          <div className="relative" ref={menuRef}>
            <button onClick={() => setOpen(o => !o)} className={`${tabClass(moreActive)} flex items-center gap-1`} aria-expanded={open}>
              {moreActive ? MORE.find(m => m.id === activeTab)?.label : 'More'}
              <ChevronDown className="w-3.5 h-3.5" />
            </button>
      {open && (
        <div className="absolute left-0 top-full mt-1 w-72 bg-white border border-border rounded-sm shadow-lg py-1 z-50">
          {MORE.map(m => (
            <button
              key={m.id}
              onClick={() => { setActiveTab(m.id); setOpen(false); }}
              className={`w-full text-left px-3 py-2 hover:bg-slate-50 ${activeTab === m.id ? 'bg-royal-50' : ''}`}
            >
              <div className="text-[13px] font-medium text-graphite-900">{m.label}</div>
              <div className="text-[11px] text-slate-500">{m.hint}</div>
            </button>
          ))}
        </div>
      )}
          </div>
        </nav>

        <div className="flex items-center gap-3 shrink-0">
          {selectedBond && (
            <button
              onClick={() => setActiveTab('analyst')}
              className="hidden 2xl:flex items-center gap-1.5 px-2.5 py-1 rounded-sm border border-border hover:border-royal-200 text-xs"
              title="Open the selected bond"
            >
              <span className="text-slate-500">Selected</span>
              <span className="font-semibold text-graphite-900 whitespace-nowrap">
                {selectedBond.issuer} {selectedBond.coupon_pct.toFixed(2)}% {selectedBond.maturity_date?.slice(0, 4)}
              </span>
              <ChevronRight className="w-3 h-3 text-royal-700" />
            </button>
          )}
          <span className="hidden xl:inline text-[11px] text-slate-500 whitespace-nowrap">Market data: 21 Dec 2026</span>
          <button
            onClick={onOpenSettings}
            className="p-1.5 rounded-sm border border-border hover:border-slate-400 text-slate-600"
            title="Scoring weights"
            aria-label="Scoring weights"
          >
            <Sliders className="w-4 h-4" />
          </button>
        </div>
      </div>

    </header>
  );
};
