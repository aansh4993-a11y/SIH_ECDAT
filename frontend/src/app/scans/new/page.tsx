'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';

export default function NewScan() {
  const router = useRouter();
  const [repoUrl, setRepoUrl] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [riskHorizon, setRiskHorizon] = useState('12.0');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);

    if (!repoUrl && !file) {
      setError('Please provide either a Git Repository URL or upload a ZIP file.');
      setSubmitting(false);
      return;
    }

    if (repoUrl && file) {
      setError('You cannot provide both a Git URL and a ZIP upload at the same time.');
      setSubmitting(false);
      return;
    }

    try {
      const formData = new FormData();
      if (repoUrl) {
        formData.append('repo_url', repoUrl);
      }
      if (file) {
        formData.append('file', file);
      }
      formData.append('risk_horizon_years', riskHorizon);

      const apiUrl = (process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000').replace(/\/$/, '');
      const response = await fetch(`${apiUrl}/api/scans/`, {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Failed to submit scan request');
      }

      const scan = await response.json();
      router.push(`/scans/${scan.id}`);
    } catch (err: any) {
      console.error(err);
      setError(err.message || 'An unexpected error occurred during submission.');
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex items-center justify-center p-6">
      <div className="w-full max-w-lg bg-slate-900 border border-slate-800 rounded-xl p-8 shadow-2xl">
        <header className="mb-8">
          <h1 className="text-2xl font-bold tracking-tight text-indigo-400">ECDAT — Submit Target Scan</h1>
          <p className="text-slate-400 text-sm mt-2">
            Discovers, categorizes, and scores cryptographic assets for quantum vulnerability.
          </p>
        </header>

        {error && (
          <div className="bg-red-950/50 border border-red-800 text-red-300 p-4 rounded-lg text-sm mb-6">
            <p className="font-semibold">Submission Error</p>
            <p className="mt-1">{error}</p>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-6">
          {/* Option A: Git Repo URL */}
          <div>
            <label className="block text-sm font-semibold text-slate-300 mb-2">Option 1: Git Repository URL</label>
            <input
              type="url"
              placeholder="https://github.com/org/repo.git"
              value={repoUrl}
              onChange={(e) => {
                setRepoUrl(e.target.value);
                if (e.target.value) setFile(null); // clear ZIP upload
              }}
              className="w-full bg-slate-950 border border-slate-800 rounded-lg px-4 py-2.5 text-slate-100 placeholder-slate-600 focus:outline-none focus:border-indigo-500 transition-colors"
            />
          </div>

          <div className="relative flex py-2 items-center">
            <div className="flex-grow border-t border-slate-800"></div>
            <span className="flex-shrink mx-4 text-slate-500 text-xs uppercase font-bold">OR</span>
            <div className="flex-grow border-t border-slate-800"></div>
          </div>

          {/* Option B: ZIP File Upload */}
          <div>
            <label className="block text-sm font-semibold text-slate-300 mb-2">Option 2: Upload Source Code ZIP</label>
            <input
              type="file"
              accept=".zip"
              onChange={(e) => {
                const selectedFile = e.target.files?.[0] || null;
                setFile(selectedFile);
                if (selectedFile) setRepoUrl(''); // clear Git URL
              }}
              className="w-full bg-slate-950 border border-slate-800 rounded-lg px-4 py-2.5 text-slate-300 text-sm file:mr-4 file:py-1 file:px-3 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-slate-800 file:text-slate-300 file:hover:bg-slate-700 transition-colors"
            />
          </div>

          {/* Parameters: Z Constant */}
          <div className="border-t border-slate-800 pt-6">
            <label className="block text-sm font-semibold text-slate-300 mb-2">
              Risk Horizon <span className="italic font-serif text-indigo-400">Z</span> (Years to Q-Day)
            </label>
            <input
              type="number"
              step="0.5"
              min="0.5"
              value={riskHorizon}
              onChange={(e) => setRiskHorizon(e.target.value)}
              className="w-full bg-slate-950 border border-slate-800 rounded-lg px-4 py-2.5 text-slate-100 focus:outline-none focus:border-indigo-500 transition-colors"
              required
            />
            <p className="text-slate-500 text-xs mt-2">
              Mosca's Inequality timeline parameter. Default is 12.0 years.
            </p>
          </div>

          {/* Submit Button */}
          <button
            type="submit"
            disabled={submitting}
            className="w-full bg-indigo-600 hover:bg-indigo-700 disabled:bg-indigo-800 text-white font-bold py-3 px-4 rounded-lg shadow transition-colors flex items-center justify-center space-x-2"
          >
            {submitting ? (
              <>
                <svg className="animate-spin h-5 w-5 text-white border-2 border-t-transparent rounded-full" viewBox="0 0 24 24"></svg>
                <span>Cloning & Queueing Scan...</span>
              </>
            ) : (
              <span>Start Security Scan</span>
            )}
          </button>
        </form>
      </div>
    </div>
  );
}
