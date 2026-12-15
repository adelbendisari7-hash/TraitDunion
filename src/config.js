// ⚠️ Fichier à compléter avec les vraies informations du promoteur.
// Tout le site lit ces valeurs : coordonnées, conditions d'achat, avancement du chantier, formulaire.
export const CONFIG = {
  // true = affiche la mention « Données d'exemple » tant que les vraies informations ne sont pas saisies
  demo: true,

  nom: "Résidence Trait d'Union",
  promoteur: 'Promotion immobilière Trait d’Union', // raison sociale à confirmer
  adresse: '11, boulevard Wahrani Boumediene (à côté du restaurant Arabesque), Haï Seddikia, Oran',
  telephone: '+213 (0) 00 00 00 00',     // ← remplacer
  whatsapp: '',                           // ← numéro international sans « + » ni espaces, ex. 213550000000
  email: 'contact@exemple.dz',            // ← remplacer
  // adresse publique du site une fois en ligne (QR codes des brochures et du panneau de chantier)
  siteUrl: '',
  // vue depuis chaque étage : à activer avec de vraies photos 360° prises à chaque étage (public/img/360/vue_eN-rue.webp).
  // Les vues calculées sur la carte OpenStreetMap montrent un quartier trop vide en face du boulevard pour être fidèles.
  vuesEtages: false,
  horaires: 'Du samedi au jeudi, de 9 h à 17 h',
  architecte: 'Archiconcept, atelier d’architecture et d’urbanisme (Oran)',

  // Conditions d'achat (vente sur plan). Valeurs d'exemple à remplacer.
  achat: {
    livraison: '4e trimestre 2027',
    permis: 'Permis de construire n° … (à compléter)',
    // prix « à partir de » en dinars ; null = « Prix sur demande »
    prixAPartirDe: { L1: null, L2: null, F4: null, commerce: null },
    // échéancier de paiement de la vente sur plans : plafonds du décret exécutif 13-431 (loi 11-04),
    // modulés selon l'avancement des travaux. Le promoteur peut demander moins à chaque étape, jamais plus.
    echeancier: [
      { etape: 'Signature du contrat de vente sur plans', detail: 'Chez le notaire', part: 20 },
      { etape: 'Achèvement des fondations', detail: 'Constaté par l’architecte', part: 15 },
      { etape: 'Achèvement du gros œuvre', detail: 'Y compris étanchéité et murs extérieurs et intérieurs', part: 35 },
      { etape: 'Achèvement des travaux tous corps d’état', detail: 'Second œuvre, menuiseries et finitions', part: 25 },
      { etape: 'Prise de possession', detail: 'Remise des clés', part: 5 },
    ],
  },

  // Avancement du chantier. statut : 'fait' | 'en-cours' | 'a-venir' ; photos : chemins dans public/img/chantier/
  chantier: [
    { etape: 'Permis de construire obtenu', date: '2021', statut: 'fait' },
    { etape: 'Terrassement et fondations', date: '2023', statut: 'fait' },
    { etape: 'Gros œuvre du sous-sol au 2e étage', date: '2024', statut: 'fait' },
    { etape: 'Gros œuvre du 3e au 7e étage', date: '2025', statut: 'en-cours', avancement: 60 },
    { etape: 'Façades, bardage bois et menuiseries', date: '2026', statut: 'a-venir' },
    { etape: 'Second œuvre et finitions', date: '2027', statut: 'a-venir' },
    { etape: 'Livraison des appartements', date: '4e trim. 2027', statut: 'a-venir' },
  ],

  // Formulaire : URL du script Google Apps Script qui enregistre les demandes dans Google Sheets
  // (voir tools/formulaire-google-sheets.gs). Vide = le formulaire ouvre WhatsApp ou l'e-mail.
  formulaire: { endpoint: '' },

  // Ville réelle en 3D (Google Photorealistic 3D Tiles). Laisser `cleGoogle` vide = quartier en maquette.
  // Clé : console.cloud.google.com → API « Map Tiles API » activée, facturation active.
  ville3d: {
    cleGoogle: '',
    lat: 35.710879,    // milieu de la façade, n° 11 bd Wahrani Boumediene (à côté d'Arabesque)
    lon: -0.611401,
    cap: 81.4,         // rotation (degrés) qui aligne le boulevard sur la maquette
    decalage: { x: 0, y: 0, z: 0 }, // recalage fin en mètres (outil : ajouter ?calage à l'adresse)
  },
};
