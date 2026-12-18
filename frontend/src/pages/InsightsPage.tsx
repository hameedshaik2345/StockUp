import React, { useCallback, useEffect, useState } from 'react';
import { Sparkles, Send, Database } from 'lucide-react';
import { api } from '../services/api';
import { useDemo } from '../context/DemoContext';
import { BusinessInsight } from '../types';
import { ErrorBanner, SkeletonCard } from '../components/UI';

const SAMPLE_QUESTIONS = [
  'Which products are selling fastest?',
  'Which items may run out next week?',
  'What products are overstocked?',
  'How did my sales change this month?',
  'Which supplier increased product prices?',
  'Which products are nearing expiry?',
];

export const InsightsPage: React.FC = () => {
  const { storeId } = useDemo();

  const [insights, setInsights] = useState<BusinessInsight[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [question, setQuestion] = useState('');
  const [querying, setQuerying] = useState(false);
  const [queryResult, setQueryResult] = useState<{
    intent: string;
    answer: string;
    records: Array<Record<string, any>>;
  } | null>(null);

  const loadInsights = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get(`/insights/${storeId}`);
      setInsights(res.data.insights);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to load business insights.');
    } finally {
      setLoading(false);
    }
  }, [storeId]);

  useEffect(() => {
    loadInsights();
  }, [loadInsights]);

  const runQuery = async (qText: string) => {
    const trimmed = qText.trim();
    if (!trimmed) return;
    setQuestion(trimmed);
    setQuerying(true);
    try {
      const res = await api.post('/insights/query', { store_id: storeId, question: trimmed });
      setQueryResult(res.data);
    } catch {
      setQueryResult({
        intent: 'error',
        answer: 'Could not evaluate query against store database.',
        records: [],
      });
    } finally {
      setQuerying(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-[#102A43]">AI Business Insights & Natural-Language Query</h1>
        <p className="text-xs text-slate-500 mt-0.5">
          Ask plain-English questions backed by SQLite queries — works offline without external
          LLM API keys.
        </p>
      </div>

      {/* Local Natural Language Query Box */}
      <div className="bg-white rounded-xl border border-slate-200/80 p-5 shadow-sm space-y-4">
        <div className="flex items-center gap-2 text-xs font-bold text-[#102A43]">
          <Database className="w-4 h-4 text-[#176BCA]" />
          Ask StockUp Local Query Engine
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            runQuery(question);
          }}
          className="flex flex-col sm:flex-row gap-2.5"
        >
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask a question about sales, stock-outs, supplier price hikes, or expiry..."
            className="flex-1 border border-slate-300 rounded-xl px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#176BCA]"
          />
          <button
            type="submit"
            disabled={querying}
            className="inline-flex items-center justify-center gap-2 bg-[#176BCA] hover:bg-[#1359A8] text-white text-xs font-semibold px-5 py-2.5 rounded-xl transition disabled:opacity-60"
          >
            <Send className="w-4 h-4" />
            {querying ? 'Querying...' : 'Ask Insights'}
          </button>
        </form>

        <div className="flex flex-wrap gap-2">
          {SAMPLE_QUESTIONS.map((sq) => (
            <button
              key={sq}
              onClick={() => runQuery(sq)}
              className="text-xs px-3 py-1.5 rounded-full bg-[#F6F8FC] hover:bg-blue-50 border border-slate-200 text-slate-700 hover:text-[#176BCA] transition"
            >
              {sq}
            </button>
          ))}
        </div>

        {queryResult && (
          <div className="rounded-xl bg-[#F6F8FC] border border-slate-200 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-bold uppercase tracking-wide text-[#008F83]">
                Intent: {queryResult.intent.replace(/_/g, ' ')}
              </span>
            </div>
            <p className="text-sm font-medium text-[#102A43] leading-relaxed">
              {queryResult.answer}
            </p>
            {queryResult.records.length > 0 && (
              <div className="overflow-x-auto bg-white rounded-lg border border-slate-200">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
                    <tr>
                      {Object.keys(queryResult.records[0]).map((col) => (
                        <th key={col} className="p-2.5 font-semibold capitalize">
                          {col.replace(/_/g, ' ')}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {queryResult.records.map((rec, rIdx) => (
                      <tr key={rIdx}>
                        {Object.values(rec).map((val, cIdx) => (
                          <td key={cIdx} className="p-2.5 text-slate-700">
                            {String(val)}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
      </div>

      {error && <ErrorBanner message={error} onRetry={loadInsights} />}

      {loading ? (
        <div className="grid md:grid-cols-2 gap-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <SkeletonCard key={i} />
          ))}
        </div>
      ) : (
        <div className="grid md:grid-cols-2 gap-4">
          {insights.map((ins) => {
            const border =
              ins.severity === 'critical'
                ? 'border-l-4 border-l-red-500'
                : ins.severity === 'warning'
                ? 'border-l-4 border-l-amber-500'
                : ins.severity === 'positive'
                ? 'border-l-4 border-l-emerald-500'
                : 'border-l-4 border-l-[#176BCA]';
            return (
              <div
                key={ins.id}
                className={`bg-white rounded-xl border border-slate-200/80 p-5 shadow-sm ${border}`}
              >
                <div className="flex items-center justify-between gap-2 mb-2">
                  <span className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wide text-slate-500">
                    <Sparkles className="w-3.5 h-3.5 text-[#008F83]" />
                    {ins.type}
                  </span>
                  <span className="text-xs font-bold text-[#102A43] bg-slate-100 px-2.5 py-0.5 rounded-full">
                    {ins.metric}
                  </span>
                </div>
                <h3 className="text-sm font-bold text-[#102A43]">{ins.title}</h3>
                <p className="text-xs text-slate-600 mt-1.5 leading-relaxed">{ins.detail}</p>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
