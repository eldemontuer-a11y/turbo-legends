# Turbo Legends 3D — prototype drag 0.2

Projet Godot 4 autonome. Même orientation drag racing que le jeu d'origine, rendu 3D inspiré d'Assoluto Racing. Le jeu web reste sur main ; aucune fusion n'est prévue avant validation.

## Essayer
1. Télécharger le ZIP de la branche turbo-legends-3d.
2. Installer Godot 4 (version standard).
3. Importer 3d/project.godot et lancer avec F5.
4. Clavier : Z/W ou flèche haute = gaz, S/flèche basse = frein, E = monter un rapport, Q/A = descendre. Espace = lancer, M = distance, L = départ, C = caméra, R = reset, P = peinture.
5. Mobile : boutons de configuration en haut ; commandes tactiles en bas. Export Android/iOS non configuré.

## Prototype
- Courses de 200, 400, 1000 m sur une piste droite, chrono et vitesse de passage.
- Départ arrêté ou lancé à 50/80/100/120 km/h (valeurs provisoires), approche pendant le décompte et passage de la ligne à GO.
- Boîte manuelle 6 rapports, changement sous gaz, coupure de couple de 180 ms, régime approximatif et limitation de traction.
- Caméra extérieure, capot et latérale, peinture et vitres distinctes, roues séparées.
- Véhicule provisoire en primitives inspiré des dimensions de l'A3. Ce n'est pas un modèle Audi détaillé.
- Rendu Compatibility pour privilégier la compatibilité mobile.

## À réaliser
- Modèle A3 détaillé sous licence compatible (GLB), matériaux PBR, intérieur, LOD.
- Physique par roue, transfert de charge, embrayage, launch control, patinage et dégâts.
- Banc et cartographie : une seule source de vérité pour le couple et la puissance.
- Migration du catalogue, économie, pièces, garage, sauvegardes et serveur, sans modifier la production.
- Duels et autoroute multijoueur, audio moteur original ou sous licence, effets et synchronisation.
- Tests sur Android/iOS, budgets mémoire et FPS. Objectif artistique : Assoluto Racing, non atteint par ce prototype. Aucun mode circuit ou drift n'est prévu.
