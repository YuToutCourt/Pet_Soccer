// [mod] Stades des 4 nouvelles équipes (2026-12-17, voir notes/stadiums.md) : niveaux 21 à 24 de CoreLogic,
// maps faites par mods/art/maps/make_stadiums.py à partir de maps d'origine (Zaby, Goryle, Niedzwiedzie, Zyrafy).
class ModStadiums {
   static final int _FIRST = 21; // Pandas ; puis Tigres, Pingouins, Éléphants
   static final int _COUNT = 4;
   static final int _ONLINE_COUNT = 16; // stades proposés en ligne : un par équipe

   // En ligne, un stade se désigne par le numéro de l'équipe à qui il appartient (0-15) : c'est ce qui passe dans
   // les paquets et ce que le serveur enregistre. Voici le niveau à charger.
   static int OnlineLevel(int nIndex) {
      return nIndex < 12 ? nIndex : _FIRST + nIndex - 12;
   }

   static boolean IsNew(int nLevel) {
      return nLevel >= _FIRST && nLevel < _FIRST + _COUNT;
   }

   // Météo et commentaires sur le temps : ceux de la map de base (neige des Ours...). Le Panda (21), refait en jardin
   // de montagne, n'a plus la pluie des Grenouilles : pas de météo (comme les niveaux 5 à 18).
   static int WeatherLevel(int nLevel) {
      switch (nLevel) {
         case 22:
            return 6;
         case 23:
            return 0;
         case 24:
            return 5;
         default:
            return nLevel;
      }
   }
}
