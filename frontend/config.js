const localHost = /^(localhost|127\.0\.0\.1)$/.test(window.location.hostname);
window.CLOUDWISE_API = localHost
  ? 'http://127.0.0.1:8000'
  : 'https://cloudwise-api-231v.onrender.com';
