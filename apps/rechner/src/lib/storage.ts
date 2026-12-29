export const PREFIX = 'steuer-rechner:'
export const appStorage = {
  getItem(key: string): string | null { return localStorage.getItem(PREFIX + key) },
  setItem(key: string, value: string): void { localStorage.setItem(PREFIX + key, value) },
  removeItem(key: string): void { localStorage.removeItem(PREFIX + key) },
}
export function lesen<T>(key: string, fallback: T): T {
  const value = appStorage.getItem(key)
  return value === null ? fallback : JSON.parse(value) as T
}
export function schreiben(key: string, value: unknown): void {
  appStorage.setItem(key, JSON.stringify(value))
}
