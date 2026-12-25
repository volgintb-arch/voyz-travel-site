/* VOYZ site settings. Fill in real values; anything left empty stays hidden (nothing is invented). */
window.VOYZ_CONFIG = {
  formEndpoint: 'https://tours.voyz.travel/api/request',   // URL that accepts a POST with JSON text and answers {"ok":true} (Google Apps Script web app or your backend). Empty = demo mode.
  telegram: '',       // username without @, e.g. 'voyz_travel'
  whatsapp: '',       // international number, e.g. '79990000000'
  phone: '',          // e.g. '+7 999 000-00-00'
  email: ''           // e.g. 'hello@voyz.ru'
};
