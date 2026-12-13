# Turbo Legends 3D — prototype 0.1

Projet Godot 4 autonome. Le jeu web d'origine reste sur main ; aucune fusion n'est prévue avant validation.

## Essayer
1. Télécharger le ZIP de la branche turbo-legends-3d.
2. Installer Godot 4 (version standard).
3. Importer 3d/project.godot et lancer avec F6/F5 (F5 pour la scène principale).
4. Clavier : Z/W ou flèche haute pour accélérer, S/flèche basse pour freiner, Q/A et D pour tourner. C = caméra, R = retour au départ, P = peinture.
5. Mobile : commandes tactiles dans la partie basse (gauche/droite à gauche, frein/gaz à droite) ; toucher le haut à droite pour la caméra. L'export Android/iOS n'est pas encore configuré.

## État
- Scène 3D générée par code, piste et ligne droite, caméra poursuite et capot.
- Véhicule provisoire en primitives inspiré des dimensions de l'A3 : ce n'est pas un modèle Audi détaillé.
- Couple approximatif, rapports automatiques, régime lié aux roues, accélération/freinage, adhérence latérale simplifiée.
- Peinture et vitres distinctes, roues séparées.
- Rendu Compatibility pour privilégier la compatibilité mobile.

## À réaliser
- Modèle A3 détaillé sous licence compatible (GLB), matériaux PBR, intérieur, LOD.
- Physique par roue : suspension, charge, glissement longitudinal/latéral, différentiel, embrayage, rapports manuels, pneus et surface.
- Banc et cartographie : une seule source de vérité pour le couple et la puissance.
- Migration du catalogue, économie, pièces, garage, sauvegardes et serveur, sans modifier la production.
- Audio moteur original ou sous licence, effets et synchronisation réseau.
- Tests sur Android/iOS, budgets mémoire et FPS. Objectif artistique : Assoluto Racing, non atteint par ce prototype.
