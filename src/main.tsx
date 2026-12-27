import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { Analytics } from '@vercel/analytics/react';
import '@fontsource/barlow/500.css';
import '@fontsource/barlow/600.css';
import '@fontsource/barlow/700.css';
import '@fontsource/doto/900.css';
import './style.css';
import { App } from './app/App';

const container = document.getElementById('app');
if (!container) throw new Error('Missing #app');

createRoot(container).render(
  <StrictMode>
    <App />
    <Analytics />
  </StrictMode>
);
