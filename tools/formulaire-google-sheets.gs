/**
 * Enregistre les demandes du site dans une feuille Google Sheets et prévient par e-mail.
 *
 * Mise en place (5 minutes) :
 * 1. Créer une feuille Google Sheets, puis menu Extensions → Apps Script.
 * 2. Coller ce code, renseigner NOTIFIER (votre e-mail), enregistrer.
 * 3. Déployer → Nouveau déploiement → type « Application Web »,
 *    Exécuter en tant que : « Moi », Accès : « Tout le monde ». Autoriser.
 * 4. Copier l'URL obtenue (…/exec) dans src/config.js → formulaire.endpoint.
 */
const NOTIFIER = ''; // ex. 'ventes@exemple.dz' ; vide = pas d'e-mail

function doPost(e) {
  const d = JSON.parse(e.postData.contents || '{}');
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sh = ss.getSheetByName('Demandes') || ss.insertSheet('Demandes');
  if (sh.getLastRow() === 0) sh.appendRow(['Date', 'Nom', 'Téléphone', 'E-mail', 'Intérêt', 'Lot', 'Message', 'Page']);
  sh.appendRow([new Date(), d.nom || '', d.tel || '', d.email || '', d.bien || '', d.lot || '', d.message || '', d.page || '']);
  if (NOTIFIER) {
    MailApp.sendEmail(NOTIFIER, `Nouvelle demande : ${d.nom || ''}${d.lot ? ' (lot ' + d.lot + ')' : ''}`,
      `Nom : ${d.nom}\nTéléphone : ${d.tel}\nE-mail : ${d.email}\nIntérêt : ${d.bien}\nLot : ${d.lot}\n\n${d.message || ''}`);
  }
  return ContentService.createTextOutput(JSON.stringify({ ok: true })).setMimeType(ContentService.MimeType.JSON);
}
