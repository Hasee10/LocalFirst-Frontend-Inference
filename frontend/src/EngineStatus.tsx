import React, { useState } from 'react';

export default function EngineStatus() {
  const [isExpanded, setIsExpanded] = useState(false);

  return (
    <div className="min-h-screen bg-[#F3F1EB] text-[#101214] flex items-center justify-center px-6">
      <main className="w-full max-w-xl">
        <h1 className="text-xs font-bold tracking-widest uppercase mb-2">Local Engine / 01</h1>
        <h2 className="text-xl font-semibold mb-8 text-center">Your machine. Your model. Your rules.</h2>

        <button
          type="button"
          onClick={() => setIsExpanded(!isExpanded)}
          aria-expanded={isExpanded}
          aria-controls="engine-details"
          className="w-full py-3 px-4 bg-[#9A3412] text-[#F3F1EB] font-medium rounded-md focus:outline focus:outline-2 focus:outline-offset-2 focus:outline-[#101214] transition-colors"
        >
          {isExpanded ? 'Hide details' : 'Show details'}
        </button>

        <div
          id="engine-details"
          role="region"
          aria-hidden={!isExpanded}
          className={`mt-6 space-y-2 text-sm ${isExpanded ? 'block' : 'hidden'}`}
        >
          <p><span className="font-medium">Model:</span> Qwen 3.5 4B</p>
          <p><span className="font-medium">Endpoint:</span> 127.0.0.1:11435</p>
          <p><span className="font-medium">Compute:</span> CPU only</p>
        </div>
      </main>
    </div>
  );
}
