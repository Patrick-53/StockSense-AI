'use client';

import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { 
  ShoppingCart, 
  CheckCircle, 
  XCircle, 
  AlertTriangle, 
  RefreshCw, 
  Terminal, 
  Activity, 
  DollarSign, 
  Package, 
  Calendar,
  ChevronRight
} from 'lucide-react';

// API Client
const API_URL = 'http://127.0.0.1:8000/api';

interface LogMessage {
  id: number;
  text: string;
  type: 'info' | 'success' | 'warning' | 'error';
  timestamp: string;
}

export default function Dashboard() {
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState<'queue' | 'history'>('queue');
  const [pos, setPos] = useState<any[]>([]);
  const [history, setHistory] = useState<any[]>([]);
  const [stats, setStats] = useState({ total_pos: 0, total_value: 0 });
  const [logs, setLogs] = useState<LogMessage[]>([]);
  const logsEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    fetchPOs();
    fetchHistory();
    addLog("System initialized. Connected to InventoryDB.", 'info');
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [logs]);

  const scrollToBottom = () => {
    logsEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  const addLog = (text: string, type: 'info' | 'success' | 'warning' | 'error' = 'info') => {
    setLogs(prev => [...prev, {
      id: Date.now(),
      text,
      type,
      timestamp: new Date().toLocaleTimeString()
    }]);
  };

  const fetchPOs = async () => {
    console.log("Fetching POs from:", `${API_URL}/pending-approvals`);
    try {
      const res = await axios.get(`${API_URL}/pending-approvals`);
      console.log("Response data:", res.data);
      setPos(res.data);
      calculateStats(res.data);
    } catch (err) {
      console.error("Failed to fetch POs", err);
      addLog("Failed to fetch pending approvals.", 'error');
    }
  };

  const fetchHistory = async () => {
    try {
      const res = await axios.get(`${API_URL}/po-history`);
      setHistory(res.data);
    } catch (err) {
      console.error("Failed to fetch history", err);
    }
  };

  const calculateStats = (data: any[]) => {
    const total = data.reduce((acc, curr) => acc + (curr.total_cost || 0), 0);
    setStats({
      total_pos: data.length,
      total_value: total
    });
  };

  const runAnalysis = async () => {
    setLoading(true);
    setLogs([]); // Clear previous logs
    addLog("Starting AI Analysis Sequence...", 'info');
    
    // Simulate steps for better UX (since backend is fast/blocking)
    setTimeout(() => addLog("Fetching Sales History (last 365 days)...", 'info'), 500);
    setTimeout(() => addLog("Initializing XGBoost Forecasting Model...", 'info'), 1200);
    setTimeout(() => addLog("Predicting stockouts for all SKUs...", 'info'), 2000);

    try {
      const res = await axios.post(`${API_URL}/run-predictions`);
      
      // Handle the response
      setTimeout(() => {
        addLog("Analysis Complete.", 'success');
        if (res.data.details) {
          res.data.details.forEach((detail: string, index: number) => {
            setTimeout(() => {
               // Colorize details based on content
               const type = detail.includes("Drafted") ? 'success' : (detail.includes("Skipped") ? 'warning' : 'info');
               addLog(`> ${detail}`, type);
            }, index * 200);
          });
        }
        addLog(`Summary: ${res.data.message}`, 'success');
        fetchPOs(); // Refresh list
        setLoading(false);
      }, 3000); // Wait for the "fake" logs to finish visually
      
    } catch (err) {
      addLog("Analysis failed. Backend error.", 'error');
      setLoading(false);
    }
  };

  const approvePO = async (id: number) => {
    addLog(`Approving PO #${id}...`, 'info');
    try {
      const res = await axios.post(`${API_URL}/approve-po/${id}`);
      addLog(`PO #${id} Approved. Email sent via Resend.`, 'success');
      fetchPOs(); 
      fetchHistory();
    } catch (err) {
      addLog(`Failed to approve PO #${id}.`, 'error');
    }
  };

  const rejectPO = async (id: number) => {
    if (!confirm("Are you sure you want to reject this PO?")) return;
    try {
      await axios.delete(`${API_URL}/reject-po/${id}`);
      addLog(`PO #${id} Rejected and removed.`, 'warning');
      fetchPOs(); 
    } catch (err) {
      addLog(`Failed to reject PO #${id}.`, 'error');
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 font-sans">
      {/* Header */}
      <header className="bg-white border-b border-slate-200 sticky top-0 z-20 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="bg-indigo-600 p-2 rounded-lg shadow-sm">
              <ShoppingCart className="text-white w-5 h-5" />
            </div>
            <div>
              <h1 className="text-xl font-bold tracking-tight text-slate-800">AutoProcure AI</h1>
              <p className="text-xs text-slate-500 font-medium">Inventory Intelligence System</p>
            </div>
          </div>
          <div className="flex items-center gap-4">
             <div className="hidden md:flex items-center gap-2 text-sm text-slate-500 bg-slate-100 px-3 py-1.5 rounded-full">
                <div className="w-2 h-2 bg-emerald-500 rounded-full animate-pulse"></div>
                System Online
             </div>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
        
        {/* Top Section: Metrics & Action */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          
          {/* Metrics Column */}
          <div className="space-y-4">
             <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm flex items-center justify-between transition-all hover:shadow-md">
                <div>
                  <p className="text-sm font-semibold text-slate-500 uppercase tracking-wide">Pending Orders</p>
                  <p className="text-4xl font-extrabold text-indigo-600 mt-2">{stats.total_pos}</p>
                </div>
                <div className="p-3 bg-indigo-50 text-indigo-600 rounded-full">
                  <Package className="w-8 h-8" />
                </div>
             </div>

             <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm flex items-center justify-between transition-all hover:shadow-md">
                <div>
                  <p className="text-sm font-semibold text-slate-500 uppercase tracking-wide">Capital Required</p>
                  <p className="text-4xl font-extrabold text-emerald-600 mt-2">
                    ${stats.total_value.toLocaleString(undefined, { minimumFractionDigits: 0, maximumFractionDigits: 0 })}
                  </p>
                </div>
                <div className="p-3 bg-emerald-50 text-emerald-600 rounded-full">
                  <DollarSign className="w-8 h-8" />
                </div>
             </div>
          </div>

          {/* Terminal / Activity Log Column (Spans 2 columns on large screens) */}
          <div className="lg:col-span-2 flex flex-col h-full">
            <div className="bg-slate-900 rounded-xl shadow-lg border border-slate-700 overflow-hidden flex flex-col flex-grow min-h-[300px]">
              {/* Terminal Header */}
              <div className="bg-slate-800 px-4 py-2 flex items-center justify-between border-b border-slate-700">
                <div className="flex items-center gap-2">
                  <Terminal className="w-4 h-4 text-slate-400" />
                  <span className="text-xs font-mono text-slate-300">Agent Terminal Output</span>
                </div>
                <button 
                  onClick={runAnalysis}
                  disabled={loading}
                  className={`flex items-center gap-2 px-3 py-1 rounded text-xs font-bold uppercase tracking-wider transition-all ${
                    loading 
                      ? 'bg-slate-700 text-slate-500 cursor-not-allowed' 
                      : 'bg-indigo-500 text-white hover:bg-indigo-400 shadow-[0_0_15px_rgba(99,102,241,0.5)]'
                  }`}
                >
                  <RefreshCw className={`w-3 h-3 ${loading ? 'animate-spin' : ''}`} />
                  {loading ? 'Processing...' : 'Run Analysis'}
                </button>
              </div>

              {/* Terminal Body */}
              <div className="flex-grow p-4 font-mono text-sm overflow-y-auto max-h-[250px] space-y-2 scrollbar-thin scrollbar-thumb-slate-700 scrollbar-track-slate-900">
                {logs.length === 0 && (
                  <div className="text-slate-600 italic">System ready. Waiting for command...</div>
                )}
                {logs.map((log) => (
                  <div key={log.id} className="flex gap-2 animate-fadeIn">
                    <span className="text-slate-500 text-xs shrink-0">[{log.timestamp}]</span>
                    <span className={`break-all ${
                      log.type === 'error' ? 'text-red-400' :
                      log.type === 'warning' ? 'text-amber-400' :
                      log.type === 'success' ? 'text-emerald-400' :
                      'text-slate-300'
                    }`}>
                      {log.text}
                    </span>
                  </div>
                ))}
                {loading && (
                   <div className="flex gap-2">
                     <span className="text-slate-500 text-xs">[{new Date().toLocaleTimeString()}]</span>
                     <span className="text-indigo-400 animate-pulse">_ Processing data stream...</span>
                   </div>
                )}
                <div ref={logsEndRef} />
              </div>
            </div>
          </div>
        </div>

        {/* PO Feed Section */}
        <div>
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-xl font-bold text-slate-800 flex items-center gap-2">
              <Activity className="w-5 h-5 text-indigo-600" />
              {activeTab === 'queue' ? 'Decision Queue' : 'Dispatch History'}
            </h2>
            <div className="flex bg-slate-200 p-1 rounded-lg">
              <button 
                onClick={() => setActiveTab('queue')}
                className={`px-4 py-1.5 text-sm font-semibold rounded-md transition-all ${activeTab === 'queue' ? 'bg-white text-indigo-600 shadow-sm' : 'text-slate-600 hover:text-slate-800'}`}
              >
                Active Queue ({pos.length})
              </button>
              <button 
                onClick={() => setActiveTab('history')}
                className={`px-4 py-1.5 text-sm font-semibold rounded-md transition-all ${activeTab === 'history' ? 'bg-white text-indigo-600 shadow-sm' : 'text-slate-600 hover:text-slate-800'}`}
              >
                Sent History ({history.length})
              </button>
            </div>
          </div>
        
          {activeTab === 'queue' ? (
            pos.length === 0 ? (
              <div className="text-center py-20 bg-white rounded-xl border border-dashed border-slate-300">
                <CheckCircle className="w-16 h-16 text-slate-200 mx-auto mb-4" />
                <p className="text-slate-500 font-medium">All caught up! No inventory risks detected.</p>
                <button onClick={runAnalysis} className="mt-4 text-indigo-600 hover:text-indigo-800 text-sm font-semibold">
                  Run analysis to double check
                </button>
              </div>
            ) : (
              <div className="grid grid-cols-1 gap-6">
                {pos.map((po) => (
                  <div key={po.id} className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden hover:shadow-lg transition-all duration-300 group">
                    
                    {/* Card Header */}
                    <div className="p-6 border-b border-slate-100 flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
                      <div className="flex items-center gap-4">
                        <div className="w-12 h-12 bg-indigo-50 rounded-lg flex items-center justify-center text-indigo-600 font-bold text-xl">
                          {po.sku.substring(0, 2)}
                        </div>
                        <div>
                          <h3 className="text-lg font-bold text-slate-900 group-hover:text-indigo-600 transition-colors">{po.product_name}</h3>
                          <div className="flex items-center gap-2 text-sm text-slate-500">
                             <span className="font-mono bg-slate-100 px-1.5 py-0.5 rounded text-xs">{po.sku}</span>
                             <span>•</span>
                             <span>{po.supplier}</span>
                          </div>
                        </div>
                      </div>
                      
                      <div className="flex items-center gap-8">
                         <div className="text-right">
                           <p className="text-xs text-slate-400 uppercase font-semibold">Quantity</p>
                           <p className="font-bold text-slate-700">{po.recommended_qty} units</p>
                         </div>
                         <div className="text-right">
                           <p className="text-xs text-slate-400 uppercase font-semibold">Est. Cost</p>
                           <p className="font-bold text-slate-900 text-xl">${(po.total_cost || 0).toLocaleString()}</p>
                         </div>
                      </div>
                    </div>

                    {/* Card Body (Email Draft) */}
                    <div className="p-6 bg-slate-50">
                      <div className="bg-white border border-slate-200 rounded-lg p-5 shadow-sm relative">
                         <div className="absolute top-0 left-0 w-1 h-full bg-indigo-500 rounded-l-lg"></div>
                         <div className="mb-3 border-b border-slate-100 pb-2">
                            <p className="text-xs text-slate-400 font-semibold uppercase mb-1">Subject</p>
                            <p className="text-sm font-medium text-slate-800">{po.email_subject}</p>
                         </div>
                         <div>
                            <p className="text-xs text-slate-400 font-semibold uppercase mb-1">Message Body</p>
                            <p className="text-sm text-slate-600 whitespace-pre-wrap font-mono leading-relaxed">{po.email_body}</p>
                         </div>
                      </div>
                    </div>

                    {/* Card Actions */}
                    <div className="px-6 py-4 bg-white border-t border-slate-100 flex justify-end gap-3">
                      <button 
                        onClick={() => rejectPO(po.id)}
                        className="px-4 py-2 text-sm font-medium text-slate-600 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors flex items-center gap-2"
                      >
                        <XCircle className="w-4 h-4" />
                        Discard Draft
                      </button>
                      <button 
                        onClick={() => approvePO(po.id)}
                        className="px-6 py-2 text-sm font-bold text-white bg-indigo-600 hover:bg-indigo-700 rounded-lg shadow-md hover:shadow-lg transition-all flex items-center gap-2 transform active:scale-95"
                      >
                        <CheckCircle className="w-4 h-4" />
                        Approve & Dispatch
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )
          ) : (
            /* History View */
            history.length === 0 ? (
              <div className="text-center py-20 bg-white rounded-xl border border-dashed border-slate-300">
                <Calendar className="w-16 h-16 text-slate-200 mx-auto mb-4" />
                <p className="text-slate-500 font-medium">No order history yet.</p>
              </div>
            ) : (
              <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
                <table className="w-full text-left border-collapse">
                  <thead className="bg-slate-50 border-b border-slate-200">
                    <tr>
                      <th className="px-6 py-4 text-xs font-bold text-slate-500 uppercase tracking-wider">Date Sent</th>
                      <th className="px-6 py-4 text-xs font-bold text-slate-500 uppercase tracking-wider">Product / SKU</th>
                      <th className="px-6 py-4 text-xs font-bold text-slate-500 uppercase tracking-wider">Supplier</th>
                      <th className="px-6 py-4 text-xs font-bold text-slate-500 uppercase tracking-wider text-right">Quantity</th>
                      <th className="px-6 py-4 text-xs font-bold text-slate-500 uppercase tracking-wider text-right">Total Cost</th>
                      <th className="px-6 py-4 text-xs font-bold text-slate-500 uppercase tracking-wider text-center">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y border-slate-100">
                    {history.map((h) => (
                      <tr key={h.id} className="hover:bg-slate-50 transition-colors">
                        <td className="px-6 py-4 text-sm text-slate-600 whitespace-nowrap">
                          {new Date(h.created_at).toLocaleDateString()}
                        </td>
                        <td className="px-6 py-4">
                          <p className="text-sm font-bold text-slate-900">{h.product_name}</p>
                          <p className="text-xs font-mono text-slate-500">{h.sku}</p>
                        </td>
                        <td className="px-6 py-4 text-sm text-slate-700">{h.supplier}</td>
                        <td className="px-6 py-4 text-sm text-slate-700 text-right font-medium">{h.recommended_qty}</td>
                        <td className="px-6 py-4 text-sm text-slate-900 text-right font-bold">${h.total_cost.toLocaleString()}</td>
                        <td className="px-6 py-4 text-center">
                          <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-emerald-100 text-emerald-800">
                            {h.status}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )
          )}
        </div>
      </main>
    </div>
  );
}
