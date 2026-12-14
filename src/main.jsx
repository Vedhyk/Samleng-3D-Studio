import React from 'react'
import { createRoot } from 'react-dom/client'
import { ShortsGeneratorPage } from './features/shorts-generator/index.js'
import './theme/studio.css'

createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <ShortsGeneratorPage />
  </React.StrictMode>
)
