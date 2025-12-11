import React, { useRef, useEffect } from 'react';
import MessageBubble from './MessageBubble';
import FollowUpQuestion from './FollowUpQuestion';

export default function ChatArea({ messages, onAnswerQuestion, pendingAnswers = {} }) {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  return (
    <div className="flex-1 overflow-y-auto p-4 space-y-4 scrollbar-hide bg-black">

      {/* Date Separator Mock */}
      <div className="flex justify-center mb-6 mt-2">
        <span className="text-zinc-500 text-xs font-medium">Today 9:41 AM</span>
      </div>

      {messages.length === 0 && (
        <div className="flex flex-col items-center justify-center h-64 text-zinc-600 text-sm animate-pulse">
            <p>Paste an SMS below and tap Analyze</p>
        </div>
      )}

      {messages.map((msg) => {
        if (msg.type === 'guardian') {
            return (
                <div key={msg.id} className="flex flex-col">
                    <MessageBubble message={msg} />
                    {msg.followUpQuestions && msg.followUpQuestions.map((q, idx) => {
                        // Only show question if it hasn't been answered yet
                        const isAnswered = pendingAnswers[q] !== null && pendingAnswers[q] !== undefined;
                        if (isAnswered) return null;

                        return (
                            <FollowUpQuestion
                                key={`${msg.id}-q-${idx}`}
                                question={q}
                                onAnswer={onAnswerQuestion}
                            />
                        );
                    })}
                </div>
            );
        }
        return <MessageBubble key={msg.id} message={msg} />;
      })}

      <div ref={bottomRef} className="h-2" />
    </div>
  );
}