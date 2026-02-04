'use client';

import { useState, useRef, useEffect, FormEvent } from 'react';
import { useChat } from '@/hooks/useChat';
import { useVoiceOutput } from '@/hooks/useVoiceOutput';
import { MessageBubble } from './MessageBubble';
import { VoiceInput } from './VoiceInput';
import { VoiceToggle, VoiceSelector } from './VoiceOutput';

export function ChatInterface() {
  const [input, setInput] = useState('');
  const [autoSpeak, setAutoSpeak] = useState(false);
  const [voiceSelectorOpen, setVoiceSelectorOpen] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  const { messages, isLoading, error, sendMessage, clearMessages } = useChat({
    onError: (err) => console.error('Chat error:', err),
  });

  const {
    speak,
    stop,
    isSpeaking,
    isSupported: ttsSupported,
    voices,
    recommendedVoices,
    selectedVoice,
    setSelectedVoice,
  } = useVoiceOutput({
    rate: 0.9,
    pitch: 1,
  });

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Auto-speak the last assistant message
  useEffect(() => {
    if (autoSpeak && messages.length > 0) {
      const lastMessage = messages[messages.length - 1];
      if (
        lastMessage.role === 'assistant' &&
        !lastMessage.isStreaming &&
        lastMessage.content
      ) {
        speak(lastMessage.content);
      }
    }
  }, [messages, autoSpeak, speak]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;

    const message = input.trim();
    setInput('');
    await sendMessage(message);
  };

  const handleVoiceTranscript = (transcript: string) => {
    setInput(transcript);
    // Optionally auto-submit voice input
    // sendMessage(transcript);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  return (
    <div className="flex flex-col h-screen bg-gray-100 dark:bg-gray-900">
      {/* Header */}
      <header className="flex items-center justify-between px-4 py-3 bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-full bg-gradient-to-br from-primary-400 to-primary-600 flex items-center justify-center">
            <span className="text-white text-xl">🧠</span>
          </div>
          <div>
            <h1 className="font-semibold text-gray-900 dark:text-gray-100">
              Learning Agent
            </h1>
            <p className="text-xs text-gray-500 dark:text-gray-400">
              AI-powered research assistant
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 relative">
          {ttsSupported && (
            <>
              <VoiceToggle
                enabled={autoSpeak}
                onToggle={() => {
                  if (isSpeaking) stop();
                  setAutoSpeak(!autoSpeak);
                }}
              />
              <VoiceSelector
                selectedVoice={selectedVoice}
                voices={voices}
                recommendedVoices={recommendedVoices}
                onSelectVoice={(voice) => {
                  setSelectedVoice(voice);
                  setVoiceSelectorOpen(false);
                }}
                isOpen={voiceSelectorOpen}
                onToggle={() => setVoiceSelectorOpen(!voiceSelectorOpen)}
              />
            </>
          )}
          <button
            onClick={clearMessages}
            className="px-3 py-1.5 text-sm text-gray-600 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
          >
            New Chat
          </button>
        </div>
      </header>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-4 py-6">
        {messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full text-center">
            <div className="w-16 h-16 rounded-full bg-gradient-to-br from-primary-400 to-primary-600 flex items-center justify-center mb-4">
              <span className="text-3xl">🧠</span>
            </div>
            <h2 className="text-xl font-semibold text-gray-900 dark:text-gray-100 mb-2">
              Welcome to Learning Agent
            </h2>
            <p className="text-gray-500 dark:text-gray-400 max-w-md mb-6">
              I search YouTube, Reddit, Stack Overflow, Wikipedia, and more to
              give you accurate, sourced answers. Try asking me anything!
            </p>
            <div className="flex flex-wrap gap-2 justify-center">
              {[
                'How do React hooks work?',
                'What is machine learning?',
                'Best practices for Python',
                'Explain async/await in JavaScript',
              ].map((suggestion) => (
                <button
                  key={suggestion}
                  onClick={() => setInput(suggestion)}
                  className="px-3 py-2 text-sm bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700 text-gray-700 dark:text-gray-300 transition-colors"
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="max-w-4xl mx-auto">
            {messages.map((message) => (
              <MessageBubble key={message.id} message={message} />
            ))}
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* Error display */}
      {error && (
        <div className="mx-4 mb-2 px-4 py-2 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg text-red-600 dark:text-red-400 text-sm">
          {error}
        </div>
      )}

      {/* Input area */}
      <div className="px-4 py-3 bg-white dark:bg-gray-800 border-t border-gray-200 dark:border-gray-700">
        <form onSubmit={handleSubmit} className="max-w-4xl mx-auto">
          <div className="flex items-end gap-2">
            <div className="flex-1 relative">
              <textarea
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask me anything... (Press Enter to send)"
                className="w-full px-4 py-3 pr-12 bg-gray-100 dark:bg-gray-700 border border-gray-200 dark:border-gray-600 rounded-xl resize-none focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent text-gray-900 dark:text-gray-100 placeholder-gray-500"
                rows={1}
                disabled={isLoading}
              />
            </div>

            <VoiceInput onTranscript={handleVoiceTranscript} disabled={isLoading} />

            <button
              type="submit"
              disabled={!input.trim() || isLoading}
              className={`p-3 rounded-xl transition-all ${
                input.trim() && !isLoading
                  ? 'bg-primary-600 hover:bg-primary-700 text-white'
                  : 'bg-gray-200 dark:bg-gray-700 text-gray-400 cursor-not-allowed'
              }`}
            >
              {isLoading ? (
                <LoadingSpinner />
              ) : (
                <SendIcon />
              )}
            </button>
          </div>

          <p className="text-xs text-gray-400 dark:text-gray-500 mt-2 text-center">
            Responses are based on real sources. Always verify critical information.
          </p>
        </form>
      </div>
    </div>
  );
}

function SendIcon() {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      className="h-5 w-5"
      fill="none"
      viewBox="0 0 24 24"
      stroke="currentColor"
    >
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8"
      />
    </svg>
  );
}

function LoadingSpinner() {
  return (
    <svg
      className="h-5 w-5 animate-spin"
      xmlns="http://www.w3.org/2000/svg"
      fill="none"
      viewBox="0 0 24 24"
    >
      <circle
        className="opacity-25"
        cx="12"
        cy="12"
        r="10"
        stroke="currentColor"
        strokeWidth="4"
      />
      <path
        className="opacity-75"
        fill="currentColor"
        d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
      />
    </svg>
  );
}
