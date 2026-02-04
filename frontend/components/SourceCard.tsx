'use client';

import { Source } from '@/lib/api';

interface SourceCardProps {
  source: Source;
}

const sourceIcons: Record<string, string> = {
  youtube: '📺',
  reddit: '🗣️',
  stackoverflow: '💻',
  google: '🔍',
  wikipedia: '📚',
  web: '🌐',
};

const sourceColors: Record<string, string> = {
  youtube: 'bg-red-50 border-red-200 dark:bg-red-900/20 dark:border-red-800',
  reddit: 'bg-orange-50 border-orange-200 dark:bg-orange-900/20 dark:border-orange-800',
  stackoverflow: 'bg-yellow-50 border-yellow-200 dark:bg-yellow-900/20 dark:border-yellow-800',
  google: 'bg-blue-50 border-blue-200 dark:bg-blue-900/20 dark:border-blue-800',
  wikipedia: 'bg-gray-50 border-gray-200 dark:bg-gray-800/50 dark:border-gray-700',
  web: 'bg-green-50 border-green-200 dark:bg-green-900/20 dark:border-green-800',
};

export function SourceCard({ source }: SourceCardProps) {
  const icon = sourceIcons[source.type] || '📄';
  const colorClass = sourceColors[source.type] || 'bg-gray-50 border-gray-200';

  return (
    <a
      href={source.url}
      target="_blank"
      rel="noopener noreferrer"
      className={`source-card block p-3 rounded-lg border ${colorClass} hover:shadow-md transition-all`}
    >
      <div className="flex items-start gap-2">
        <span className="text-xl flex-shrink-0">{icon}</span>
        <div className="flex-1 min-w-0">
          <h4 className="font-medium text-sm text-gray-900 dark:text-gray-100 truncate">
            {source.title}
          </h4>
          <p className="text-xs text-gray-500 dark:text-gray-400 mt-1 line-clamp-2">
            {source.snippet}
          </p>
          <div className="flex items-center gap-2 mt-2">
            <span className="text-xs px-2 py-0.5 rounded-full bg-gray-200 dark:bg-gray-700 text-gray-600 dark:text-gray-300 capitalize">
              {source.type}
            </span>
            {source.metadata?.score && (
              <span className="text-xs text-gray-500 dark:text-gray-400">
                Score: {source.metadata.score}
              </span>
            )}
          </div>
        </div>
      </div>
    </a>
  );
}

interface SourceListProps {
  sources: Source[];
}

export function SourceList({ sources }: SourceListProps) {
  if (sources.length === 0) return null;

  return (
    <div className="mt-4">
      <h3 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
        Sources ({sources.length})
      </h3>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
        {sources.map((source, index) => (
          <SourceCard key={`${source.url}-${index}`} source={source} />
        ))}
      </div>
    </div>
  );
}
