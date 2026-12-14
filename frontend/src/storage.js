import { Platform } from 'react-native';
import * as SecureStore from 'expo-secure-store';

const isWeb = Platform.OS === 'web';

export const KEYS = {
  gemini: 'gemini_api_key',
  token: 'access_token',
  username: 'username',
};

export async function getItem(key) {
  if (isWeb) return window.localStorage.getItem(key);
  return SecureStore.getItemAsync(key);
}

export async function setItem(key, value) {
  if (isWeb) return window.localStorage.setItem(key, value);
  return SecureStore.setItemAsync(key, value);
}

export async function removeItem(key) {
  if (isWeb) return window.localStorage.removeItem(key);
  return SecureStore.deleteItemAsync(key);
}
