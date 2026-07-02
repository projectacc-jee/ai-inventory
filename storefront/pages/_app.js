import '../styles/globals.css'
import { useEffect, useState } from 'react'

function MyApp({ Component, pageProps }) {
  const [theme, setTheme] = useState('light')

  useEffect(() => {
    // simple persisted theme
    const saved = localStorage.getItem('theme') || 'light'
    setTheme(saved)
    document.documentElement.classList.toggle('dark', saved === 'dark')
  }, [])

  const toggle = () => {
    const next = theme === 'light' ? 'dark' : 'light'
    setTheme(next)
    localStorage.setItem('theme', next)
    document.documentElement.classList.toggle('dark', next === 'dark')
  }

  return (
    <div className="min-h-screen bg-white dark:bg-black text-brandTextLight dark:text-brandTextDark">
      <header className="max-w-6xl mx-auto p-4 flex items-center justify-between">
        <h1 className="text-xl font-semibold">AI Inventory Storefront</h1>
        <nav className="flex items-center gap-4">
          <a href="/" className="text-sm">Store</a>
          <a href="/admin" className="text-sm">Admin</a>
          <button
            onClick={toggle}
            className="px-3 py-1 border rounded text-sm"
            aria-label="Toggle theme"
          >
            {theme === 'light' ? 'Dark' : 'Light'}
          </button>
        </nav>
      </header>
      <main className="max-w-6xl mx-auto p-4">
        <Component {...pageProps} />
      </main>
    </div>
  )
}

export default MyApp
