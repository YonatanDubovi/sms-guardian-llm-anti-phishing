
import React from 'react';
import { motion } from 'framer-motion';
import { ChevronLeft, User } from 'lucide-react';

export default function PhoneFrame({ children }) {
  return (
    <motion.div 
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.5 }}
      className="relative w-full max-w-[390px] h-[844px] bg-black border border-zinc-800 rounded-[48px] shadow-2xl overflow-hidden flex flex-col mx-auto ring-8 ring-zinc-900"
    >
      {/* Notch / Status Bar Area (Simplified) */}
      <div className="absolute top-0 left-0 w-full h-12 z-20 bg-black/90 backdrop-blur-md flex justify-between items-center px-6 pt-2">
         <span className="text-xs font-medium text-white">9:41</span>
         <div className="flex gap-1.5">
           <div className="w-4 h-2.5 bg-white rounded-[1px]" />
           <div className="w-0.5 h-1 bg-white/30" />
         </div>
      </div>
      
      {children}
      
      {/* Home Indicator */}
      <div className="absolute bottom-2 left-1/2 -translate-x-1/2 w-32 h-1 bg-white/20 rounded-full z-20"></div>
    </motion.div>
  );
}
