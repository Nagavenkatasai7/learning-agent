'use client';

import { useVoiceOutput } from '@/hooks/useVoiceOutput';
import { useEffect, useState } from 'react';

interface VoiceOutputProps {
  text?: string;
  autoSpeak?: boolean;
  onSpeakEnd?: () => void;
}

export function VoiceOutput({ text, autoSpeak, onSpeakEnd }: VoiceOutputProps) {
  const { isSpeaking, speak, stop, isSupported } = useVoiceOutput({
    onEnd: onSpeakEnd,
    rate: 0.9,
    pitch: 1,
  });

  useEffect(() => {
    if (autoSpeak && text && isSupported) {
      speak(text);
    }
  }, [autoSpeak, text, speak, isSupported]);

  if (!isSupported) {
    return null;
  }

  return (
    <button
      onClick={() => (isSpeaking ? stop() : text && speak(text))}
      disabled={!text}
      className={`p-2 rounded-full transition-all ${
        isSpeaking
          ? 'bg-primary-500 text-white voice-active'
          : 'bg-gray-200 dark:bg-gray-700 text-gray-600 dark:text-gray-300 hover:bg-gray-300 dark:hover:bg-gray-600'
      } ${!text ? 'opacity-50 cursor-not-allowed' : ''}`}
      title={isSpeaking ? 'Stop speaking' : 'Read aloud'}
    >
      {isSpeaking ? <SpeakerActiveIcon /> : <SpeakerIcon />}
    </button>
  );
}

interface VoiceToggleProps {
  enabled: boolean;
  onToggle: () => void;
}

export function VoiceToggle({ enabled, onToggle }: VoiceToggleProps) {
  return (
    <button
      onClick={onToggle}
      className={`flex items-center gap-2 px-3 py-1.5 rounded-full text-sm transition-all ${
        enabled
          ? 'bg-primary-100 text-primary-700 dark:bg-primary-900 dark:text-primary-300'
          : 'bg-gray-200 text-gray-600 dark:bg-gray-700 dark:text-gray-300'
      }`}
      title={enabled ? 'Disable auto-speak' : 'Enable auto-speak'}
    >
      {enabled ? <SpeakerActiveIcon /> : <SpeakerIcon />}
      <span>Auto-speak {enabled ? 'On' : 'Off'}</span>
    </button>
  );
}

interface VoiceSelectorProps {
  selectedVoice: SpeechSynthesisVoice | null;
  voices: SpeechSynthesisVoice[];
  recommendedVoices: SpeechSynthesisVoice[];
  onSelectVoice: (voice: SpeechSynthesisVoice) => void;
  isOpen: boolean;
  onToggle: () => void;
}

export function VoiceSelector({
  selectedVoice,
  voices,
  recommendedVoices,
  onSelectVoice,
  isOpen,
  onToggle,
}: VoiceSelectorProps) {
  const [testText] = useState("Hello, this is a test of the voice quality.");
  const { speak, stop, isSpeaking } = useVoiceOutput();

  const testVoice = (voice: SpeechSynthesisVoice) => {
    if (isSpeaking) {
      stop();
    }
    // Temporarily use this voice for testing
    const utterance = new SpeechSynthesisUtterance(testText);
    utterance.voice = voice;
    utterance.rate = 0.9;
    window.speechSynthesis.speak(utterance);
  };

  if (!isOpen) {
    return (
      <button
        onClick={onToggle}
        className="flex items-center gap-2 px-3 py-1.5 rounded-full text-sm bg-gray-200 text-gray-600 dark:bg-gray-700 dark:text-gray-300 hover:bg-gray-300 dark:hover:bg-gray-600 transition-all"
        title="Select voice"
      >
        <SettingsIcon />
        <span className="hidden sm:inline truncate max-w-24">
          {selectedVoice?.name.split(' ')[0] || 'Voice'}
        </span>
      </button>
    );
  }

  return (
    <div className="absolute bottom-full right-0 mb-2 w-80 max-h-96 overflow-y-auto bg-white dark:bg-gray-800 rounded-lg shadow-xl border border-gray-200 dark:border-gray-700 z-50">
      <div className="sticky top-0 bg-white dark:bg-gray-800 p-3 border-b border-gray-200 dark:border-gray-700">
        <div className="flex items-center justify-between">
          <h3 className="font-medium text-gray-900 dark:text-gray-100">Select Voice</h3>
          <button
            onClick={onToggle}
            className="p-1 hover:bg-gray-100 dark:hover:bg-gray-700 rounded"
          >
            <CloseIcon />
          </button>
        </div>
        <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
          Click on a voice to preview it
        </p>
      </div>

      {/* Recommended Voices */}
      {recommendedVoices.length > 0 && (
        <div className="p-2">
          <p className="text-xs font-medium text-gray-500 dark:text-gray-400 px-2 mb-1">
            Recommended (High Quality)
          </p>
          {recommendedVoices.map((voice) => (
            <VoiceOption
              key={voice.voiceURI}
              voice={voice}
              isSelected={selectedVoice?.voiceURI === voice.voiceURI}
              onSelect={() => onSelectVoice(voice)}
              onTest={() => testVoice(voice)}
            />
          ))}
        </div>
      )}

      {/* All Voices */}
      <div className="p-2 border-t border-gray-100 dark:border-gray-700">
        <p className="text-xs font-medium text-gray-500 dark:text-gray-400 px-2 mb-1">
          All English Voices
        </p>
        {voices
          .filter((v) => v.lang.startsWith('en'))
          .filter((v) => !recommendedVoices.some((r) => r.voiceURI === v.voiceURI))
          .map((voice) => (
            <VoiceOption
              key={voice.voiceURI}
              voice={voice}
              isSelected={selectedVoice?.voiceURI === voice.voiceURI}
              onSelect={() => onSelectVoice(voice)}
              onTest={() => testVoice(voice)}
            />
          ))}
      </div>
    </div>
  );
}

interface VoiceOptionProps {
  voice: SpeechSynthesisVoice;
  isSelected: boolean;
  onSelect: () => void;
  onTest: () => void;
}

function VoiceOption({ voice, isSelected, onSelect, onTest }: VoiceOptionProps) {
  const isHighQuality =
    voice.name.toLowerCase().includes('natural') ||
    voice.name.toLowerCase().includes('enhanced') ||
    voice.name.toLowerCase().includes('premium') ||
    !voice.localService;

  return (
    <div
      className={`flex items-center justify-between p-2 rounded-lg cursor-pointer transition-all ${
        isSelected
          ? 'bg-primary-50 dark:bg-primary-900/30 border border-primary-200 dark:border-primary-700'
          : 'hover:bg-gray-50 dark:hover:bg-gray-700/50'
      }`}
      onClick={onSelect}
    >
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <span className="text-sm font-medium text-gray-900 dark:text-gray-100 truncate">
            {voice.name}
          </span>
          {isHighQuality && (
            <span className="px-1.5 py-0.5 text-xs bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300 rounded">
              HQ
            </span>
          )}
          {!voice.localService && (
            <span className="px-1.5 py-0.5 text-xs bg-blue-100 text-blue-700 dark:bg-blue-900 dark:text-blue-300 rounded">
              Online
            </span>
          )}
        </div>
        <p className="text-xs text-gray-500 dark:text-gray-400">{voice.lang}</p>
      </div>
      <button
        onClick={(e) => {
          e.stopPropagation();
          onTest();
        }}
        className="p-1.5 hover:bg-gray-200 dark:hover:bg-gray-600 rounded-full"
        title="Test this voice"
      >
        <PlayIcon />
      </button>
    </div>
  );
}

function SpeakerIcon() {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      className="h-4 w-4"
      fill="none"
      viewBox="0 0 24 24"
      stroke="currentColor"
    >
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M15.536 8.464a5 5 0 010 7.072m2.828-9.9a9 9 0 010 12.728M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15z"
      />
    </svg>
  );
}

function SpeakerActiveIcon() {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      className="h-4 w-4"
      fill="currentColor"
      viewBox="0 0 24 24"
    >
      <path d="M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15z" />
      <path d="M15.536 8.464a5 5 0 010 7.072M18.364 5.636a9 9 0 010 12.728" />
    </svg>
  );
}

function SettingsIcon() {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      className="h-4 w-4"
      fill="none"
      viewBox="0 0 24 24"
      stroke="currentColor"
    >
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"
      />
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
      />
    </svg>
  );
}

function CloseIcon() {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      className="h-4 w-4"
      fill="none"
      viewBox="0 0 24 24"
      stroke="currentColor"
    >
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M6 18L18 6M6 6l12 12"
      />
    </svg>
  );
}

function PlayIcon() {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      className="h-4 w-4"
      fill="none"
      viewBox="0 0 24 24"
      stroke="currentColor"
    >
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z"
      />
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
      />
    </svg>
  );
}
