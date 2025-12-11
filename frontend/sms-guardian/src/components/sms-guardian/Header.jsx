import React from 'react';
import { ChevronLeft, Info } from 'lucide-react';
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";

export default function Header() {
  return (
    <div className="w-full bg-black/80 backdrop-blur-xl border-b border-zinc-800/50 pt-12 pb-3 px-2 z-10 flex items-center sticky top-0">
      <button className="text-blue-500 flex items-center pr-2 pl-1">
        <ChevronLeft className="w-7 h-7" />
        <span className="text-[17px] -ml-1">Filter</span>
      </button>
      
      <div className="flex-1 flex flex-col items-center justify-center mr-8">
        <div className="w-8 h-8 bg-zinc-700 rounded-full flex items-center justify-center mb-1 overflow-hidden">
             <div className="w-full h-full bg-gradient-to-b from-zinc-500 to-zinc-600 flex items-center justify-center text-white text-xs font-medium">
                SG
             </div>
        </div>
        <div className="flex flex-col items-center">
            <span className="text-[13px] font-medium text-white leading-tight">SMS Guardian</span>
            <span className="text-[10px] text-zinc-500 flex items-center gap-1">
                Text Message • SMS
            </span>
        </div>
      </div>
      
      <button className="text-blue-500 pr-4">
        <Info className="w-5 h-5 opacity-0" /> {/* Hidden for balance */}
      </button>
    </div>
  );
}