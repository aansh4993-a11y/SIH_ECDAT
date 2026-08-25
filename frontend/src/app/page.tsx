'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';

interface HealthData {
  status: string;
  service: string;
  database: string;
}

export default function Home() {
  const [health, setHealth] = useState<HealthData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const apiUrl = (process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000').replace(/\/$/, '');

  useEffect(() => {
    fetch(`${apiUrl}/api/health`)
      .then((res) => {
        if (!res.ok) {
          throw new Error(`HTTP status: ${res.status}`);
        }
        return res.json();
      })
      .then((data: HealthData) => {
        setHealth(data);
        setLoading(false);
      })
      .catch((err) => {
        console.error('Failed to fetch backend health status:', err);
        setError(err.message || 'Failed to connect to backend');
        setLoading(false);
      });
  }, [apiUrl]);

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100 flex flex-col items-center justify-center p-6 md:p-12">
      <div className="max-w-4xl w-full text-center space-y-8">
        
        {/* Hero Section */}
        <header className="space-y-4">
          <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full border border-indigo-500/30 bg-indigo-950/40 text-indigo-400 text-xs font-semibold uppercase tracking-wider">
            <span>Production Ready</span>
          </div>
          <h1 className="text-4xl md:text-6xl font-extrabold tracking-tight bg-gradient-to-r from-indigo-400 via-purple-400 to-pink-400 bg-clip-text text-transparent">
            ECDAT
          </h1>
          <p className="text-lg md:text-xl font-medium text-slate-300">
            Enterprise Cryptographic Discovery & Analysis Tool
          </p>
          <p className="text-slate-500 text-sm md:text-base max-w-2xl mx-auto leading-relaxed">
            Continuously discover, catalogue, and analyze cryptographic dependencies across enterprise repositories. 
            Evaluate quantum threat windows dynamically using Mosca's inequality risk mathematics.
          </p>
        </header>

        {/* Action Buttons */}
        <div className="flex flex-col sm:flex-row items-center justify-center gap-4 pt-4">
          <Link 
            href="/scans/new" 
            className="w-full sm:w-auto px-8 py-4 bg-indigo-600 hover:bg-indigo-500 text-white font-bold rounded-xl transition-all shadow-lg shadow-indigo-600/10 hover:shadow-indigo-500/20 transform hover:-translate-y-0.5 text-center"
          >
            Start New Scan
          </Link>
          <a 
            href={`${apiUrl}/docs`} 
            target="_blank" 
            rel="noreferrer" 
            className="w-full sm:w-auto px-8 py-4 bg-slate-900 hover:bg-slate-800 border border-slate-800 hover:border-slate-700 text-slate-200 font-semibold rounded-xl transition-all text-center"
          >
            View API Docs
          </a>
        </div>

        {/* Feature Grid */}
        <section className="grid grid-cols-1 md:grid-cols-3 gap-6 pt-8 text-left">
          <div className="bg-slate-900 border border-slate-800 p-6 rounded-2xl shadow-sm space-y-2">
            <div className="text-indigo-400 font-bold text-lg">Precise AST Detection</div>
            <p className="text-slate-400 text-xs leading-relaxed">
              Analyzes Python files by walking AST syntax trees to map cryptographic calls, preventing false positives in code comments or string constants.
            </p>
          </div>

          <div className="bg-slate-900 border border-slate-800 p-6 rounded-2xl shadow-sm space-y-2">
            <div className="text-purple-400 font-bold text-lg">Mosca Timeline Scoring</div>
            <p className="text-slate-400 text-xs leading-relaxed">
              Quantifies vulnerability severity dynamically by measuring cryptoperiod lifetimes (\(X\)) and migration paths (\(Y\)) against Q-day horizons (\(Z\)).
            </p>
          </div>

          <div className="bg-slate-900 border border-slate-800 p-6 rounded-2xl shadow-sm space-y-2">
            <div className="text-pink-400 font-bold text-lg">NIST PQC Alternatives</div>
            <p className="text-slate-400 text-xs leading-relaxed">
              Maps legacy vulnerabilities directly to NIST-approved post-quantum cryptography algorithms (ML-KEM/Kyber, ML-DSA/Dilithium) with actionable rationales.
            </p>
          </div>
        </section>

        {/* Diagnostics Card */}
        <section className="bg-slate-900 border border-slate-800 rounded-2xl p-6 max-w-xl mx-auto shadow-md text-left space-y-4">
          <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider border-b border-slate-800 pb-3">
            System Diagnostics
          </h2>
          
          {loading && (
            <div className="flex items-center text-slate-400 text-sm py-2">
              <svg className="animate-spin h-4 w-4 mr-3 border-2 border-indigo-500 border-t-transparent rounded-full" viewBox="0 0 24 24"></svg>
              Verifying backend API connection...
            </div>
          )}

          {error && (
            <div className="bg-red-950/40 border border-red-900/60 text-red-300 p-4 rounded-xl space-y-2 text-sm">
              <p className="font-semibold">Diagnostics Connection Failure</p>
              <p className="text-slate-400 text-xs leading-relaxed">
                Could not connect to the ECDAT backend API. Ensure the backend FastAPI service is running and configured at {apiUrl}.
              </p>
            </div>
          )}

          {health && (
            <div className="space-y-4 text-sm">
              <div className="flex items-center space-x-2 text-emerald-400">
                <span className="h-2 w-2 bg-emerald-500 rounded-full inline-block animate-pulse"></span>
                <span className="font-semibold">Backend Connection Established</span>
              </div>
              
              <div className="grid grid-cols-2 gap-4 text-xs mt-2 border-t border-slate-850 pt-3 text-slate-400">
                <div>
                  <span className="text-slate-500 block">Service Name</span>
                  <span className="text-slate-300 font-semibold">{health.service}</span>
                </div>
                <div>
                  <span className="text-slate-500 block">API Status</span>
                  <span className="text-emerald-400 font-bold uppercase tracking-wider">{health.status}</span>
                </div>
                <div className="col-span-2">
                  <span className="text-slate-500 block">Database Provider</span>
                  <span className="text-slate-300 font-semibold">Postgres / SQLite Development Context ({health.database})</span>
                </div>
              </div>
            </div>
          )}
        </section>
      </div>
    </main>
  );
}
