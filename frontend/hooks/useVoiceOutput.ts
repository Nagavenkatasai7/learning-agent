'use client';

import { useState, useEffect, useCallback, useRef } from 'react';

interface UseVoiceOutputOptions {
  onStart?: () => void;
  onEnd?: () => void;
  onError?: (error: string) => void;
  voice?: string;
  rate?: number;
  pitch?: number;
  volume?: number;
}

interface UseVoiceOutputReturn {
  isSpeaking: boolean;
  speak: (text: string) => void;
  stop: () => void;
  pause: () => void;
  resume: () => void;
  isSupported: boolean;
  voices: SpeechSynthesisVoice[];
  recommendedVoices: SpeechSynthesisVoice[];
  selectedVoice: SpeechSynthesisVoice | null;
  setSelectedVoice: (voice: SpeechSynthesisVoice | null) => void;
  error: string | null;
}

/**
 * Finds the best quality voice from available voices.
 * Prioritizes: Natural > Enhanced > Premium > Online > Local voices
 */
function findBestVoice(voices: SpeechSynthesisVoice[]): SpeechSynthesisVoice | null {
  if (voices.length === 0) return null;

  // Priority keywords for high-quality voices (case-insensitive)
  const qualityKeywords = ['natural', 'enhanced', 'premium', 'neural'];

  // Preferred voice names known to be high quality
  const preferredVoices = [
    'Samantha', // macOS high-quality
    'Karen',    // macOS Australian
    'Daniel',   // macOS British
    'Microsoft Aria Online', // Windows natural
    'Microsoft Jenny Online', // Windows natural
    'Google US English', // Chrome
    'Google UK English Female',
    'Google UK English Male',
  ];

  const englishVoices = voices.filter(v => v.lang.startsWith('en'));

  // 1. First try to find Natural/Enhanced voices
  for (const keyword of qualityKeywords) {
    const naturalVoice = englishVoices.find(v =>
      v.name.toLowerCase().includes(keyword)
    );
    if (naturalVoice) return naturalVoice;
  }

  // 2. Try preferred voice names
  for (const preferred of preferredVoices) {
    const voice = englishVoices.find(v =>
      v.name.includes(preferred)
    );
    if (voice) return voice;
  }

  // 3. Prefer online/remote voices (usually higher quality)
  const onlineVoice = englishVoices.find(v => !v.localService);
  if (onlineVoice) return onlineVoice;

  // 4. Fall back to any English voice
  return englishVoices[0] || voices[0] || null;
}

/**
 * Get recommended high-quality voices
 */
function getRecommendedVoices(voices: SpeechSynthesisVoice[]): SpeechSynthesisVoice[] {
  const qualityKeywords = ['natural', 'enhanced', 'premium', 'neural', 'samantha', 'karen', 'daniel', 'google', 'microsoft'];

  const englishVoices = voices.filter(v => v.lang.startsWith('en'));

  // Get voices that match quality keywords or are online
  const recommended = englishVoices.filter(v => {
    const nameLower = v.name.toLowerCase();
    return qualityKeywords.some(k => nameLower.includes(k)) || !v.localService;
  });

  // If we have recommended voices, return them; otherwise return all English voices
  return recommended.length > 0 ? recommended : englishVoices;
}

export function useVoiceOutput(options: UseVoiceOutputOptions = {}): UseVoiceOutputReturn {
  const {
    onStart,
    onEnd,
    onError,
    voice,
    rate = 0.9, // Slightly slower for better clarity
    pitch = 1,
    volume = 1,
  } = options;

  const [isSpeaking, setIsSpeaking] = useState(false);
  const [isSupported, setIsSupported] = useState(false);
  const [voices, setVoices] = useState<SpeechSynthesisVoice[]>([]);
  const [recommendedVoices, setRecommendedVoices] = useState<SpeechSynthesisVoice[]>([]);
  const [selectedVoice, setSelectedVoice] = useState<SpeechSynthesisVoice | null>(null);
  const [error, setError] = useState<string | null>(null);

  const utteranceRef = useRef<SpeechSynthesisUtterance | null>(null);

  useEffect(() => {
    // Check if Web Speech API is supported
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      setIsSupported(true);

      // Load available voices
      const loadVoices = () => {
        const availableVoices = window.speechSynthesis.getVoices();
        setVoices(availableVoices);

        // Set recommended voices
        const recommended = getRecommendedVoices(availableVoices);
        setRecommendedVoices(recommended);

        // Auto-select best voice if none selected
        if (!selectedVoice && availableVoices.length > 0) {
          const bestVoice = findBestVoice(availableVoices);
          if (bestVoice) {
            setSelectedVoice(bestVoice);
            console.log('[TTS] Auto-selected voice:', bestVoice.name);
          }
        }
      };

      // Voices might be loaded asynchronously
      loadVoices();
      window.speechSynthesis.onvoiceschanged = loadVoices;

      return () => {
        window.speechSynthesis.cancel();
      };
    } else {
      setIsSupported(false);
      setError('Speech synthesis is not supported in this browser');
    }
  }, []);

  const speak = useCallback(
    (text: string) => {
      if (!isSupported) {
        setError('Speech synthesis is not supported');
        return;
      }

      // Cancel any ongoing speech
      window.speechSynthesis.cancel();

      // Clean text for better speech (remove markdown, citations, etc.)
      const cleanText = text
        .replace(/\[Source:[^\]]+\]/g, '') // Remove [Source: ...] citations
        .replace(/\*\*/g, '') // Remove bold markdown
        .replace(/\*/g, '') // Remove italic markdown
        .replace(/#{1,6}\s/g, '') // Remove headers
        .replace(/`[^`]+`/g, '') // Remove inline code
        .replace(/```[\s\S]*?```/g, '') // Remove code blocks
        .replace(/\n+/g, '. ') // Replace newlines with pauses
        .replace(/\s+/g, ' ') // Normalize whitespace
        .trim();

      const utterance = new SpeechSynthesisUtterance(cleanText);
      utteranceRef.current = utterance;

      // Use selected voice, specified voice, or find best
      let voiceToUse: SpeechSynthesisVoice | null = null;

      if (selectedVoice) {
        voiceToUse = selectedVoice;
      } else if (voice) {
        voiceToUse = voices.find(
          (v) => v.name === voice || v.voiceURI === voice
        ) || null;
      } else {
        voiceToUse = findBestVoice(voices);
      }

      if (voiceToUse) {
        utterance.voice = voiceToUse;
        console.log('[TTS] Using voice:', voiceToUse.name);
      }

      utterance.rate = rate;
      utterance.pitch = pitch;
      utterance.volume = volume;

      utterance.onstart = () => {
        setIsSpeaking(true);
        setError(null);
        if (onStart) {
          onStart();
        }
      };

      utterance.onend = () => {
        setIsSpeaking(false);
        if (onEnd) {
          onEnd();
        }
      };

      utterance.onerror = (event) => {
        const errorMessage = `Speech synthesis error: ${event.error}`;
        setError(errorMessage);
        setIsSpeaking(false);
        if (onError) {
          onError(errorMessage);
        }
      };

      window.speechSynthesis.speak(utterance);
    },
    [isSupported, voices, voice, selectedVoice, rate, pitch, volume, onStart, onEnd, onError]
  );

  const stop = useCallback(() => {
    if (isSupported) {
      window.speechSynthesis.cancel();
      setIsSpeaking(false);
    }
  }, [isSupported]);

  const pause = useCallback(() => {
    if (isSupported && isSpeaking) {
      window.speechSynthesis.pause();
    }
  }, [isSupported, isSpeaking]);

  const resume = useCallback(() => {
    if (isSupported) {
      window.speechSynthesis.resume();
    }
  }, [isSupported]);

  return {
    isSpeaking,
    speak,
    stop,
    pause,
    resume,
    isSupported,
    voices,
    recommendedVoices,
    selectedVoice,
    setSelectedVoice,
    error,
  };
}
