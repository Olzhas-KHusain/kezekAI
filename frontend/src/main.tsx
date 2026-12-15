import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
import { I18nProvider } from './i18n'
import './styles.css'
for (const key of Object.keys(localStorage))
  if (key === 'kezekai-user' || key.startsWith('kezekai-jobs-')) localStorage.removeItem(key)
ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <I18nProvider>
      <App />
    </I18nProvider>
  </React.StrictMode>,
)
