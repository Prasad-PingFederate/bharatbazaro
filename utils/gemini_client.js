/**
 * utils/gemini_client.js
 * Shared server-side @google/genai client for BharatBazaro's BazarAI Shopping Agent.
 * Strictly server-side only; never imported by browser code.
 */

import { GoogleGenAI } from '@google/genai';

export const BAZARAI_MODEL = 'gemini-4-hydrogen';

let cachedClient = null;
let cachedKey = '';

export function isGeminiConfigured() {
  return Boolean((process.env.GEMINI_API_KEY || '').trim());
}

export function getGeminiClient() {
  const apiKey = (process.env.GEMINI_API_KEY || '').trim();
  if (!apiKey) return null;
  if (cachedClient && cachedKey === apiKey) {
    return cachedClient;
  }
  cachedKey = apiKey;
  cachedClient = new GoogleGenAI({
    apiKey,
    httpOptions: {
      headers: {
        'User-Agent': 'aistudio-build',
      },
    },
  });
  return cachedClient;
}
