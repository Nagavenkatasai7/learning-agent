'use client';

import ReactMarkdown from 'react-markdown';
import { ChatMessage } from '@/hooks/useChat';
import { SourceList } from './SourceCard';

interface MessageBubbleProps {
  message: ChatMessage;
}

export function MessageBubble({ message }: MessageBubbleProps) {
  const isUser = message.role === 'user';

  return (
    <div
      className={`message-enter flex ${isUser ? 'justify-end' : 'justify-start'} mb-4`}
    >
      <div
        className={`max-w-[85%] ${
          isUser
            ? 'bg-primary-600 text-white rounded-2xl rounded-tr-md'
            : 'bg-white dark:bg-gray-800 text-gray-900 dark:text-gray-100 rounded-2xl rounded-tl-md shadow-sm border border-gray-200 dark:border-gray-700'
        } px-4 py-3`}
      >
        {/* Message content */}
        <div className={`prose prose-sm max-w-none ${isUser ? 'prose-invert' : 'dark:prose-invert'}`}>
          {message.isStreaming && !message.content ? (
            <div className="flex items-center gap-1">
              <span className="loading-dot w-2 h-2 bg-gray-400 rounded-full"></span>
              <span className="loading-dot w-2 h-2 bg-gray-400 rounded-full"></span>
              <span className="loading-dot w-2 h-2 bg-gray-400 rounded-full"></span>
            </div>
          ) : (
            <ReactMarkdown
              components={{
                // Style code blocks
                code({ node, className, children, ...props }) {
                  const isInline = !className;
                  return isInline ? (
                    <code
                      className={`${
                        isUser ? 'bg-primary-700' : 'bg-gray-100 dark:bg-gray-700'
                      } px-1 py-0.5 rounded text-sm`}
                      {...props}
                    >
                      {children}
                    </code>
                  ) : (
                    <code
                      className={`block ${
                        isUser ? 'bg-primary-700' : 'bg-gray-100 dark:bg-gray-700'
                      } p-2 rounded overflow-x-auto text-sm`}
                      {...props}
                    >
                      {children}
                    </code>
                  );
                },
                // Style links
                a({ href, children }) {
                  return (
                    <a
                      href={href}
                      target="_blank"
                      rel="noopener noreferrer"
                      className={`underline ${
                        isUser ? 'text-primary-100' : 'text-primary-600 dark:text-primary-400'
                      }`}
                    >
                      {children}
                    </a>
                  );
                },
              }}
            >
              {message.content}
            </ReactMarkdown>
          )}
        </div>

        {/* Streaming indicator */}
        {message.isStreaming && message.content && (
          <span className="inline-block w-2 h-4 bg-gray-400 animate-pulse ml-1"></span>
        )}

        {/* Sources for assistant messages */}
        {!isUser && message.sources.length > 0 && (
          <SourceList sources={message.sources} />
        )}

        {/* Timestamp */}
        <div
          className={`text-xs mt-2 ${
            isUser ? 'text-primary-200' : 'text-gray-400 dark:text-gray-500'
          }`}
        >
          {message.timestamp.toLocaleTimeString([], {
            hour: '2-digit',
            minute: '2-digit',
          })}
        </div>
      </div>
    </div>
  );
}
