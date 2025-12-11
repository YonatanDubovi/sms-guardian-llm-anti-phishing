import React, { useState, useRef, useEffect } from 'react';
import PhoneFrame from '../components/sms-guardian/PhoneFrame';
import Header from '../components/sms-guardian/Header';
import ChatArea from '../components/sms-guardian/ChatArea';
import InputBar from '../components/sms-guardian/InputBar';

export default function SMSGuardianPage() {
  const [input, setInput] = useState('');
  const [conversationMessages, setConversationMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId, setSessionId] = useState(null);

  // Orange flow state
  const [followUpQuestions, setFollowUpQuestions] = useState([]);
  const [pendingAnswers, setPendingAnswers] = useState({});
  const [isFollowUpInProgress, setIsFollowUpInProgress] = useState(false);

  // Scroll to bottom ref could be passed to ChatArea,
  // but ChatArea handles it internally based on messages prop.

  const handleAnalyze = async () => {
    if (!input.trim()) return;

    const currentInput = input;
    setInput(''); // Clear input immediately

    // Reset orange flow state when starting new analysis
    setFollowUpQuestions([]);
    setPendingAnswers({});
    setIsFollowUpInProgress(false);

    // 1. Add User Message
    const userMsg = {
        id: Date.now(),
        type: 'incoming',
        text: currentInput
    };
    setConversationMessages(prev => [...prev, userMsg]);

    setIsLoading(true);

    try {
      // 2. Call FastAPI backend
      const res = await fetch("http://127.0.0.1:8000/api/analyze_sms", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: currentInput,
          language: "he",
        }),
      });

      if (!res.ok) {
        throw new Error(`API request failed with status ${res.status}`);
      }

      const data = await res.json();

      // 3. Save session ID
      setSessionId(data.session_id);

      // 4. Add Guardian Reply
      const guardianMsg = {
        id: Date.now() + 1,
        type: 'guardian',
        label: data.label,
        explanation: data.explanation,
        recommendation: data.recommendation,
        followUpQuestions: data.follow_up_questions || [],
        signals: data.signals
      };

      setConversationMessages(prev => [...prev, guardianMsg]);

      // 5. Handle orange case - set up follow-up questions
      if (data.label === 'orange' && data.follow_up_questions && data.follow_up_questions.length > 0) {
        setFollowUpQuestions(data.follow_up_questions);
        setIsFollowUpInProgress(true);
        // Initialize pendingAnswers with empty values
        const initialAnswers = {};
        data.follow_up_questions.forEach(q => {
          initialAnswers[q] = null;
        });
        setPendingAnswers(initialAnswers);
      }

    } catch (error) {
      console.error("Error analyzing SMS:", error);

      // Add error message as Guardian response
      const errorMsg = {
        id: Date.now() + 1,
        type: 'guardian',
        label: 'red',
        explanation: "Could not analyze the message. Please try again later.",
        recommendation: "Check your connection and try again.",
        followUpQuestions: [],
        signals: []
      };

      setConversationMessages(prev => [...prev, errorMsg]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleAnswerQuestion = async (question, answer) => {
    // 1. Add user's answer as a message bubble
    const answerMsg = {
        id: Date.now(),
        type: 'incoming',
        text: answer === 'yes' ? 'Yes' : (answer === 'no' ? 'No' : answer)
    };
    setConversationMessages(prev => [...prev, answerMsg]);

    // 2. Update pendingAnswers with this answer
    const updatedAnswers = {
      ...pendingAnswers,
      [question]: answer
    };
    setPendingAnswers(updatedAnswers);

    // 3. Check if all questions have been answered
    const allAnswered = followUpQuestions.every(q => updatedAnswers[q] !== null && updatedAnswers[q] !== undefined);

    // 4. If all answered, call continue_investigation
    if (allAnswered) {
      setIsLoading(true);

      try {
        // Build answers array in the format expected by backend
        const answersArray = followUpQuestions.map(q => ({
          question: q,
          answer: updatedAnswers[q]
        }));

        const res = await fetch("http://127.0.0.1:8000/api/continue_investigation", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            session_id: sessionId,
            answers: answersArray
          }),
        });

        if (!res.ok) {
          throw new Error(`API request failed with status ${res.status}`);
        }

        const data = await res.json();

        // 5. Add final verdict as Guardian message
        const finalMsg = {
          id: Date.now() + 1,
          type: 'guardian',
          label: data.label,
          explanation: data.explanation,
          recommendation: data.recommendation,
          followUpQuestions: [], // No more follow-ups
          signals: data.signals || [],
          isFinalVerdict: true
        };

        setConversationMessages(prev => [...prev, finalMsg]);

        // 6. Clear orange flow state
        setFollowUpQuestions([]);
        setPendingAnswers({});
        setIsFollowUpInProgress(false);

      } catch (error) {
        console.error("Error in continue_investigation:", error);

        // Add error message as Guardian response
        const errorMsg = {
          id: Date.now() + 1,
          type: 'guardian',
          label: 'red',
          explanation: "I couldn't complete the follow-up analysis. Please try again in a moment.",
          recommendation: "Check your connection and try analyzing the message again.",
          followUpQuestions: [],
          signals: []
        };

        setConversationMessages(prev => [...prev, errorMsg]);

        // Don't clear state on error so user can potentially retry
      } finally {
        setIsLoading(false);
      }
    }
  };

  return (
    <div className="w-full flex flex-col items-center justify-center min-h-screen bg-black py-8">
        
      <PhoneFrame>
        <Header />
        
        <ChatArea
            messages={conversationMessages}
            onAnswerQuestion={handleAnswerQuestion}
            pendingAnswers={pendingAnswers}
        />
        
        <InputBar 
            value={input}
            onChange={setInput}
            onAnalyze={handleAnalyze}
            isLoading={isLoading}
        />
      </PhoneFrame>
      
    </div>
  );
}