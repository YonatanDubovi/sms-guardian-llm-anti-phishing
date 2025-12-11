import React from 'react';
import { Send, ArrowUp } from 'lucide-react';

export default function InputBar({ value, onChange, onAnalyze, isLoading }) {
  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      onAnalyze();
    }
  };

  return (
    <div className="w-full bg-[#1C1C1E]/90 backdrop-blur-md border-t border-zinc-800 pb-8 pt-3 px-4 z-20">
      <div className="flex items-end gap-3">
        {/* Camera/App Store icons placeholders (optional visual fluff) */}
        <div className="flex gap-3 pb-2.5 text-zinc-400 shrink-0">
          <div className="w-7 h-7 bg-zinc-800 rounded-full flex items-center justify-center">
             <span className="text-lg font-light text-zinc-400">+</span>
          </div>
        </div>

        <div className="flex-1 relative">
          <textarea
            value={value}
            onChange={(e) => onChange(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Paste the SMS message here…"
            className="w-full bg-[#2C2C2E] text-white border border-zinc-700/50 rounded-[20px] px-4 py-2.5 text-[17px] placeholder:text-zinc-500 focus:outline-none focus:ring-1 focus:ring-zinc-600 resize-none scrollbar-hide min-h-[40px] max-h-[100px]"
            rows={1}
            style={{
                height: value ? Math.min(value.split('\n').length * 24 + 20, 100) + 'px' : '42px'
            }}
          />
        </div>

        <button
          onClick={onAnalyze}
          disabled={!value.trim() || isLoading}
          className={`shrink-0 mb-1 rounded-full px-4 h-8 flex items-center justify-center font-semibold text-sm transition-all ${
            value.trim() && !isLoading
              ? 'bg-[#007AFF] text-white hover:bg-[#006ee6]'
              : 'bg-zinc-700 text-zinc-500 cursor-not-allowed'
          }`}
        >
          {isLoading ? (
              <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
          ) : (
              "Analyze"
          )}
        </button>
      </div>
    </div>
  );
}