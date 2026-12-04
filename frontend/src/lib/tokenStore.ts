const STORAGE_KEY = "sigot.access_token";

let cachedToken: string | null = null;

function hasStorage(): boolean {
  return typeof window !== "undefined" && typeof window.localStorage !== "undefined";
}

export function getAccessToken(): string | null {
  if (cachedToken === null && hasStorage()) {
    cachedToken = window.localStorage.getItem(STORAGE_KEY);
  }
  return cachedToken;
}

export function setAccessToken(token: string): void {
  cachedToken = token;
  if (hasStorage()) {
    window.localStorage.setItem(STORAGE_KEY, token);
  }
}

export function clearAccessToken(): void {
  cachedToken = null;
  if (hasStorage()) {
    window.localStorage.removeItem(STORAGE_KEY);
  }
}
