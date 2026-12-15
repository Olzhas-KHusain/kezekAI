import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'

export type Theme = 'light' | 'dark'

const key = 'kezekai-theme'
const metaColor = { light: '#f5f6ef', dark: '#0a1714' }

function saved(): Theme | null {
  try {
    const v = localStorage.getItem(key)
    return v === 'light' || v === 'dark' ? v : null
  } catch {
    return null
  }
}

function system(): Theme {
  return window.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

function apply(theme: Theme) {
  document.documentElement.dataset.theme = theme
  document.querySelector('meta[name="theme-color"]')?.setAttribute('content', metaColor[theme])
}

export function initTheme() {
  apply(saved() ?? system())
}

const ThemeContext = createContext<{ theme: Theme; setTheme: (t: Theme) => void }>({
  theme: 'light',
  setTheme: () => {},
})

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [theme, set] = useState<Theme>(() => saved() ?? system())
  useEffect(() => {
    apply(theme)
  }, [theme])
  return (
    <ThemeContext.Provider
      value={{
        theme,
        setTheme: (t) => {
          try {
            localStorage.setItem(key, t)
          } catch {
            /* storage can be disabled: the theme still changes for this page */
          }
          set(t)
        },
      }}
    >
      {children}
    </ThemeContext.Provider>
  )
}

export const useTheme = () => useContext(ThemeContext)
