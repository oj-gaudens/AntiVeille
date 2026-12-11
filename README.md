https://oj-gaudens.github.io/AntiVeille/
# AntiVeille

Application gratuite qui empêche la mise en veille de l'ordinateur. Elle fonctionne sur **Windows**, **macOS** et **Linux**, tourne en arrière-plan et ne demande aucune librairie à installer.

## Fonctionnalités

- **Minuteur** : tu tapes une durée (`1h24min`, `45min`, `1:30`, `90` = minutes), le PC reste éveillé puis redevient normal à la fin.
- **Mode serveur** : jamais de veille, sans limite de temps, jusqu'à ce que tu arrêtes depuis l'application.
- **Paramètres** : distance du déplacement de souris (pixels), durée du déplacement (vitesse), nombre de mouvements, intervalle minimum et maximum, direction, retour à la position de départ, touche F15 optionnelle. Les changements s'appliquent en direct.
- **Blocs** : éditeur façon Scratch pour composer ses propres actions (bouger la souris, cliquer, appuyer sur une touche, attendre, attendre aléatoirement, répéter N fois, répéter indéfiniment). Le script est sauvegardé automatiquement.
- **Arrière-plan** : tu peux changer de fenêtre ou réduire l'application, elle continue. Pour arrêter, reviens dans l'application.

## Installation

Il faut [Python 3](https://www.python.org/downloads/) (gratuit). Rien d'autre.

Télécharge l'archive de ton système depuis le dossier [`downloads/`](downloads) ou depuis la page du projet, dézippe-la, puis lance le fichier indiqué.

| Système | Archive | Lancement |
|---|---|---|
| Windows 10 / 11 | `downloads/AntiVeille-Windows.zip` | double-clic sur `Lancer_AntiVeille.bat` |
| macOS | `downloads/AntiVeille-macOS.zip` | double-clic sur `AntiVeille.command` |
| Linux | `downloads/AntiVeille-Linux.zip` | `./antiveille.sh` |

Notes par système :

- **Windows** : à l'installation de Python, coche *Add python.exe to PATH*.
- **macOS** : au premier lancement, clic droit puis *Ouvrir*. Pour les clics et touches simulés, autorise Terminal dans *Réglages Système > Confidentialité et sécurité > Accessibilité*.
- **Linux** : si tkinter manque, `sudo apt install python3-tk`. Sous Wayland, la souris simulée ne fonctionne pas (le blocage de la veille, lui, fonctionne).

Tu peux aussi lancer directement le code source : `python3 app/antiveille_app.py`.

## Comment ça marche

Un seul fichier, `app/antiveille_app.py`, qui détecte le système et utilise ses mécanismes natifs.

| Système | Blocage de la veille | Souris et clavier |
|---|---|---|
| Windows | `SetThreadExecutionState` | API Win32 (`user32`) |
| macOS | commande `caffeinate` | CoreGraphics, `osascript` |
| Linux | `systemd-inhibit`, `gnome-session-inhibit` | Xlib et XTest (`ctypes`) |

Le minuteur, le mode serveur et les blocs s'exécutent dans un thread séparé, arrêté proprement par un événement. Les réglages sont lus à chaque cycle, donc appliqués immédiatement. Les réglages et le script en blocs sont enregistrés dans le dossier `.antiveille` du dossier personnel.

## Structure du dépôt

```
AntiVeille/
├── index.html              page de présentation (GitHub Pages)
├── css/style.css
├── js/main.js
├── assets/favicon.svg
├── app/                    code source et lanceurs
│   ├── antiveille_app.py
│   ├── Lancer_AntiVeille.bat
│   ├── antiveille.sh
│   └── AntiVeille.command
├── downloads/              archives prêtes à télécharger
│   ├── AntiVeille-Windows.zip
│   ├── AntiVeille-macOS.zip
│   └── AntiVeille-Linux.zip
└── README.md
```

Les anciens dossiers `windows/`, `linux/` et `macos/` (scripts d'origine) peuvent rester tels quels ou être supprimés.

## Publier la page

1. Envoie tous les fichiers à la racine du dépôt.
2. Sur GitHub : **Settings > Pages**, source **Deploy from a branch**, branche `main`, dossier `/ (root)`.
3. La page est disponible quelques minutes plus tard à `https://oj-gaudens.github.io/AntiVeille/`.

Les liens de téléchargement de la page pointent vers `downloads/`, il ne faut donc pas déplacer ce dossier.
