import React from 'react'

export default function StatusPill({ variant = 'amber', children }) {
  return <span className={`pill pill-${variant}`}>{children}</span>
}
