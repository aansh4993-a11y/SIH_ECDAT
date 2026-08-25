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
  recommendation: Recommendation | null;
  mosca_math: string | null;
}

interface Scan {
  id: number;
  target: string;
  status: string;
  created_at: string;
  risk_horizon_years: number;
  artefacts: Artefact[];
}

export default function ScanDashboard({ params }: { params: { id: string } }) {
  const [scan, setScan] = useState<Scan | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [typeFilter, setTypeFilter] = useState('All');
  const [riskFilter, setRiskFilter] = useState('All');
  const [sortField, setSortField] = useState<keyof Artefact>('file_path');
  const [sortAscending, setSortAscending] = useState(true);

  const scanId = params.id;
  const apiUrl = (process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000').replace(/\/$/, '');

  useEffect(() => {
    let intervalId: any;

    const fetchScanStatus = async () => {
      try {
        const res = await fetch(`${apiUrl}/api/scans/${scanId}`);
        if (!res.ok) {
          throw new Error('Failed to fetch scan data');
        }
        const data: Scan = await res.json();
        setScan(data);
        setLoading(false);

        // Keep polling if status indicates background execution
        if (['queued', 'scanning', 'classifying'].includes(data.status)) {
          if (!intervalId) {
            intervalId = setInterval(fetchScanStatus, 1500);
          }
        } else {
          if (intervalId) {
            clearInterval(intervalId);
          }
        }
      } catch (err: any) {
        console.error(err);
        setError(err.message || 'Error occurred while loading scan.');
        setLoading(false);
        if (intervalId) clearInterval(intervalId);
      }
    };

    fetchScanStatus();

    return () => {
      if (intervalId) clearInterval(intervalId);
    };
  }, [scanId, apiUrl]);

  const handleExportCBOM = async () => {
    try {
      const response = await fetch(`${apiUrl}/api/scans/${scanId}/export`);
      if (!response.ok) throw new Error('Export failed');
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `cbom_scan_${scanId}.json`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      alert('Failed to export CBOM. Ensure the backend export service is online.');
    }
  };

  const handleSort = (field: keyof Artefact) => {
    if (sortField === field) {
      setSortAscending(!sortAscending);
    } else {
      setSortField(field);
      setSortAscending(true);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-100 flex items-center justify-center">
        <div className="flex flex-col items-center space-y-4">
          <svg className="animate-spin h-10 w-10 text-indigo-500 border-4 border-t-transparent rounded-full" viewBox="0 0 24 24"></svg>
          <p className="text-slate-400">Loading scan session details...</p>
        </div>
      </div>
    );
  }

  if (error || !scan) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-100 flex items-center justify-center p-6">
        <div className="max-w-md w-full bg-slate-900 border border-slate-800 rounded-xl p-8 text-center">
          <h2 className="text-xl font-bold text-red-400">System Error</h2>
          <p className="text-slate-400 text-sm mt-4">{error || 'Scan not found.'}</p>
          <Link href="/scans/new" className="mt-6 inline-block bg-indigo-600 hover:bg-indigo-700 text-white font-semibold px-6 py-2.5 rounded-lg transition-colors">
            Back to Submit Scan
          </Link>
        </div>
      </div>
    );
  }

  // Polling State Visualizer
  if (['queued', 'scanning', 'classifying'].includes(scan.status)) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-100 flex items-center justify-center p-6">
        <div className="max-w-lg w-full bg-slate-900 border border-slate-800 rounded-xl p-8 shadow-2xl text-center space-y-6">
          <h2 className="text-2xl font-bold text-indigo-400">Scan Pipeline In Progress</h2>
          
          <div className="flex justify-center py-4">
            <svg className="animate-spin h-14 w-14 text-indigo-500 border-4 border-indigo-500/20 border-t-indigo-500 rounded-full" viewBox="0 0 24 24"></svg>
          </div>
          
          <div className="space-y-4">
            <div className="flex items-center justify-between text-sm border-b border-slate-800 pb-2">
              <span className="text-slate-500">Target</span>
              <span className="text-slate-200 font-mono truncate max-w-[300px]">{scan.target}</span>
            </div>
            
            <div className="flex items-center justify-between text-sm">
              <span className="text-slate-500">Current Phase</span>
              <span className="text-indigo-400 uppercase font-semibold tracking-wider animate-pulse">
                {scan.status}
              </span>
            </div>
          </div>
          <p className="text-slate-500 text-xs mt-4">This page polls status updates automatically. Do not close.</p>
        </div>
      </div>
    );
  }

  if (scan.status === 'failed') {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-100 flex items-center justify-center p-6">
        <div className="max-w-md w-full bg-slate-900 border border-slate-800 rounded-xl p-8 text-center space-y-4">
          <h2 className="text-xl font-bold text-red-500">Scan Failed</h2>
          <p className="text-slate-400 text-sm">
            We encountered an issue during git cloning, zip extraction, or AST parsing.
          </p>
          <Link href="/scans/new" className="mt-6 inline-block bg-slate-800 hover:bg-slate-700 text-slate-200 font-semibold px-6 py-2.5 rounded-lg transition-colors">
            Try Again
          </Link>
        </div>
      </div>
    );
  }

  // Count summaries
  const totalCount = scan.artefacts.length;
  const criticalCount = scan.artefacts.filter((a) => a.risk_tier === 'Critical').length;
  const elevatedCount = scan.artefacts.filter((a) => a.risk_tier === 'Elevated').length;
  const monitoredCount = scan.artefacts.filter((a) => a.risk_tier === 'Monitored').length;

  // FR-18 / NFR-2: Generate a plain-language summary for non-technical users
  const generateNonTechnicalSummary = () => {
    if (criticalCount > 0) {
      return `Security Alert: We discovered ${totalCount} cryptographic asset(s), with ${criticalCount} flagged as Critical. These findings use algorithms (like RSA) that are highly vulnerable to future quantum computers and require immediate post-quantum cryptography (PQC) migration before Q-day.`;
    }
    if (elevatedCount > 0) {
      return `Attention Required: We discovered ${totalCount} cryptographic asset(s), with ${elevatedCount} flagged as Elevated. While not immediately critical, these assets should be updated to recommended PQC alternatives in the near future to protect long-term stored data.`;
    }
    return `Secure Status: We identified ${totalCount} cryptographic asset(s). All found assets are categorized as Monitored, meaning they are either quantum-resistant (like AES-256) or do not exceed the configured Q-day risk horizon. No immediate action is required.`;
  };

  // Filter logic
  const filteredArtefacts = scan.artefacts
    .filter((a) => (typeFilter === 'All' ? true : a.type === typeFilter))
    .filter((a) => (riskFilter === 'All' ? true : a.risk_tier === riskFilter));

  // Sort logic
  const sortedArtefacts = [...filteredArtefacts].sort((a, b) => {
    let valA = a[sortField];
    let valB = b[sortField];

    if (valA === null || valA === undefined) return 1;
    if (valB === null || valB === undefined) return -1;

    if (typeof valA === 'string' && typeof valB === 'string') {
      return sortAscending ? valA.localeCompare(valB) : valB.localeCompare(valA);
    }
    return sortAscending ? (valA as number) - (valB as number) : (valB as number) - (valA as number);
  });

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-6 md:p-12">
      <div className="max-w-6xl mx-auto space-y-8">
        
        {/* Header section */}
        <header className="flex flex-col md:flex-row justify-between items-start md:items-center border-b border-slate-800 pb-6">
          <div>
            <h1 className="text-3xl font-extrabold tracking-tight text-indigo-400">ECDAT Scan Findings</h1>
            <p className="text-slate-400 text-sm mt-2 font-mono truncate max-w-xl">
              Target: {scan.target}
            </p>
          </div>
          <div className="flex space-x-3 mt-4 md:mt-0">
            <button
              onClick={handleExportCBOM}
              className="bg-indigo-600 hover:bg-indigo-700 text-white font-bold py-2.5 px-5 rounded-lg shadow text-sm transition-colors"
            >
              Export CBOM
            </button>
            <Link
              href="/scans/new"
              className="bg-slate-850 hover:bg-slate-850/80 border border-slate-800 text-slate-300 font-semibold py-2.5 px-5 rounded-lg text-sm transition-colors"
            >
              New Scan
            </Link>
          </div>
        </header>

        {/* FR-18 / NFR-2: Plain-Language Summary Box */}
        <section className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md">
          <h2 className="text-lg font-bold text-slate-300 mb-2">Executive Summary</h2>
          <p className="text-slate-200 text-sm leading-relaxed">{generateNonTechnicalSummary()}</p>
          <div className="mt-4 text-xs text-slate-500">
            Analyzed using Mosca's Inequality with <span className="italic font-serif text-indigo-400">Z</span> (Q-Day horizon) configured at <strong>{scan.risk_horizon_years} years</strong>.
          </div>
        </section>

        {/* Metrics Grid */}
        <section className="grid grid-cols-2 md:grid-cols-4 gap-6">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-sm text-center">
            <span className="text-slate-500 text-xs font-bold uppercase tracking-wider block">Total Findings</span>
            <span className="text-3xl font-extrabold text-white mt-1 block">{totalCount}</span>
          </div>

          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-sm text-center border-l-4 border-l-red-500">
            <span className="text-red-400 text-xs font-bold uppercase tracking-wider block">Critical Risk</span>
            <span className="text-3xl font-extrabold text-red-500 mt-1 block">{criticalCount}</span>
          </div>

          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-sm text-center border-l-4 border-l-amber-500">
            <span className="text-amber-400 text-xs font-bold uppercase tracking-wider block">Elevated Risk</span>
            <span className="text-3xl font-extrabold text-amber-500 mt-1 block">{elevatedCount}</span>
          </div>

          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-sm text-center border-l-4 border-l-teal-500">
            <span className="text-teal-400 text-xs font-bold uppercase tracking-wider block">Monitored</span>
            <span className="text-3xl font-extrabold text-teal-500 mt-1 block">{monitoredCount}</span>
          </div>
        </section>

        {/* Filters and Table Section */}
        <section className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-xl">
          <div className="p-6 border-b border-slate-800 flex flex-col md:flex-row justify-between gap-4">
            <h2 className="text-lg font-bold text-slate-300">Discovered Crypto Assets</h2>
            
            {/* Filters */}
            <div className="flex flex-wrap gap-4">
              <div>
                <label className="text-slate-500 text-xs font-bold uppercase mr-2">Filter Risk:</label>
                <select
                  value={riskFilter}
                  onChange={(e) => setRiskFilter(e.target.value)}
                  className="bg-slate-950 border border-slate-800 text-slate-300 rounded-md px-3 py-1.5 text-xs focus:outline-none"
                >
                  <option value="All">All Tiers</option>
                  <option value="Critical">Critical</option>
                  <option value="Elevated">Elevated</option>
                  <option value="Monitored">Monitored</option>
                </select>
              </div>

              <div>
                <label className="text-slate-500 text-xs font-bold uppercase mr-2">Filter Type:</label>
                <select
                  value={typeFilter}
                  onChange={(e) => setTypeFilter(e.target.value)}
                  className="bg-slate-950 border border-slate-800 text-slate-300 rounded-md px-3 py-1.5 text-xs focus:outline-none"
                >
                  <option value="All">All Types</option>
                  <option value="algorithm">Algorithm</option>
                  <option value="library">Library</option>
                  <option value="key_size">Key Size</option>
                </select>
              </div>
            </div>
          </div>

          {/* Table */}
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm text-slate-300">
              <thead className="bg-slate-950 text-slate-500 text-xs uppercase font-bold border-b border-slate-850">
                <tr>
                  <th onClick={() => handleSort('file_path')} className="px-6 py-4 cursor-pointer hover:text-slate-200 transition-colors">
                    File {sortField === 'file_path' && (sortAscending ? '▲' : '▼')}
                  </th>
                  <th onClick={() => handleSort('line_number')} className="px-6 py-4 cursor-pointer hover:text-slate-200 transition-colors">
                    Line {sortField === 'line_number' && (sortAscending ? '▲' : '▼')}
                  </th>
                  <th onClick={() => handleSort('type')} className="px-6 py-4 cursor-pointer hover:text-slate-200 transition-colors">
                    Type {sortField === 'type' && (sortAscending ? '▲' : '▼')}
                  </th>
                  <th onClick={() => handleSort('algorithm')} className="px-6 py-4 cursor-pointer hover:text-slate-200 transition-colors">
                    Matched Value {sortField === 'algorithm' && (sortAscending ? '▲' : '▼')}
                  </th>
                  <th onClick={() => handleSort('risk_tier')} className="px-6 py-4 cursor-pointer hover:text-slate-200 transition-colors">
                    Risk Tier {sortField === 'risk_tier' && (sortAscending ? '▲' : '▼')}
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-850">
                {sortedArtefacts.map((art) => (
                  <tr key={art.id} className="hover:bg-slate-850/50 transition-colors">
                    <td className="px-6 py-4 font-medium max-w-xs truncate">
                      <Link href={`/scans/${scanId}/artefacts/${art.id}`} className="text-indigo-400 hover:text-indigo-300 block">
                        {art.file_path}
                      </Link>
                    </td>
                    <td className="px-6 py-4 font-mono">{art.line_number}</td>
                    <td className="px-6 py-4">
                      <span className="px-2 py-0.5 bg-slate-800 text-slate-400 rounded text-xs">
                        {art.type}
                      </span>
                    </td>
                    <td className="px-6 py-4 font-semibold text-slate-200 font-mono">
                      {art.type === 'key_size' ? `${art.key_size} bits` : (art.algorithm || 'N/A')}
                    </td>
                    <td className="px-6 py-4">
                      <span className={`px-2.5 py-1 rounded-full text-xs font-bold ${
                        art.risk_tier === 'Critical' ? 'bg-red-950/80 text-red-400 border border-red-800' :
                        art.risk_tier === 'Elevated' ? 'bg-amber-950/80 text-amber-400 border border-amber-800' :
                        'bg-teal-950/80 text-teal-400 border border-teal-800'
                      }`}>
                        {art.risk_tier}
                      </span>
                    </td>
                  </tr>
                ))}
                {sortedArtefacts.length === 0 && (
                  <tr>
                    <td colSpan={5} className="px-6 py-12 text-center text-slate-500">
                      No matching cryptographic assets found in this scan directory.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </div>
  );
}
