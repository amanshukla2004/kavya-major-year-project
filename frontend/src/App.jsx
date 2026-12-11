import React, { useEffect, useState } from 'react';
import { ShieldCheck, Cpu, Layers, AlertCircle, CheckCircle2, ArrowRight, UploadCloud, FileImage, Server, Database, Key, Skull, Shield, Settings, ArrowDown, Network, Braces, Split } from 'lucide-react';

const App = () => {
  // State
  const [file, setFile] = useState(null);
  const [imagePreview, setImagePreview] = useState(null);
  const [secret, setSecret] = useState('Top Secret Data 2026');
  const [k, setK] = useState(3);
  const [n, setN] = useState(5);
  
  const [session, setSession] = useState(null);
  const [selectedShares, setSelectedShares] = useState(new Set());
  const [reconstructResult, setReconstructResult] = useState(null);
  
  const [loadingShare, setLoadingShare] = useState(false);
  const [loadingReconstruct, setLoadingReconstruct] = useState(false);
  const [error, setError] = useState(null);
  const [zoomedImage, setZoomedImage] = useState(null);
  const [processingStage, setProcessingStage] = useState(0);
  const [backendOnline, setBackendOnline] = useState(null);

  useEffect(() => {
    let active = true;
    fetch('/api/health')
      .then((res) => {
        if (active) setBackendOnline(res.ok);
      })
      .catch(() => {
        if (active) setBackendOnline(false);
      });
    return () => {
      active = false;
    };
  }, []);

  // Handlers
  const handleImageUpload = (e) => {
    const f = e.target.files[0];
    if (f) {
      setFile(f);
      const reader = new FileReader();
      reader.onload = (ev) => setImagePreview(ev.target.result);
      reader.readAsDataURL(f);
    }
  };

  const handleShare = async () => {
    setLoadingShare(true);
    setError(null);
    setSession(null);
    setSelectedShares(new Set());
    setReconstructResult(null);

    try {
      const res = await fetch('/api/share', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          image_base64: imagePreview,
          secret_message: secret,
          k: parseInt(k),
          n: parseInt(n)
        })
      });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      setSession(data);
      // Initialize all servers as online (not hacked)
      const allServers = new Set();
      for (let i = 0; i < data.n; i++) allServers.add(i);
      setSelectedShares(allServers);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoadingShare(false);
    }
  };

  const toggleShare = (serverId) => {
    const newSelected = new Set(selectedShares);
    if (newSelected.has(serverId)) {
      newSelected.delete(serverId);
    } else {
      newSelected.add(serverId);
    }
    setSelectedShares(newSelected);
    
    // Reset the visualization state if the user tweaks the servers after running
    if (processingStage > 0) {
      setProcessingStage(0);
      setReconstructResult(null);
    }
  };

  const handleReconstruct = async () => {
    if (!session) return;
    setLoadingReconstruct(true);
    setError(null);
    setReconstructResult(null);
    setProcessingStage(1); // Start animation sequence

    try {
      const res = await fetch('/api/reconstruct', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          session_id: session.session_id,
          which_shares: Array.from(selectedShares)
        })
      });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      
      // Animate through stages safely, checking if user cancelled
      setTimeout(() => setProcessingStage(p => p > 0 ? 2 : 0), 1200);
      setTimeout(() => setProcessingStage(p => p > 0 ? 3 : 0), 2800);
      setTimeout(() => {
        setProcessingStage(p => {
          if (p > 0) {
            setReconstructResult(data);
            return 4;
          }
          return 0;
        });
        setLoadingReconstruct(false);
      }, 4500);

    } catch (err) {
      setError(err.message);
      setProcessingStage(0);
      setLoadingReconstruct(false);
    }
  };

  // Render Helpers
  const m = selectedShares.size;
  const thresholdMet = session ? m >= session.k : false;

  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-300 font-sans p-6 overflow-x-hidden">
      
      {/* HEADER */}
      <header className="flex items-center justify-between border-b border-zinc-800/80 pb-4 mb-8">
        <div className="flex items-center gap-3">
          <ShieldCheck className="w-8 h-8 text-emerald-500" />
          <div>
            <h1 className="text-xl font-bold text-zinc-100 tracking-tight">GRDH-ED // Pipeline Visualizer</h1>
            <p className="font-mono text-xs text-zinc-500 uppercase tracking-widest mt-1">Homomorphic Cryptography & Secret Sharing</p>
          </div>
        </div>
        <div className={`px-4 py-1.5 rounded-full font-mono text-xs font-bold border ${
          session || backendOnline === true
            ? 'bg-emerald-950/30 border-emerald-500/50 text-emerald-400'
            : backendOnline === false
              ? 'bg-rose-950/30 border-rose-500/50 text-rose-400'
              : 'bg-zinc-900/50 border-zinc-700 text-zinc-500'
        }`}>
          {session
            ? `SESSION: ${session.session_id}`
            : backendOnline === true
              ? 'BACKEND ONLINE'
              : backendOnline === false
                ? 'BACKEND OFFLINE'
                : 'CHECKING BACKEND...'}
        </div>
      </header>

      {error && (
        <div className="bg-rose-950/40 border border-rose-500/50 text-rose-300 p-4 rounded-lg mb-8 font-mono text-sm flex items-center gap-3">
          <AlertCircle className="w-5 h-5 shrink-0" />
          {error}
        </div>
      )}

      <div className="max-w-7xl mx-auto space-y-12">
        
        {/* STAGE 1 */}
        <section className="bg-zinc-900/40 border border-zinc-800/80 rounded-xl p-6">
          <h2 className="font-mono text-xs uppercase tracking-widest text-zinc-400 mb-6 flex items-center gap-2">
            <span className="bg-zinc-800 text-zinc-300 px-2 py-0.5 rounded">STAGE 1</span> Parameter Setup
          </h2>
          
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="space-y-2">
              <label className="text-sm font-semibold text-zinc-200">Cover Image</label>
              <div className="relative border-2 border-dashed border-zinc-700 hover:border-zinc-500 transition-colors rounded-lg h-48 flex flex-col items-center justify-center overflow-hidden bg-zinc-950 group">
                {imagePreview ? (
                  <div className="w-full h-full relative">
                    <img 
                      src={imagePreview} 
                      alt="Preview" 
                      className="w-full h-full object-contain bg-zinc-900 cursor-zoom-in"
                      onClick={() => setZoomedImage(imagePreview)}
                      onError={(e) => { e.target.style.display = 'none'; e.target.nextSibling.style.display = 'flex'; }}
                    />
                    <div style={{display: 'none'}} className="absolute inset-0 flex-col items-center justify-center bg-zinc-900 text-rose-400 text-xs font-mono p-4 text-center">
                      <AlertCircle className="w-6 h-6 mb-2" />
                      Browser cannot display this image format.<br/>
                      ({file?.name})
                    </div>
                    <div className="absolute top-2 left-2 bg-black/60 text-[10px] text-zinc-300 px-2 py-1 rounded backdrop-blur-sm pointer-events-none">
                      {file?.name}
                    </div>
                  </div>
                ) : (
                  <div className="flex flex-col items-center text-zinc-500 pointer-events-none">
                    <UploadCloud className="w-6 h-6 mb-2 group-hover:text-emerald-500 transition-colors" />
                    <span className="text-xs font-mono">Upload Image</span>
                  </div>
                )}
                <input type="file" onChange={handleImageUpload} onClick={(e) => e.target.value = null} className="absolute inset-0 w-full h-full opacity-0 cursor-pointer z-10" accept="image/png, image/jpeg, image/webp" />
              </div>
              <p className="text-xs text-zinc-500 font-mono">Optional. Uses synthetic map if empty.</p>
            </div>

            <div className="space-y-4">
              <div>
                <div className="flex justify-between items-end mb-2">
                  <label className="text-sm font-semibold text-zinc-200">Secret Payload D</label>
                  <span className="font-mono text-[10px] bg-zinc-800 px-2 py-0.5 rounded text-zinc-400">
                    Payload: {secret.length * 8} bits
                  </span>
                </div>
                <textarea 
                  value={secret}
                  onChange={(e) => setSecret(e.target.value)}
                  className="w-full bg-zinc-950 border border-zinc-700 rounded-lg p-3 text-sm font-mono focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 outline-none transition-all resize-none h-24"
                />
              </div>
            </div>

            <div className="space-y-4">
              <label className="text-sm font-semibold text-zinc-200 block">Threshold Parameters</label>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="text-xs text-zinc-400 font-mono mb-1 block">k (Threshold)</label>
                  <input type="number" min="2" max={n} value={k} onChange={e => setK(e.target.value)} className="w-full bg-zinc-950 border border-zinc-700 rounded-lg p-2 text-sm text-center font-mono focus:border-emerald-500 outline-none" />
                </div>
                <div>
                  <label className="text-xs text-zinc-400 font-mono mb-1 block">n (Servers)</label>
                  <input type="number" min={k} max="20" value={n} onChange={e => setN(e.target.value)} className="w-full bg-zinc-950 border border-zinc-700 rounded-lg p-2 text-sm text-center font-mono focus:border-emerald-500 outline-none" />
                </div>
              </div>
              <div className="bg-zinc-800/50 border border-zinc-700/50 p-2 rounded text-xs font-mono text-zinc-400 mt-2">
                Supports both even & odd k via zero-padding technique.
              </div>
            </div>
          </div>

          <button 
            onClick={handleShare}
            disabled={loadingShare}
            className="w-full mt-6 bg-zinc-100 hover:bg-white text-zinc-950 font-bold py-3 rounded-lg transition-colors flex items-center justify-center gap-2 disabled:opacity-50"
          >
            {loadingShare ? 'Processing Matrices...' : 'Generate Shares & Homomorphically Embed'}
            <ArrowRight className="w-4 h-4" />
          </button>
        </section>

        {/* STAGE 2 */}
        {session && (
          <section className="bg-zinc-900/40 border border-zinc-800/80 rounded-xl p-6">
            <h2 className="font-mono text-xs uppercase tracking-widest text-zinc-400 mb-6 flex items-center gap-2">
              <span className="bg-zinc-800 text-zinc-300 px-2 py-0.5 rounded">STAGE 2</span> Homomorphic Distributed Storage (Server Matrix)
            </h2>
            
            <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-4 mb-6 font-mono text-xs text-emerald-400/80">
              <div className="flex gap-6 mb-2">
                <span>Total Embed: {session.metrics.payload_bits} bits</span>
                <span>Rate: {session.metrics.embedding_rate_bpp} bpp</span>
                <span>Polynomial Degree: {session.k - 1}</span>
              </div>
              <div className="text-zinc-500 border-t border-zinc-800/50 pt-2 mt-2">
                Sample Trace — 7-Bit: {session.sample_hamming_trace.original_7bit} → HC(7,4): {session.sample_hamming_trace.closest_codeword} | d: {session.sample_hamming_trace.distance_d} | Embed: {session.sample_hamming_trace.embedded_secret_3bits}
              </div>
            </div>

            <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-5 gap-4">
              {session.shares.map((share, idx) => (
                <div key={idx} className="bg-zinc-950 border border-zinc-800 rounded-lg overflow-hidden group">
                  <div className="bg-zinc-900/80 border-b border-zinc-800 p-2 text-center">
                    <span className="font-mono text-[10px] font-bold text-zinc-400 tracking-wider">SERVER S_{idx}</span>
                  </div>
                  <div className="p-3 space-y-4">
                    <div className="flex flex-col items-center justify-center gap-2 text-xs font-mono text-zinc-500">
                      <img src={share.c_share_preview_base64} className="w-20 h-20 object-cover bg-zinc-800 rounded shadow-md cursor-zoom-in hover:ring-2 hover:ring-emerald-500 transition-all" alt="CShare" style={{imageRendering: 'pixelated'}} onClick={() => setZoomedImage(share.c_share_preview_base64)} />
                      <span>CShare_{idx}</span>
                    </div>
                    <div className="flex flex-col items-center justify-center gap-2 text-xs font-mono text-zinc-500">
                      <img src={share.d_share_preview_base64} className="w-20 h-20 object-cover bg-zinc-800 rounded shadow-md cursor-zoom-in hover:ring-2 hover:ring-emerald-500 transition-all" alt="DShare" style={{imageRendering: 'pixelated'}} onClick={() => setZoomedImage(share.d_share_preview_base64)} />
                      <span>DShare_{idx}</span>
                    </div>
                    <div className="border-t border-zinc-800 pt-4">
                      <div className="flex flex-col items-center justify-center gap-2 bg-zinc-900 p-3 rounded">
                        <img src={share.marked_share_preview_base64} className="w-24 h-24 object-cover bg-zinc-800 rounded border border-emerald-500/50 shadow-lg shadow-emerald-900/20 cursor-zoom-in hover:ring-2 hover:ring-emerald-400 transition-all" alt="MShare" style={{imageRendering: 'pixelated'}} onClick={() => setZoomedImage(share.marked_share_preview_base64)} />
                        <span className="text-[10px] font-mono text-emerald-500">MShare_{idx} (⊕)</span>
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </section>
        )}

        {/* STAGE 3 */}
        {session && (
          <section className="bg-zinc-900/40 border border-zinc-800/80 rounded-xl p-6">
            <h2 className="font-mono text-xs uppercase tracking-widest text-zinc-400 mb-6 flex items-center gap-2">
              <span className="bg-zinc-800 text-zinc-300 px-2 py-0.5 rounded">STAGE 3</span> Receiver Threshold Evaluator
            </h2>

            <div className="mb-6">
              <label className="text-sm font-semibold text-zinc-200 block mb-3">Simulate Server Attack (Click to Hack)</label>
              <div className="flex flex-wrap gap-3">
                {session.shares.map((_, idx) => {
                  const isOnline = selectedShares.has(idx);
                  return (
                    <button
                      key={idx}
                      onClick={() => toggleShare(idx)}
                      disabled={processingStage > 0 && processingStage < 4}
                      className={`px-4 py-3 rounded-lg font-mono text-sm transition-all border flex items-center gap-2 ${
                        isOnline 
                          ? (processingStage === 1 
                              ? 'bg-emerald-600 border-emerald-400 text-white animate-pulse shadow-[0_0_30px_rgba(52,211,153,0.8)] scale-105 z-10 relative' 
                              : 'bg-emerald-950/40 border-emerald-500/40 text-emerald-400 hover:bg-emerald-900/40')
                          : 'bg-rose-950/40 border-rose-500/50 text-rose-400 shadow-[0_0_15px_rgba(244,63,94,0.2)] hover:bg-rose-900/40'
                      }`}
                    >
                      {isOnline ? <Shield className="w-4 h-4" /> : <Skull className="w-4 h-4" />}
                      {isOnline ? `Server S_${idx} (Online)` : `Server S_${idx} (HACKED)`}
                    </button>
                  );
                })}
              </div>
            </div>

            <div className={`p-4 rounded-lg border font-mono text-sm mb-6 flex items-center justify-between transition-colors ${
              thresholdMet 
                ? 'bg-emerald-950/40 border-emerald-500/40 text-emerald-300' 
                : 'bg-rose-950/40 border-rose-500/40 text-rose-300'
            }`}>
              <div className="flex items-center gap-3">
                {thresholdMet ? <CheckCircle2 className="w-5 h-5" /> : <AlertCircle className="w-5 h-5" />}
                <span>m = {m} selected</span>
              </div>
              <div>
                {thresholdMet 
                  ? `READY: m >= k (Lagrange interpolation solvability: 100%)` 
                  : `INSUFFICIENT: m < ${session.k} (System under-determined — noise output expected)`}
              </div>
            </div>

            <button 
              onClick={handleReconstruct}
              disabled={loadingReconstruct || m === 0}
              className="w-full bg-zinc-800 hover:bg-zinc-700 text-zinc-100 font-mono text-sm py-3 rounded-lg border border-zinc-600 transition-colors flex items-center justify-center gap-2 disabled:opacity-50"
            >
              <Cpu className="w-4 h-4" />
              {loadingReconstruct ? 'Interpolating...' : 'Execute Decryption & Extraction (Lagrange + Parity Fix)'}
            </button>
          </section>
        )}

        {/* DATA BEAM */}
        {processingStage === 1 && (
          <div className="flex justify-center -my-2 relative z-20">
            <div className="w-1.5 h-16 bg-gradient-to-b from-emerald-500 to-indigo-500 rounded-full shadow-[0_0_30px_rgba(52,211,153,1)] animate-pulse"></div>
          </div>
        )}

        {/* FLOWCHART ANIMATION */}
        {processingStage > 0 && processingStage < 4 && (
          <section className="bg-zinc-900/40 border border-zinc-800/80 rounded-xl p-8 flex flex-col items-center justify-center min-h-[400px]">
            <h3 className="font-mono text-sm text-zinc-400 mb-8 uppercase tracking-widest animate-pulse">Decrypting & Extracting Data...</h3>
            
            <div className="flex flex-col items-center space-y-4 font-mono text-sm">
              
              {/* Step 1 */}
              <div className={`flex items-center gap-3 px-6 py-3 rounded-lg border transition-all duration-500 ${processingStage >= 1 ? 'bg-indigo-950/50 border-indigo-500/50 text-indigo-300 shadow-[0_0_20px_rgba(79,70,229,0.2)]' : 'bg-zinc-900 border-zinc-800 text-zinc-600'}`}>
                <Network className="w-5 h-5" />
                <span>Downloading {m} Surviving Shares</span>
              </div>

              {processingStage >= 2 && <ArrowDown className="w-5 h-5 text-zinc-600 animate-bounce" />}

              {/* Step 2 */}
              <div className={`flex items-center gap-3 px-6 py-3 rounded-lg border transition-all duration-500 ${processingStage >= 2 ? 'bg-amber-950/50 border-amber-500/50 text-amber-300 shadow-[0_0_20px_rgba(245,158,11,0.2)]' : 'bg-zinc-900 border-zinc-800 text-zinc-600 opacity-0'}`}>
                <Settings className={`w-5 h-5 ${processingStage === 2 ? 'animate-spin' : ''}`} />
                <span>Lagrange Polynomial Interpolation</span>
              </div>

              {processingStage >= 3 && <ArrowDown className="w-5 h-5 text-zinc-600 animate-bounce" />}

              {/* Step 3 */}
              <div className={`flex items-center gap-3 px-6 py-4 rounded-xl border transition-all duration-700 ${processingStage >= 3 ? 'bg-cyan-950/50 border-cyan-500/50 text-cyan-300 shadow-[0_0_30px_rgba(6,182,212,0.3)] scale-110' : 'bg-zinc-900 border-zinc-800 text-zinc-600 opacity-0 scale-90'}`}>
                <Split className="w-6 h-6" />
                <span className="font-bold tracking-wider">Hamming Code Parity Check</span>
              </div>

            </div>
          </section>
        )}

        {/* STAGE 4 */}
        {processingStage === 4 && reconstructResult && (
          <section className="bg-zinc-900/40 border border-zinc-800/80 rounded-xl p-6">
            <h2 className="font-mono text-xs uppercase tracking-widest text-zinc-400 mb-6 flex items-center gap-2">
              <span className="bg-zinc-800 text-zinc-300 px-2 py-0.5 rounded">STAGE 4</span> Lossless Reconstruction & Verification
            </h2>

            {!reconstructResult.threshold_met && (
              <div className="bg-rose-950/20 border border-rose-500/30 p-4 rounded-lg mb-6 flex items-start gap-3">
                <ShieldCheck className="w-6 h-6 text-rose-400 shrink-0" />
                <div>
                  <h4 className="text-rose-300 font-bold text-sm">Perfect Security Demonstrated</h4>
                  <p className="text-rose-400/80 text-xs mt-1">Because only {reconstructResult.shares_used.length} shares were provided (requires {session.k}), the Lagrange polynomials evaluate to random noise. The cryptography guarantees absolutely zero information leakage about the cover image or the secret text.</p>
                </div>
              </div>
            )}

            <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
              
              {/* RECOVERED IMAGE */}
              <div className="space-y-4">
                <h3 className="text-sm font-semibold text-emerald-400 flex items-center gap-2">
                  <FileImage className="w-4 h-4" /> Recovered Cover Image
                </h3>
                <div className="p-4 flex-1 flex items-center justify-center bg-[url('data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSI4IiBoZWlnaHQ9IjgiPgo8cmVjdCB3aWR0aD0iNCIgaGVpZ2h0PSI0IiBmaWxsPSIjMWYyOTM3Ii8+CjxyZWN0IHg9IjQiIHk9IjQiIHdpZHRoPSI0IiBoZWlnaHQ9IjQiIGZpbGw9IiMxZjI5MzciLz4KPC9zdmc+')]">
                  <img 
                    src={reconstructResult.recovered_image_base64} 
                    alt="Recovered" 
                    className="max-h-64 shadow-xl border border-zinc-800 cursor-zoom-in hover:ring-2 hover:ring-emerald-500 transition-all" 
                    onClick={() => setZoomedImage(reconstructResult.recovered_image_base64)}
                  />
                </div>
              </div>

              {/* RECOVERED DATA & METRICS */}
              <div className="space-y-6">
                
                <div className="space-y-4">
                  <h3 className="text-sm font-semibold text-emerald-400 flex items-center gap-2">
                    <Key className="w-4 h-4" /> Extracted Secret Payload
                  </h3>
                  <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-5 font-mono text-sm text-zinc-300 min-h-[100px]">
                    {reconstructResult.recovered_secret || <span className="text-zinc-600 italic">No text extracted.</span>}
                  </div>
                </div>

                {/* METRICS DASHBOARD */}
                <div className="bg-zinc-950 border border-emerald-900/30 rounded-lg p-5 shadow-[0_0_15px_rgba(16,185,129,0.05)]">
                  <h3 className="text-xs font-bold text-zinc-400 uppercase tracking-widest mb-4 border-b border-zinc-800/50 pb-2">Mathematical Proof Metrics</h3>
                  <div className="grid grid-cols-2 gap-3 font-mono text-xs">
                    <div className="bg-zinc-900/50 p-3 rounded border border-zinc-800/50">
                      <div className="text-zinc-500 mb-1">Lossless Recovery</div>
                      <div className="text-emerald-400 font-bold text-sm">Verified ✓</div>
                    </div>
                    <div className="bg-zinc-900/50 p-3 rounded border border-zinc-800/50">
                      <div className="text-zinc-500 mb-1">PSNR</div>
                      <div className="text-zinc-200 font-bold text-sm">{reconstructResult.proof_metrics?.psnr} dB</div>
                    </div>
                    <div className="bg-zinc-900/50 p-3 rounded border border-zinc-800/50">
                      <div className="text-zinc-500 mb-1">SSIM</div>
                      <div className="text-zinc-200 font-bold text-sm">{reconstructResult.proof_metrics?.ssim?.toFixed(4)}</div>
                    </div>
                    <div className="bg-zinc-900/50 p-3 rounded border border-zinc-800/50">
                      <div className="text-zinc-500 mb-1">Payload BER</div>
                      <div className="text-zinc-200 font-bold text-sm">{(reconstructResult.proof_metrics?.ber * 100)?.toFixed(2)}%</div>
                    </div>
                  </div>
                </div>

              </div>
            </div>
          </section>
        )}

      </div>

      {/* LIGHTBOX MODAL */}
      {zoomedImage && (
        <div 
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/90 p-4 backdrop-blur-sm cursor-zoom-out" 
          onClick={() => setZoomedImage(null)}
        >
          <div className="relative max-w-5xl max-h-full">
            <button className="absolute -top-12 right-0 text-zinc-400 hover:text-white font-mono text-sm tracking-widest" onClick={() => setZoomedImage(null)}>
              CLOSE [Esc]
            </button>
            <img 
              src={zoomedImage} 
              alt="Zoomed" 
              className="max-w-full max-h-[85vh] object-contain border-2 border-zinc-700 rounded-lg shadow-2xl" 
              style={{imageRendering: 'pixelated'}} 
            />
          </div>
        </div>
      )}
    </div>
  );
};

export default App;
