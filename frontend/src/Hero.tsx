import React, { useState } from 'react'

export default function Hero() {
  const [isDark, setIsDark] = useState(false)

  return (
    <main style={{
      minHeight: '100vh',
      display: 'grid',
      placeItems: 'center',
      padding: 'clamp(16px, 4vw, 32px)',
      maxWidth: 'clamp(600px, 90%, 800px)',
      margin: '0 auto',
      transition: 'background-color 0.3s ease, color 0.3s ease',
    }}>
      <h1 style={{
        fontSize: 'clamp(2rem, 5vw, 4rem)',
        fontWeight: '700',
        margin: '0 0 clamp(1rem, 2vw, 2rem)',
        color: isDark ? '#ffffff' : '#0f172a',
      }}>
        Build Something Meaningful
      </h1>
      <p style={{
        fontSize: 'clamp(1rem, 1.5vw, 1.25rem)',
        margin: '0 0 clamp(1rem, 2vw, 1.5rem)',
        color: isDark ? '#e2e8f0' : '#475569',
      }}>
        Create experiences that matter with responsive design and clean code.
      </p>
      <button
        type="button"
        onClick={() => setIsDark(!isDark)}
        style={{
          marginTop: 'clamp(1rem, 2vw, 2rem)',
          padding: 'clamp(0.75rem, 1.5vw, 1rem) clamp(1.5rem, 3vw, 2rem)',
          fontSize: 'clamp(1rem, 1.5vw, 1.25rem)',
          fontWeight: '600',
          border: 'none',
          borderRadius: '9999px',
          cursor: 'pointer',
          backgroundColor: isDark ? '#334155' : '#1e3a8a',
          color: isDark ? '#e2e8f0' : '#ffffff',
          outline: '2px solid #3b82f6',
          outlineOffset: '2px',
        }}
      >
        {isDark ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
      </button>
    </main>
  )
}