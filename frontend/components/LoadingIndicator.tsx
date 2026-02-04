'use client';

interface LoadingIndicatorProps {
  message?: string;
}

export function LoadingIndicator({ message = 'Searching sources...' }: LoadingIndicatorProps) {
  return (
    <div className="flex items-center gap-3 p-4 bg-gray-50 dark:bg-gray-800 rounded-lg">
      <div className="relative">
        <div className="w-8 h-8 border-4 border-primary-200 dark:border-primary-800 rounded-full"></div>
        <div className="absolute top-0 left-0 w-8 h-8 border-4 border-primary-500 rounded-full border-t-transparent animate-spin"></div>
      </div>
      <span className="text-sm text-gray-600 dark:text-gray-400">{message}</span>
    </div>
  );
}

export function SearchingAnimation() {
  return (
    <div className="flex flex-col items-center gap-4 py-8">
      <div className="flex items-center gap-2">
        <SearchIcon className="w-6 h-6 text-primary-500 animate-bounce" />
        <span className="text-gray-600 dark:text-gray-400">Searching multiple sources...</span>
      </div>
      <div className="flex gap-2">
        {['YouTube', 'Reddit', 'Stack Overflow', 'Wikipedia'].map((source, index) => (
          <span
            key={source}
            className="px-2 py-1 text-xs rounded-full bg-gray-200 dark:bg-gray-700 text-gray-600 dark:text-gray-300"
            style={{
              animation: `pulse 1.5s infinite`,
              animationDelay: `${index * 0.2}s`,
            }}
          >
            {source}
          </span>
        ))}
      </div>
    </div>
  );
}

function SearchIcon({ className }: { className?: string }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      fill="none"
      viewBox="0 0 24 24"
      stroke="currentColor"
    >
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
      />
    </svg>
  );
}
