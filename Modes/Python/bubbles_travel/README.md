# bubbles_travel

Traverse un champ de bulles de savon en vue subjective. Certaines bulles pulsent
sur les basses, d’autres sur les attaques du kick. L’onde audio déforme leurs
contours. Les couleurs iridescentes parcourent le spectre plus vite quand le son
monte, et les aigus décalent leurs teintes. Le fond uni s’assombrit à partir de
la moyenne des teintes des bulles visibles.

Depuis la racine du projet, avec l’environnement de l’émulateur activé

```bash
python emulator.py -m bubbles_travel --port 8000 -w 'input/Oxmo Puccino - Balance la sauce.wav'
```

Dans ZIG SIM, active **Gravity** et **2D Touch**, puis envoie l’OSC par UDP à
l’adresse IP de l’ordinateur sur le port 8000. Tiens le téléphone en paysage,
écran vers toi, comme un volant. Place-le dans ta position de repos et appuie
sur **W** dans la fenêtre de l’émulateur pour recentrer la direction.

| Knob | Signal ZIG SIM | Effet |
| --- | --- | --- |
| 1 | Gravity X | Détecte le côté du téléphone orienté vers le haut en paysage |
| 2 | Gravity Y | Tourne la caméra à gauche ou à droite |
| 3 | Gravity Z | Oriente la caméra vers le haut ou vers le bas |
| 4 | 2D Touch X (`touch0`) | Règle la vitesse d’avancement, jusqu’à l’arrêt au minimum |
| 5 | 2D Touch Y (`touch0`) | Règle la densité de bulles |

Les coordonnées du toucher règlent la vitesse et la densité simultanément.
Les deux réglages conservent leurs dernières valeurs quand tu relâches le doigt.
Sans `--port`, les touches habituelles de l’émulateur pilotent les mêmes knobs.
