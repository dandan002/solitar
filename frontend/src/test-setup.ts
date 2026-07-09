import '@testing-library/jest-dom/vitest'

const store: Record<string, string> = {}

if (!globalThis.localStorage) {
  Object.defineProperty(globalThis, 'localStorage', {
    value: {
      getItem: (key: string) => store[key] ?? null,
      setItem: (key: string, value: string) => {
        store[key] = value
      },
      removeItem: (key: string) => {
        delete store[key]
      },
      clear: () => {
        for (const key of Object.keys(store)) delete store[key]
      },
    },
    configurable: true,
  })
}

if (!globalThis.crypto?.randomUUID) {
  Object.defineProperty(globalThis, 'crypto', {
    value: {
      ...globalThis.crypto,
      randomUUID: () =>
        '00000000-0000-4000-8000-000000000000'.replace(/[018]/g, (c) =>
          (Number(c) ^ (Math.random() * 16)).toString(16),
        ),
    },
  })
}
