// ⚠️ Lots en vente : statut et prix à tenir à jour par le promoteur.
// statut : 'disponible' | 'reserve' | 'vendu' ; prix : nombre (DA) ou null pour « Prix sur demande ».
export const STATUTS = {
  disponible: { label: 'Disponible', color: 0x1f9bff, css: '#1f9bff' },
  reserve: { label: 'Réservé', color: 0xf2c230, css: '#f2c230' },
  vendu: { label: 'Vendu', color: 0xe0443a, css: '#e0443a' },
};

// Programme 2026 : 2 F3 par étage du 1er au 5e (plan du BET 2-BEN-Esquisse_A, tableau des surfaces),
// F4 d'origine du permis aux 6e et 7e (surfaces mesurées sur son plan).
const L1 = { type: 'F3', categorie: 'appartement', plan: 'L1', zone: '1', surface: 102, pieces: 3, chambres: 2, sdb: 1, exterieur: 'Traversant rue / arrière', visite: true };
const L2 = { type: 'F3', categorie: 'appartement', plan: 'L2', zone: '2', surface: 64, pieces: 3, chambres: 2, sdb: 1, exterieur: 'Sur rue', visite: true };
const F4H = { type: 'F4', categorie: 'appartement', plan: 'F4', zone: '1', surface: 146, pieces: 4, chambres: 3, sdb: 2, exterieur: 'Balcon et vue dégagée', visite: true };
const ETAGES = [['e1', '1er étage', 1], ['e2', '2e étage', 2], ['e3', '3e étage', 3], ['e4', '4e étage', 4], ['e5', '5e étage', 5]];

export const LOTS = [
  { id: 'A7', level: 'e7', etage: '7e étage', ...F4H, statut: 'disponible', prix: null },
  { id: 'A6', level: 'e6', etage: '6e étage', ...F4H, statut: 'disponible', prix: null },
  ...ETAGES.reverse().flatMap(([level, etage, n]) => [
    { id: `${n}-1`, level, etage, ...L1, statut: 'disponible', prix: null },
    { id: `${n}-2`, level, etage, ...L2, statut: 'disponible', prix: null },
  ]),
  { id: 'C2', level: 'rdc', etage: 'Rez-de-chaussée', type: 'Commerce', categorie: 'commerce', nom: 'Commerce sur rue', room: 'c2', surface: null, statut: 'disponible', prix: null, plan: 'RDC' },
  { id: 'C1', level: 'rdc', etage: 'Rez-de-chaussée', type: 'Commerce', categorie: 'commerce', nom: 'Commerce sur rue', room: 'c1', surface: null, statut: 'disponible', prix: null, plan: 'RDC' },
  { id: 'C3', level: 'rdc', etage: 'Rez-de-chaussée', type: 'Commerce', categorie: 'commerce', nom: 'Commerce arrière', room: 'c3', surface: null, statut: 'disponible', prix: null, plan: 'RDC' },
];

export const ORIENTATION = 'Façade principale à l’ouest, sur le boulevard (soleil l’après-midi) ; pièces arrière à l’est (soleil le matin).';

export const POINTS_FORTS = [
  'Deux logements par étage seulement, du 1er au 5e',
  'F3 traversants (≈ 102 m²) et F3 sur rue (≈ 64 m²)',
  'Grands F4 aux 6e et 7e, avec balcon',
  'Boulevard Wahrani Boumediene, à côté du restaurant Arabesque',
  'Ascenseur et parking en sous-sol',
  'Commerces en rez-de-chaussée et mezzanine',
];
