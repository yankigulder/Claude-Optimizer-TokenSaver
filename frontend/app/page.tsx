"use client";

import { useState, useRef } from "react";

const API = "http://localhost:8000";

// ── Types ─────────────────────────────────────────────────────────────────────

interface OptimizeResult {
  original: string;
  original_tokens: number;
  optimized: string;
  optimized_tokens: number;
  saved: number;
  percent: number;
}

interface FileDesc {
  path: string;
  description: string;
}

// ── Helpers ───────────────────────────────────────────────────────────────────

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);
  function handleCopy() {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }
  return (
    <button
      onClick={handleCopy}
      className="px-4 py-1.5 rounded-lg border border-emerald-700/50 text-xs text-emerald-400 hover:bg-emerald-900/30 transition-all min-w-[80px] text-center"
    >
      {copied ? "✓ Kopyalandı" : "Kopyala"}
    </button>
  );
}

// ── Prompt Optimizer ──────────────────────────────────────────────────────────

function PromptOptimizer() {
  const [prompt, setPrompt] = useState("");
  const [result, setResult] = useState<OptimizeResult | null>(null);
  const [editedOptimized, setEditedOptimized] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleOptimize() {
    if (!prompt.trim()) { setError("Prompt boş olamaz."); return; }
    setError("");
    setResult(null);
    setLoading(true);
    try {
      const res = await fetch(`${API}/optimize`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt }),
      });
      if (!res.ok) {
        const data = await res.json();
        throw new Error(data.detail ?? "Bir hata oluştu");
      }
      const data = await res.json();
      setResult(data);
      setEditedOptimized(data.optimized);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Bilinmeyen hata");
    } finally {
      setLoading(false);
    }
  }


  return (
    <section className="rounded-2xl bg-gray-900 border border-gray-800 p-6 space-y-4">
      <div>
        <h2 className="text-lg font-semibold">Prompt Optimizer</h2>
        <p className="text-sm text-gray-500 mt-0.5">Türkçe çeviri + minifikasyon + LLMLingua</p>
      </div>

      {/* Input */}
      <div className="relative">
        <textarea
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          rows={4}
          placeholder="Promptunuzu yazın..."
          className="w-full rounded-xl bg-gray-800/60 border border-gray-700 p-4 pr-28 text-sm leading-relaxed resize-none focus:outline-none focus:border-emerald-500/60 focus:bg-gray-800 transition-all placeholder:text-gray-600"
        />
        <button
          onClick={handleOptimize}
          disabled={loading || !prompt.trim()}
          className="absolute bottom-3 right-3 px-4 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-40 disabled:cursor-not-allowed text-xs font-semibold transition-all"
        >
          {loading ? "..." : "Optimize Et"}
        </button>
      </div>

      {error && <p className="text-red-400 text-xs">{error}</p>}

      {/* Sonuç */}
      {result && (
        <div className="space-y-3">
          {/* Kartlar */}
          <div className="grid grid-cols-2 gap-3">
            <div className="rounded-xl border border-gray-700/60 p-4 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs text-gray-500 uppercase tracking-wider">Orijinal</span>
                <span className="text-xs font-mono text-gray-400 bg-gray-700/60 rounded px-2 py-0.5">{result.original_tokens} token</span>
              </div>
              <p className="text-sm text-gray-300 leading-relaxed">{result.original}</p>
            </div>

            <div className="rounded-xl border border-emerald-800/60 bg-emerald-950/20 p-4 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs text-emerald-500 uppercase tracking-wider">Optimize</span>
                <span className="text-xs font-mono text-emerald-400 bg-emerald-900/40 rounded px-2 py-0.5">{result.optimized_tokens} token</span>
              </div>
              <textarea
                value={editedOptimized}
                onChange={(e) => setEditedOptimized(e.target.value)}
                rows={3}
                className="w-full bg-transparent text-sm text-gray-100 leading-relaxed resize-none focus:outline-none"
              />
            </div>
          </div>

          {/* Tasarruf bar */}
          <div className="rounded-xl bg-gradient-to-r from-emerald-950/40 to-gray-900 border border-emerald-800/40 px-5 py-3 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <span className="text-2xl font-bold text-emerald-400">{result.percent}%</span>
              <div>
                <p className="text-xs text-gray-400">token tasarruf</p>
                <p className="text-xs text-gray-600">
                  <span className="line-through">{result.original_tokens}</span>
                  {" → "}
                  <span className="text-emerald-400">{result.optimized_tokens}</span>
                </p>
              </div>
            </div>
            <CopyButton text={editedOptimized} />
          </div>
        </div>
      )}
    </section>
  );
}

// ── Auto Scanner ─────────────────────────────────────────────────────────────

function AutoScanner({ projectPath }: { projectPath: string }) {
  const [claudeMd, setClaudeMd] = useState("");
  const [fileCount, setFileCount] = useState(0);
  const [tokenEstimate, setTokenEstimate] = useState(0);
  const [estimatedSeconds, setEstimatedSeconds] = useState(0);
  const [elapsed, setElapsed] = useState(0);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [savedTo, setSavedTo] = useState("");
  const [error, setError] = useState("");
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  function startTimer() {
    setElapsed(0);
    timerRef.current = setInterval(() => setElapsed((e) => e + 1), 1000);
  }

  function stopTimer() {
    if (timerRef.current) clearInterval(timerRef.current);
  }

  function formatTime(s: number) {
    const m = Math.floor(s / 60);
    const sec = s % 60;
    return m > 0 ? `${m}dk ${sec}sn` : `${sec}sn`;
  }

  async function handleScan() {
    if (!projectPath.trim()) { setError("Önce proje klasörü girin."); return; }
    setError("");
    setClaudeMd("");
    setSavedTo("");
    setEstimatedSeconds(0);

    // Önce dosya sayısını al
    try {
      const countRes = await fetch(`${API}/count-files`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ project_path: projectPath }),
      });
      if (countRes.ok) {
        const countData = await countRes.json();
        setFileCount(countData.file_count);
        setEstimatedSeconds(countData.estimated_seconds);
      }
    } catch { /* devam et */ }

    setLoading(true);
    startTimer();
    try {
      const res = await fetch(`${API}/scan`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ project_path: projectPath }),
        signal: AbortSignal.timeout(600_000),
      });
      if (!res.ok) {
        const data = await res.json();
        throw new Error(data.detail ?? "Bir hata oluştu");
      }
      const data = await res.json();
      setClaudeMd(data.claude_md);
      setFileCount(data.file_count);
      setTokenEstimate(data.token_estimate);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Bilinmeyen hata");
    } finally {
      stopTimer();
      setLoading(false);
    }
  }

  async function handleSave() {
    setSaving(true);
    setSavedTo("");
    try {
      const res = await fetch(`${API}/save-claude-md`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ claude_md: claudeMd, project_path: projectPath }),
      });
      if (!res.ok) {
        const data = await res.json();
        throw new Error(data.detail ?? "Bir hata oluştu");
      }
      const data = await res.json();
      setSavedTo(data.saved_to);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Bilinmeyen hata");
    } finally {
      setSaving(false);
    }
  }

  return (
    <section className="rounded-2xl bg-gray-900 border border-gray-800 p-6">
      <h2 className="text-lg font-semibold mb-1">Otomatik CLAUDE.md</h2>
      <p className="text-sm text-gray-400 mb-4">
        Klasörü tara, Ollama ile analiz et, onayla ve kaydet.
      </p>

      {error && <p className="text-red-400 text-xs mb-3">{error}</p>}

      <button
        onClick={handleScan}
        disabled={loading || !projectPath.trim()}
        className="px-5 py-2 rounded-lg bg-orange-600 hover:bg-orange-500 disabled:opacity-50 text-sm font-medium transition-colors"
      >
        {loading ? "Analiz ediliyor (Ollama)..." : "Klasörü Tara"}
      </button>

      {loading && (
        <div className="mt-3 rounded-xl bg-gray-800 border border-gray-700 p-4 space-y-1">
          <p className="text-sm text-gray-300">
            Ollama analiz ediyor... <span className="font-mono text-white">{formatTime(elapsed)}</span>
          </p>
          {estimatedSeconds > 0 && (
            <p className="text-xs text-gray-500">
              Tahmini süre: {formatTime(estimatedSeconds)} —{" "}
              kalan: {formatTime(Math.max(0, estimatedSeconds - elapsed))}
            </p>
          )}
          {fileCount > 0 && (
            <p className="text-xs text-gray-500">{fileCount} dosya analiz edilecek</p>
          )}
        </div>
      )}

      {claudeMd && (
        <div className="mt-4 space-y-3">
          {/* İstatistikler */}
          <div className="flex gap-4 text-sm">
            <span className="text-gray-400">
              📁 <span className="text-white font-mono">{fileCount}</span> dosya
            </span>
            <span className="text-gray-400">
              📊 <span className="text-white font-mono">~{tokenEstimate}</span> token
            </span>
          </div>

          {/* Önizleme */}
          <pre className="whitespace-pre-wrap text-sm text-gray-100 bg-gray-800 border border-gray-700 rounded-lg p-4 font-mono max-h-96 overflow-y-auto">
            {claudeMd}
          </pre>

          {/* Onay */}
          <div className="flex gap-3 items-center flex-wrap">
            <button
              onClick={handleSave}
              disabled={saving}
              className="px-5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-sm font-medium transition-colors"
            >
              {saving ? "Kaydediliyor..." : "Onayla ve Kaydet"}
            </button>
            <button
              onClick={() => navigator.clipboard.writeText(claudeMd)}
              className="text-xs text-orange-400 hover:text-orange-300 underline"
            >
              Kopyala
            </button>
            {savedTo && (
              <span className="text-xs text-emerald-400">✅ Kaydedildi: {savedTo}</span>
            )}
          </div>
        </div>
      )}
    </section>
  );
}

// ── Page ──────────────────────────────────────────────────────────────────────

export default function Home() {
  const [projectPath, setProjectPath] = useState("");

  async function loadDirs() {
    try {
      const res = await fetch(`${API}/pick-folder`);
      if (!res.ok) return;
      const data = await res.json();
      setProjectPath(data.path);
      setShowDirs(false);
    } catch { /* ignore */ }
  }

  return (
    <main className="max-w-2xl mx-auto px-4 py-12 space-y-8">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Claude Optimizer</h1>
        <p className="text-gray-400 mt-1 text-sm">
          Claude Code kullanırken token tasarrufu sağlayın.
        </p>
      </div>

      {/* Proje Klasörü */}
      <section className="rounded-2xl bg-gray-900 border border-gray-800 p-6">
        <h2 className="text-lg font-semibold mb-1">Proje Klasörü</h2>
        <p className="text-xs text-gray-500 mb-3">
          Masaüstündeki klasörü seçin veya yolu yazın.
        </p>
        <div className="flex gap-2">
          <input
            type="text"
            value={projectPath}
            onChange={(e) => setProjectPath(e.target.value)}
            placeholder="/Users/kullanici/Desktop/projem"
            className="flex-1 rounded-lg bg-gray-800 border border-gray-700 px-3 py-2 text-sm font-mono focus:outline-none focus:border-violet-500"
          />
          <button
            onClick={loadDirs}
            className="px-3 py-2 rounded-lg bg-gray-800 border border-gray-700 text-xs text-gray-400 hover:text-white transition-colors whitespace-nowrap"
          >
            Gözat
          </button>
        </div>

      </section>

      <PromptOptimizer />
      <AutoScanner projectPath={projectPath} />
    </main>
  );
}
