import React from 'react'

/**
 * Original Skillora Logo:
 * - Creative letter S path
 * - Connected nodes representing the Multi-Agent AI framework
 * - Upward arrow representing continuous student improvement
 * - Blue, Indigo, and Cyan palette
 */
export default function SkilloraLogo({ size = 40 }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-label="Skillora Logo"
    >
      <defs>
        <linearGradient id="skilloraBg" x1="4" y1="4" x2="60" y2="60" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#2563EB" />
          <stop offset="55%" stopColor="#4F46E5" />
          <stop offset="100%" stopColor="#06B6D4" />
        </linearGradient>
      </defs>
      <rect x="4" y="4" width="56" height="56" rx="14" fill="url(#skilloraBg)" />
      {/* Multi-agent network connectors */}
      <path
        d="M19 42C19 36 25 33 32 32C39 31 45 28 45 22C45 17 40 14 33 14C26 14 21 17 20 21"
        stroke="#FFFFFF"
        strokeWidth="4.2"
        strokeLinecap="round"
      />
      <path
        d="M19 42C20 47 25 50 32 50C39 50 44 47 45 43"
        stroke="#A5F3FC"
        strokeWidth="3.6"
        strokeLinecap="round"
      />
      {/* Upward growth arrow at top-right node */}
      <path
        d="M44 21L49 14M49 14L42 15M49 14L50 21"
        stroke="#67E8F9"
        strokeWidth="2.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {/* Multi-agent nodes */}
      <circle cx="20" cy="21" r="3.2" fill="#67E8F9" stroke="#FFFFFF" strokeWidth="1.5" />
      <circle cx="32" cy="32" r="3.6" fill="#FFFFFF" stroke="#4F46E5" strokeWidth="1.5" />
      <circle cx="19" cy="42" r="3.2" fill="#67E8F9" stroke="#FFFFFF" strokeWidth="1.5" />
      <circle cx="45" cy="43" r="3.2" fill="#FFFFFF" stroke="#06B6D4" strokeWidth="1.5" />
    </svg>
  )
}
