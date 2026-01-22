import React from 'react';
import ReactDOM from 'react-dom/client';
import axios from 'axios';
import './index.css';
import './cyberpunk.css';
import './styles/navigate-theme.css';
import App from './App';
import reportWebVitals from './reportWebVitals';
import "bootstrap/dist/css/bootstrap.min.css";
import "bootstrap/dist/js/bootstrap.bundle.min";
import "bootstrap-icons/font/bootstrap-icons.css";


import "@fortawesome/fontawesome-free/css/all.min.css";
import 'izitoast/dist/css/iziToast.min.css';
import 'datatables.net-bs5/css/dataTables.bootstrap5.min.css';
import 'datatables.net-bs5/js/dataTables.bootstrap5.min.js';

import { AuthProvider } from './AuthContext';
import { CartProvider } from './CartContexts';

import { API_BASE_URL, AXIOS_TIMEOUT_MS } from './config';

axios.defaults.baseURL =
  API_BASE_URL;
axios.defaults.timeout = AXIOS_TIMEOUT_MS;

const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(
  <React.StrictMode>
    <AuthProvider>
      <CartProvider>
        <App />
      </CartProvider>
    </AuthProvider>
  </React.StrictMode>
);

// If you want to start measuring performance in your app, pass a function
// to log results (for example: reportWebVitals(console.log))
// or send to an analytics endpoint. Learn more: https://bit.ly/CRA-vitals
reportWebVitals();
