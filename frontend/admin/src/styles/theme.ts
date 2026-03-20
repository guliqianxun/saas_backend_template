import type { GlobalThemeOverrides } from 'naive-ui'

/** Design tokens — 8px grid, muted palette with sharp accent */
export const tokens = {
  colorPrimary: '#2563eb',
  colorPrimaryHover: '#3b82f6',
  colorSuccess: '#16a34a',
  colorWarning: '#d97706',
  colorError: '#dc2626',
  borderRadius: '6px',
  fontFamily: "'Inter', 'Noto Sans SC', system-ui, sans-serif",
  fontMono: "'JetBrains Mono', 'Fira Code', monospace",
} as const

export const themeOverrides: GlobalThemeOverrides = {
  common: {
    primaryColor: tokens.colorPrimary,
    primaryColorHover: tokens.colorPrimaryHover,
    borderRadius: tokens.borderRadius,
    fontFamily: tokens.fontFamily,
    fontFamilyMono: tokens.fontMono,
  },
  Button: {
    borderRadiusMedium: tokens.borderRadius,
  },
  Card: {
    borderRadius: tokens.borderRadius,
  },
  DataTable: {
    borderRadius: tokens.borderRadius,
  },
}
