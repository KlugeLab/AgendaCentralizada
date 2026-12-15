/* Registra el service worker para que la app se pueda instalar. */
if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js");
