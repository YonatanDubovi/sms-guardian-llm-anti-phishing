import React from 'react';
import { motion } from 'framer-motion';

export default function FollowUpQuestion({ question, onAnswer }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.2 }}
      className="flex w-full justify-end mb-6"
    >
      <div className="max-w-[80%] flex flex-col items-end gap-2">
        {/* Question Bubble */}
        <div className="bg-[#F4A742] text-white px-4 py-3 rounded-2xl rounded-br-sm text-[17px] leading-snug shadow-sm">
          {question}
        </div>
        
        {/* Action Buttons */}
        <div className="flex gap-2 w-full justify-end mt-1">
            <button 
                onClick={() => onAnswer(question, 'yes')}
                className="flex-1 bg-white text-[#F4A742] font-semibold py-2.5 px-6 rounded-xl text-sm hover:bg-gray-50 transition-colors shadow-sm active:scale-95 transform duration-100"
            >
                Yes
            </button>
            <button 
                onClick={() => onAnswer(question, 'no')}
                className="flex-1 bg-white text-[#F4A742] font-semibold py-2.5 px-6 rounded-xl text-sm hover:bg-gray-50 transition-colors shadow-sm active:scale-95 transform duration-100"
            >
                No
            </button>
        </div>
      </div>
    </motion.div>
  );
}