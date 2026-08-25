'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';

interface Recommendation {
  alternative: string;
  rationale: string;
}

interface Artefact {
  id: number;
  type: string;
  algorithm: string | null;
  key_size: number | null;
  file_path: string;
  line_number: number;
  data_lifetime_years: number | null;
  migration_time_estimate_years: number | null;
  criticality: string | null;
  risk_tier: string | null;
  quantum_vulnerable: boolean;
  classically_broken: boolean;
  recommendation: Recommendation | null;
  mosca_math: string | null;
  risk_reason: string | null;
}

interface Scan {
  id: number;
  target: string;
  status: string;
  created_at: string;
  risk_horizon_years: number;
  artefacts: Artefact[];
}

export default function ArtefactDetail({ params }: { params: { id: string; artefactId: string } }) {
  const [scan, setScan] = useState<Scan | null>(null);
  const [artefact, setArtefact] = useState<Artefact | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  
  // Editable fields state
  const [criticality, setCriticality] = useState('Medium');
  const [lifetime, setLifetime] = useState('5.0');
  const [saving, setSaving] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState(false);

  const scanId = params.id;
  const artefactId = parseInt(params.artefactId);
  const apiUrl = (process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000').replace(/\/$/, '');

  const loadData = async () => {
    try {
      const res = await fetch(`${apiUrl}/api/scans/${scanId}`);
      if (!res.ok) throw new Error('Failed to load scan session');
      
      const data: Scan = await res.json();
      setScan(data);
      
      const art = data.artefacts.find((a) => a.id === artefactId);
      if (!art) throw new Error('Artefact not found in this scan context.');
      
      setArtefact(art);
      setCriticality(art.criticality || 'Medium');
      setLifetime(art.data_lifetime_years ? String(art.data_lifetime_years) : '0.0');
      setLoading(false);
    } catch (err: any) {
      console.error(err);
      setError(err.message || 'Error loading details.');
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [scanId, artefactId]);

  const handleSaveOverrides = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setSaveSuccess(false);
    setError(null);

    try {
      const response = await fetch(`${apiUrl}/api/artefacts/${artefactId}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          criticality: criticality,
          data_lifetime_years: parseFloat(lifetime),
        }),
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Failed to update artefact metadata');
      }

      setSaveSuccess(true);
      // Reload scan details to refresh math, risk tier, and recommendation outputs
      await loadData();
    } catch (err: any) {
      setError(err.message || 'Failed to apply overrides.');
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-100 flex items-center justify-center">
        <svg className="animate-spin h-10 w-10 text-indigo-500 border-4 border-t-transparent rounded-full" viewBox="0 0 24 24"></svg>
      </div>
    );
  }

  if (error || !artefact || !scan) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-100 flex items-center justify-center p-6">
        <div className="max-w-md w-full bg-slate-900 border border-slate-800 rounded-xl p-8 text-center space-y-4">
          <h2 className="text-xl font-bold text-red-400">Error</h2>
          <p className="text-slate-400 text-sm">{error || 'Artefact details unavailable.'}</p>
          <Link href={`/scans/${scanId}`} className="inline-block bg-indigo-600 hover:bg-indigo-700 text-white font-semibold px-6 py-2 rounded-lg transition-colors">
            Back to Dashboard
          </Link>
        </div>
      </div>
    );
  }

  const xVal = artefact.data_lifetime_years ?? 0;
  const yVal = artefact.migration_time_estimate_years ?? 1;
  const zVal = scan.risk_horizon_years;

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-6 md:p-12">
      <div className="max-w-4xl mx-auto space-y-8">
        
        {/* Navigation */}
        <nav>
          <Link href={`/scans/${scanId}`} className="text-indigo-400 hover:text-indigo-300 flex items-center space-x-2 text-sm">
            <span>← Back to Scan Dashboard</span>
          </Link>
        </nav>

        {/* Header */}
        <header className="flex justify-between items-center border-b border-slate-800 pb-6">
          <div>
            <h1 className="text-2xl font-bold text-slate-200">Finding Investigation</h1>
            <p className="text-slate-500 text-sm mt-1 truncate max-w-xl font-mono">
              {artefact.file_path} : Line {artefact.line_number}
            </p>
          </div>
          <div className="flex items-center space-x-3">
            {artefact.risk_reason && (
              <span className="text-slate-400 text-xs">
                Reason: <span className="font-semibold text-slate-300">{artefact.risk_reason}</span>
              </span>
            )}
            <span className={`px-3 py-1 rounded-full text-xs font-bold ${
              artefact.risk_tier === 'Critical' ? 'bg-red-950 text-red-400 border border-red-800' :
              artefact.risk_tier === 'Elevated' ? 'bg-amber-950 text-amber-400 border border-amber-800' :
              'bg-teal-950 text-teal-400 border border-teal-800'
            }`}>
              {artefact.risk_tier} Risk
            </span>
          </div>
        </header>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          
          {/* Main Details & Math */}
          <div className="md:col-span-2 space-y-6">
            
            {/* Asset Location */}
            <section className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-sm">
              <h2 className="text-sm font-bold text-slate-400 uppercase tracking-wider mb-4">Discovery Metadata</h2>
              <div className="grid grid-cols-2 gap-4 text-sm">
                <div>
                  <span className="text-slate-500 block">Artefact Type</span>
                  <span className="text-slate-200 font-semibold">{artefact.type}</span>
                </div>
                <div>
                  <span className="text-slate-500 block">Matched Algorithm</span>
                  <span className="text-slate-200 font-mono font-semibold">{artefact.algorithm || 'N/A'}</span>
                </div>
                {artefact.key_size && (
                  <div>
                    <span className="text-slate-500 block">Key Size</span>
                    <span className="text-slate-200 font-mono font-semibold">{artefact.key_size} bits</span>
                  </div>
                )}
                <div>
                  <span className="text-slate-500 block">Vulnerable to Quantum?</span>
                  <span className={artefact.quantum_vulnerable ? 'text-red-400 font-semibold' : 'text-slate-400 font-semibold'}>
                    {artefact.quantum_vulnerable ? 'YES (Shor\'s Vulnerable)' : 'NO (Quantum Resistant)'}
                  </span>
                </div>
              </div>
            </section>

            {/* Transparent Mosca Math Card */}
            <section className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-sm">
              <h2 className="text-sm font-bold text-slate-400 uppercase tracking-wider mb-4">Mosca Inequality Risk Math</h2>
              
              <div className="bg-slate-950 rounded-lg p-5 border border-slate-850 space-y-4">
                <div className="text-center py-2 border-b border-slate-800">
                  <span className="text-xs text-slate-500 uppercase tracking-wider block mb-1">Mosca Inequality Formula</span>
                  <code className="text-lg font-bold text-indigo-400">X (Data Lifetime) + Y (Migration Time) vs Z (Risk Horizon)</code>
                </div>
                
                <div className="grid grid-cols-3 gap-2 text-center text-sm pt-2">
                  <div>
                    <span className="text-slate-500 block text-xs">X (Lifetime)</span>
                    <span className="text-slate-200 font-bold font-mono">{xVal} yrs</span>
                  </div>
                  <div>
                    <span className="text-slate-500 block text-xs">Y (Migration)</span>
                    <span className="text-slate-200 font-bold font-mono">{yVal} yrs</span>
                  </div>
                  <div>
                    <span className="text-slate-500 block text-xs">Z (Q-Day)</span>
                    <span className="text-slate-200 font-bold font-mono">{zVal} yrs</span>
                  </div>
                </div>

                <div className="bg-slate-900 border border-slate-800 rounded px-4 py-3 flex justify-between items-center text-sm font-mono text-slate-300">
                  <span>Calculation details:</span>
                  <span className="font-bold text-slate-100">{artefact.mosca_math}</span>
                </div>

                <div className="text-xs text-slate-500 leading-relaxed pt-2">
                  {artefact.classically_broken ? (
                    <span className="text-red-400">
                      {artefact.algorithm || 'This algorithm'} is classically broken today — this is scored <strong>Critical</strong> regardless of the Mosca timeline below, which is shown for reference only.
                    </span>
                  ) : artefact.quantum_vulnerable ? (
                    xVal + yVal >= zVal ? (
                      <span className="text-red-400">X + Y ({xVal + yVal}) matches or exceeds Z ({zVal}). The risk is scored as <strong>Critical</strong> because Q-day is expected to occur before this asset's data is fully migrated and retired.</span>
                    ) : xVal + yVal >= zVal * 0.6 ? (
                      <span className="text-amber-400">X + Y ({xVal + yVal}) is within 60% of the Z timeline ({zVal}). The risk is scored as <strong>Elevated</strong> as the migration buffer is tight.</span>
                    ) : (
                      <span className="text-teal-400">X + Y ({xVal + yVal}) is safely below the Q-day horizon Z ({zVal}). The risk is scored as <strong>Monitored</strong>.</span>
                    )
                  ) : (
                    <span className="text-teal-400">This algorithm is quantum-resistant (symmetric / hash category). Shor's algorithm cannot break it, so it is kept in the <strong>Monitored</strong> tier.</span>
                  )}
                </div>
              </div>
            </section>

            {/* Recommendation Card */}
            {artefact.recommendation && (
              <section className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-sm border-l-4 border-l-indigo-500">
                <h2 className="text-sm font-bold text-indigo-400 uppercase tracking-wider mb-2">Recommended Post-Quantum Alternative</h2>
                <div className="text-base font-bold text-slate-200 font-mono mb-2">
                  {artefact.recommendation.alternative}
                </div>
                <p className="text-slate-400 text-sm leading-relaxed">
                  {artefact.recommendation.rationale}
                </p>
              </section>
            )}
          </div>

          {/* Edit Form Sidebar */}
          <div className="space-y-6">
            <section className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-sm">
              <h2 className="text-sm font-bold text-slate-400 uppercase tracking-wider mb-4">Manual Override</h2>
              
              {saveSuccess && (
                <div className="bg-teal-950/50 border border-teal-800 text-teal-300 p-3 rounded-lg text-xs mb-4">
                  Changes saved successfully! Risk math re-evaluated.
                </div>
              )}

              <form onSubmit={handleSaveOverrides} className="space-y-4">
                <div>
                  <label className="block text-slate-500 text-xs font-bold uppercase mb-2">Business Criticality</label>
                  <select
                    value={criticality}
                    onChange={(e) => setCriticality(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-slate-300 text-sm focus:outline-none focus:border-indigo-500"
                  >
                    <option value="Low">Low</option>
                    <option value="Medium">Medium</option>
                    <option value="High">High</option>
                  </select>
                </div>

                <div>
                  <label className="block text-slate-500 text-xs font-bold uppercase mb-2">
                    Data Lifetime <span className="italic font-serif text-indigo-400">X</span> (Years)
                  </label>
                  <input
                    type="number"
                    step="0.5"
                    min="0"
                    value={lifetime}
                    onChange={(e) => setLifetime(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-slate-300 text-sm focus:outline-none focus:border-indigo-500"
                    required
                  />
                  <p className="text-slate-500 text-[10px] mt-1">
                    Configuring this changes the timeline calculation in Mosca's formula.
                  </p>
                </div>

                <button
                  type="submit"
                  disabled={saving}
                  className="w-full bg-indigo-600 hover:bg-indigo-700 disabled:bg-indigo-850 text-white font-bold py-2 px-4 rounded-lg text-sm transition-colors shadow"
                >
                  {saving ? 'Saving...' : 'Apply Overrides'}
                </button>
              </form>
            </section>
          </div>

        </div>
      </div>
    </div>
  );
}
