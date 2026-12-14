import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// Long-lived vendor chunks: these change rarely, so browsers keep them cached
// across deploys and only re-download the (smaller) app code.
const VENDOR_CHUNKS = {
  react: ['react', 'react-dom', 'react-router', 'react-router-dom', 'scheduler'],
  clerk: ['@clerk/'],
  i18n: ['i18next', 'react-i18next', 'i18next-browser-languagedetector'],
  icons: ['react-icons'],
}

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  // Allow Cloudflare quick-tunnel hostnames so the dev server can be shared.
  server: { allowedHosts: ['.trycloudflare.com'] },
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          // Rollup's CommonJS interop helper must live with React. Left to chance it
          // landed in vendor-clerk, which itself imports React: a chunk cycle that
          // left React's exports undefined and the production build blank.
          if (id.includes('commonjsHelpers')) return 'vendor-react'
          if (!id.includes('node_modules')) return undefined
          const pkg = id.split('node_modules/').pop()
          for (const [chunk, prefixes] of Object.entries(VENDOR_CHUNKS)) {
            if (prefixes.some((p) => pkg.startsWith(p.endsWith('/') ? p : `${p}/`))) {
              return `vendor-${chunk}`
            }
          }
          return undefined
        },
      },
    },
  },
})
