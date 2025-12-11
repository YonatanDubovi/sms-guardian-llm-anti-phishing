import React from 'react';
import { motion } from 'framer-motion';
import { ShieldAlert, ShieldCheck, ShieldQuestion } from 'lucide-react';
import { cn } from "@/lib/utils";

export default function MessageBubble({ message }) {
  const isIncoming = message.type === 'incoming'; // User's message (Left)
  
  // Configuration for guardian reply types
  const statusConfig = {
    green: {
      bg: 'bg-[#2ECC71]',
      title: 'Looks Safe',
      icon: ShieldCheck
    },
    legit: {
      bg: 'bg-[#2ECC71]',
      title: 'Looks Safe',
      icon: ShieldCheck
    },
    orange: {
      bg: 'bg-[#F4A742]',
      title: "Not Sure — Let's Check",
      icon: ShieldQuestion
    },
    red: {
      bg: 'bg-[#E74C3C]',
      title: 'Likely Phishing',
      icon: ShieldAlert
    },
    phishing: {
      bg: 'bg-[#E74C3C]',
      title: 'Likely Phishing',
      icon: ShieldAlert
    }
  };

  const config = message.label ? statusConfig[message.label] : null;

  return (
    <motion.div
      initial={{ opacity: 0, y: 20, scale: 0.95 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      className={cn(
        "flex w-full mb-4",
        isIncoming ? "justify-start" : "justify-end"
      )}
    >
      <div
        className={cn(
          "max-w-[80%] px-4 py-3 text-[17px] leading-snug relative",
          isIncoming 
            ? "bg-[#2F2F2F] text-white rounded-2xl rounded-bl-sm"
            : cn("text-white rounded-2xl rounded-br-sm", config?.bg)
        )}
      >
        {isIncoming ? (
          <p className="whitespace-pre-wrap break-words">{message.text}</p>
        ) : (
          <div className="flex flex-col gap-1">
            <div className="flex items-center gap-2 mb-1">
                {config?.icon && <config.icon className="w-4 h-4 text-white/90" />}
                <span className="font-bold text-base">{config?.title}</span>
            </div>
            <p className="text-[15px] opacity-95">{message.explanation}</p>
            {message.recommendation && (
              <p className="text-[14px] opacity-90 mt-1 italic">{message.recommendation}</p>
            )}
            {message.label === 'orange' && !message.isFinalVerdict && (
              <p className="text-[13px] opacity-80 mt-2">I need a bit more information to decide.</p>
            )}
            {message.isFinalVerdict && (
              <p className="text-[13px] opacity-80 mt-2 font-semibold">Final Verdict</p>
            )}
          </div>
        )}
      </div>
    </motion.div>
  );
}