// [mod] en ligne : délai pour tirer une touche, un corner ou un dégagement (SetPieceWait de data\online.scr).
// Hors ligne, le jeu attend la touche du tireur humain sans limite : en ligne, un joueur absent ou qui traîne
// faisait attendre l'autre indéfiniment. Seul l'hôte simule le match, donc seul lui compte, pour les deux équipes.
// Au bout du délai, la passe part vers le coéquipier que l'IA aurait choisi (AIFootBaller.AutoSpecialBall).
// Le coup d'envoi (état 7) n'est pas concerné : sa passe part déjà toute seule.
public class ModSetPiece {
   static AIFootBaller m_cWaitFB = null; // tireur que le jeu attend, null sinon
   static long m_lWaitSince = 0L; // depuis quand (ms)

   static void Log(String s) {
      GameObject.CrashLog("[mod] coup de pied arrete " + s + "\n");
   }

   // AIMatch.UpdateSpecialBall, à chaque image d'une touche (5), d'un corner (4) ou d'un dégagement (6)
   static void Update(AIMatch cMatch) {
      AIFootBaller cFB = Waiting(cMatch);
      if (cFB == null) {
         m_cWaitFB = null;
         return;
      }

      long lNow = System.currentTimeMillis();
      if (cFB != m_cWaitFB) {
         m_cWaitFB = cFB;
         m_lWaitSince = lNow;
         return;
      }

      int nWait = ModLobby.GetSetPieceWait();
      if (nWait > 0 && lNow - m_lWaitSince >= nWait * 1000L) {
         Log("delai depasse (" + nWait + " s) : passe automatique de " + cFB);
         m_cWaitFB = null;
         cFB.AutoSpecialBall();
      }
   }

   // Tireur humain qui a le ballon et dont le jeu attend la passe (curseur de destination actif), null sinon
   static AIFootBaller Waiting(AIMatch cMatch) {
      if (!ModNet.IsHost()) {
         return null;
      }

      if (!AIMatch.IsMatchState(4) && !AIMatch.IsMatchState(5) && !AIMatch.IsMatchState(6)) {
         return null;
      }

      if (cMatch.cSpecialBallSel == null || !cMatch.cSpecialBallSel.IsActive()) {
         return null;
      }

      AIFootBaller cFB = cMatch.m_cSpecialFB;
      if (cFB == null || !cFB.IsUserControled() || !cFB.HasBall()) {
         return null;
      }

      return cFB;
   }
}
